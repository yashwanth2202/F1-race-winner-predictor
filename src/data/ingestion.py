import os
import requests
import pandas as pd
import time
import requests
from requests.exceptions import RequestException

JOLPICA_BASE_URL = "https://api.jolpi.ca/ergast/f1"
OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

def fetch_ergast_data(year, endpoint):
    """Fetch data from Jolpica API."""
    endpoint_path = f"/{endpoint}" if endpoint else ""
    url = f"{JOLPICA_BASE_URL}/{year}{endpoint_path}.json?limit=1000"
    
    for attempt in range(3):
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                return data['MRData']
            else:
                print(f"Failed to fetch {endpoint} for {year}: {response.status_code}")
                return None
        except RequestException as e:
            print(f"Attempt {attempt+1} failed for {url}: {e}")
            time.sleep(2)
    return None

def extract_races(mr_data):
    races = []
    for race in mr_data.get('RaceTable', {}).get('Races', []):
        races.append({
            'season': race['season'],
            'round': race['round'],
            'raceName': race['raceName'],
            'circuitId': race['Circuit']['circuitId'],
            'lat': float(race['Circuit']['Location']['lat']),
            'long': float(race['Circuit']['Location']['long']),
            'date': race['date'],
            'time': race.get('time', '15:00:00Z')
        })
    return races

def extract_results(mr_data):
    results = []
    for race in mr_data.get('RaceTable', {}).get('Races', []):
        for res in race.get('Results', []):
            results.append({
                'season': race['season'],
                'round': race['round'],
                'driverId': res['Driver']['driverId'],
                'constructorId': res['Constructor']['constructorId'],
                'grid': int(res['grid']),
                'position': int(res.get('position', 0)),
                'status': res['status'],
                'points': float(res['points'])
            })
    return results

def extract_qualifying(mr_data):
    qualifying = []
    for race in mr_data.get('RaceTable', {}).get('Races', []):
        for q in race.get('QualifyingResults', []):
            qualifying.append({
                'season': race['season'],
                'round': race['round'],
                'driverId': q['Driver']['driverId'],
                'constructorId': q['Constructor']['constructorId'],
                'position': int(q['position'])
            })
    return qualifying

def fetch_historical_weather(lat, long, date):
    """Fetch historical weather using Open-Meteo."""
    params = {
        'latitude': lat,
        'longitude': long,
        'start_date': date,
        'end_date': date,
        'hourly': 'temperature_2m,rain',
        'timezone': 'GMT'
    }
    for attempt in range(3):
        try:
            response = requests.get(OPEN_METEO_ARCHIVE_URL, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if 'hourly' in data:
                    temps = data['hourly']['temperature_2m']
                    rains = data['hourly']['rain']
                    
                    avg_temp = sum([t for t in temps if t is not None]) / len([t for t in temps if t is not None]) if temps else 20.0
                    total_rain = sum([r for r in rains if r is not None]) if rains else 0.0
                    
                    return avg_temp, total_rain
            return None, None
        except RequestException as e:
            print(f"Weather attempt {attempt+1} failed for {lat},{long} on {date}: {e}")
            time.sleep(2)
    return None, None

def ingest_data(start_year=2021, end_year=2025):
    os.makedirs('data/raw', exist_ok=True)
    
    all_races = []
    all_results = []
    all_qualifying = []
    weather_data = []

    for year in range(start_year, end_year + 1):
        print(f"Fetching data for year {year}...")
        
        # Races
        races_mr = fetch_ergast_data(year, "")
        if races_mr:
            races = extract_races(races_mr)
            all_races.extend(races)
            
            for race in races:
                temp, rain = fetch_historical_weather(race['lat'], race['long'], race['date'])
                weather_data.append({
                    'season': race['season'],
                    'round': race['round'],
                    'avg_temp': temp,
                    'total_rain': rain
                })
                time.sleep(0.5) # rate limit respects
                
        # Results
        results_mr = fetch_ergast_data(year, "results")
        if results_mr:
            all_results.extend(extract_results(results_mr))
            
        # Qualifying
        quali_mr = fetch_ergast_data(year, "qualifying")
        if quali_mr:
            all_qualifying.extend(extract_qualifying(quali_mr))
            
        time.sleep(1)

    # Save to CSV
    pd.DataFrame(all_races).to_csv('data/raw/races.csv', index=False)
    pd.DataFrame(all_results).to_csv('data/raw/results.csv', index=False)
    pd.DataFrame(all_qualifying).to_csv('data/raw/qualifying.csv', index=False)
    pd.DataFrame(weather_data).to_csv('data/raw/weather.csv', index=False)
    
    print("Ingestion complete. Data saved to data/raw/")

if __name__ == "__main__":
    ingest_data(2021, 2025)
