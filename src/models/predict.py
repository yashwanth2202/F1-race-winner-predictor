import pandas as pd
import numpy as np
import joblib
import fastf1
import datetime
import requests

def get_driver_form(driver_id, features_df):
    """Retrieve the latest form of a driver from historical data."""
    # This is a simplification. In reality, we'd calculate form dynamically up to the current race.
    driver_data = features_df[features_df['driverId'] == driver_id]
    if not driver_data.empty:
        return driver_data.iloc[-1]['driver_form']
    return 0.0

def get_constructor_form(constructor_code, features_df):
    """Retrieve the latest constructor form."""
    constructor_data = features_df[features_df['constructorId_code'] == constructor_code]
    if not constructor_data.empty:
        return constructor_data.iloc[-1]['constructor_form']
    return 0.0

def predict_race(circuit_id, avg_temp, total_rain, grid_positions, return_data=False):
    """
    grid_positions: list of dicts [{'driverId': 'hamilton', 'driverId_code': 1, 'constructorId_code': 2, 'grid': 1, 'quali_pos': 1}, ...]
    """
    model = joblib.load('models/best_model.pkl')
    features_df = pd.read_csv('data/processed/features.csv')
    
    input_data = []
    
    for driver in grid_positions:
        d_form = get_driver_form(driver['driverId'], features_df)
        c_form = get_constructor_form(driver['constructorId_code'], features_df)
        
        input_data.append({
            'driverId': driver['driverId'],
            'circuitId_code': circuit_id,
            'driverId_code': driver['driverId_code'],
            'constructorId_code': driver['constructorId_code'],
            'grid': driver['grid'],
            'quali_pos': driver['quali_pos'],
            'avg_temp': avg_temp,
            'total_rain': total_rain,
            'driver_form': d_form,
            'constructor_form': c_form
        })
        
    df_input = pd.DataFrame(input_data)
    
    features = ['circuitId_code', 'driverId_code', 'constructorId_code', 'grid', 
                'quali_pos', 'avg_temp', 'total_rain', 'driver_form', 'constructor_form']
    
    if df_input.empty:
        return pd.DataFrame(columns=['driverId', 'predicted_position', 'grid', 'rank'])

    X = df_input[features]
    
    preds = model.predict(X)
    df_input['predicted_position'] = preds
    
    # Rank by predicted position
    ranked_df = df_input.sort_values(by='predicted_position').reset_index(drop=True)
    ranked_df['rank'] = ranked_df.index + 1
    
    if return_data:
        return ranked_df
        
    print(f"\n--- RACE PREDICTION (Circuit {circuit_id}, Temp: {avg_temp}C, Rain: {total_rain}mm) ---")
    for i, row in ranked_df.head(10).iterrows():
        print(f"{i+1}. {row['driverId']} (Expected Finishing Position: {row['predicted_position']:.2f})")

def get_live_grid(year, round_number, features_df):
    """Fetch the qualifying grid from FastF1 for a specific race."""
    print(f"Fetching FastF1 Qualifying data for {year} Round {round_number}...")
    fastf1.Cache.enable_cache('data')
    session = fastf1.get_session(year, round_number, 'Q')
    session.load(telemetry=False, weather=False, messages=False)
    
    grid_positions = []
    
    # Create mapping dictionaries from training data to avoid unknown codes
    driver_map = dict(zip(features_df['driverId'], features_df['driverId_code']))
    
    for index, row in session.results.iterrows():
        driver_id = row['DriverId']
        quali_pos = int(row['Position']) if not pd.isna(row['Position']) else 20
        grid = quali_pos 
        
        driver_code = driver_map.get(driver_id, -1)
        
        driver_history = features_df[features_df['driverId'] == driver_id]
        if not driver_history.empty:
            constructor_code = driver_history.iloc[-1]['constructorId_code']
        else:
            constructor_code = -1
            
        if driver_code == -1:
            driver_code = int(features_df['driverId_code'].mode()[0])
            constructor_code = int(features_df['constructorId_code'].mode()[0])
            
        grid_positions.append({
            'driverId': driver_id,
            'driverId_code': driver_code,
            'constructorId_code': constructor_code,
            'grid': grid,
            'quali_pos': quali_pos
        })
        
    if not grid_positions:
        print("Warning: No grid positions found.")
        
    return grid_positions

def get_latest_completed_qualifying():
    """Finds the most recent qualifying session that has been completed."""
    year = datetime.datetime.now().year
    fastf1.Cache.enable_cache('data')
    schedule = fastf1.get_event_schedule(year)
    
    schedule = schedule[schedule['RoundNumber'] > 0]
    now = pd.Timestamp.utcnow()
    past_events = schedule[schedule['EventDate'].apply(lambda x: pd.Timestamp(x).tz_localize('UTC')) <= now + pd.Timedelta(days=3)]
    
    if past_events.empty:
        return year, 1
        
    latest_round = past_events.iloc[-1]['RoundNumber']
    return year, latest_round

def get_schedule():
    """Returns the schedule for the current year."""
    year = datetime.datetime.now().year
    fastf1.Cache.enable_cache('data')
    schedule = fastf1.get_event_schedule(year)
    schedule = schedule[schedule['RoundNumber'] > 0]
    
    tracks = []
    for _, row in schedule.iterrows():
        tracks.append({
            "round": int(row['RoundNumber']),
            "name": row['EventName'],
            "location": row['Location'],
            "date": row['EventDate'].strftime('%Y-%m-%d') if not pd.isna(row['EventDate']) else ""
        })
    return tracks

def fetch_weather_forecast(lat, long, date):
    """Fetch weather forecast for the race day using Open-Meteo."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        'latitude': lat,
        'longitude': long,
        'start_date': date,
        'end_date': date,
        'hourly': 'temperature_2m,rain',
        'timezone': 'GMT'
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if 'hourly' in data:
                temps = data['hourly']['temperature_2m']
                rains = data['hourly']['rain']
                avg_temp = sum([t for t in temps if t is not None]) / len([t for t in temps if t is not None]) if temps else 25.0
                total_rain = sum([r for r in rains if r is not None]) if rains else 0.0
                return avg_temp, total_rain
    except Exception as e:
        print(f"Failed to fetch forecast: {e}")
        
    return 25.0, 0.0

def get_predictions_data(target_round=None):
    """Returns structured prediction data for the API."""
    features_df = pd.read_csv('data/processed/features.csv')
    year, latest_round = get_latest_completed_qualifying()
    
    sim_round = target_round if target_round is not None else latest_round
    
    # Try to get grid for sim_round, fallback to latest_round if not available or empty
    live_grid = []
    try:
        live_grid = get_live_grid(year, sim_round, features_df)
    except Exception as e:
        print(f"Qualifying not yet available for round {sim_round}: {e}")
        
    if not live_grid:
        print(f"Falling back to grid from round {latest_round}")
        try:
            live_grid = get_live_grid(year, latest_round, features_df)
        except:
            pass
            
    if not live_grid:
        # Final fallback: empty list will be handled by predict_race
        live_grid = []
        
    races_df = pd.read_csv('data/raw/races.csv')
    
    circuit_name = f"Round {sim_round}"
    location = "Unknown"
    c_code = 0
    lat, long = 0.0, 0.0
    race_date = datetime.datetime.now().strftime('%Y-%m-%d')
    
    # Get EventName and Date from FastF1 first
    event_name = None
    try:
        schedule = fastf1.get_event_schedule(year)
        event = schedule[schedule['RoundNumber'] == sim_round]
        if not event.empty:
            circuit_name = event.iloc[0]['EventName']
            location = event.iloc[0]['Location']
            event_name = circuit_name
            race_date = event.iloc[0]['EventDate'].strftime('%Y-%m-%d')
    except:
        pass
        
    # Now look up the track details in races.csv using event_name
    if event_name:
        race_info = races_df[races_df['raceName'] == event_name].copy()
        
        if not race_info.empty:
            latest_race = race_info.sort_values('season', ascending=False).iloc[0]
            circuit_id_str = latest_race['circuitId']
            lat = latest_race['lat']
            long = latest_race['long']
            
            # Find the numeric code for this circuitId string
            circuit_match = features_df[features_df['circuitId'] == circuit_id_str]
            if not circuit_match.empty:
                c_code = int(circuit_match.iloc[0]['circuitId_code'])
            else:
                # Fallback to mode if not found
                c_code = int(features_df['circuitId_code'].mode()[0])
        
    avg_temp, total_rain = fetch_weather_forecast(lat, long, race_date)
    
    ranked_df = predict_race(circuit_id=c_code, avg_temp=avg_temp, total_rain=total_rain, grid_positions=live_grid, return_data=True)
    
    predictions = []
    for i, row in ranked_df.iterrows():
        predictions.append({
            "rank": i + 1,
            "driverId": row['driverId'],
            "expected_pos": round(float(row['predicted_position']), 2),
            "grid": int(row['grid'])
        })
        
    return {
        "race": {
            "year": int(year),
            "round": int(sim_round),
            "circuit": circuit_name,
            "location": location
        },
        "weather": {
            "temp": round(float(avg_temp), 1),
            "rain": round(float(total_rain), 2)
        },
        "predictions": predictions
    }

def predict_live():
    """Automatically runs the prediction for the upcoming/current race weekend."""
    features_df = pd.read_csv('data/processed/features.csv')
    
    year, latest_round = get_latest_completed_qualifying()
    print(f"--- LIVE INTEGRATION STARTING ---")
    print(f"Detected Target Race: {year} Round {latest_round}")
    
    try:
        live_grid = get_live_grid(year, latest_round, features_df)
    except Exception as e:
        print(f"Could not load Q session for Round {latest_round}. Trying previous round... ({e})")
        latest_round -= 1
        live_grid = get_live_grid(year, latest_round, features_df)
        
    # Get circuit details from historical data to find lat/long
    races_df = pd.read_csv('data/raw/races.csv')
    
    # Try to find circuit details from schedule
    c_code = 0
    lat, long = 0.0, 0.0
    race_date = datetime.datetime.now().strftime('%Y-%m-%d')
    
    try:
        schedule = fastf1.get_event_schedule(year)
        event = schedule[schedule['RoundNumber'] == latest_round]
        if not event.empty:
            event_name = event.iloc[0]['EventName']
            race_date = event.iloc[0]['EventDate'].strftime('%Y-%m-%d')
            
            race_info = races_df[races_df['raceName'] == event_name].copy()
            if not race_info.empty:
                latest_race = race_info.sort_values('season', ascending=False).iloc[0]
                circuit_id_str = latest_race['circuitId']
                lat = latest_race['lat']
                long = latest_race['long']
                
                circuit_match = features_df[features_df['circuitId'] == circuit_id_str]
                if not circuit_match.empty:
                    c_code = int(circuit_match.iloc[0]['circuitId_code'])
    except:
        pass
        
    avg_temp, total_rain = fetch_weather_forecast(lat, long, race_date)
    predict_race(circuit_id=c_code, avg_temp=avg_temp, total_rain=total_rain, grid_positions=live_grid)

if __name__ == "__main__":
    predict_live()
