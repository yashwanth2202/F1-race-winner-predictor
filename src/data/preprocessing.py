import os
import pandas as pd
import numpy as np

def load_data(raw_dir='data/raw'):
    races = pd.read_csv(f'{raw_dir}/races.csv')
    results = pd.read_csv(f'{raw_dir}/results.csv')
    qualifying = pd.read_csv(f'{raw_dir}/qualifying.csv')
    weather = pd.read_csv(f'{raw_dir}/weather.csv')
    return races, results, qualifying, weather

def engineer_features(races, results, qualifying, weather):
    # Merge datasets
    df = results.merge(races[['season', 'round', 'circuitId', 'date']], on=['season', 'round'], how='left')
    
    # Merge qualifying
    # Rename position from qualifying to quali_pos
    qualifying = qualifying.rename(columns={'position': 'quali_pos'})
    df = df.merge(qualifying[['season', 'round', 'driverId', 'quali_pos']], on=['season', 'round', 'driverId'], how='left')
    
    # Fill missing quali_pos with grid
    df['quali_pos'] = df['quali_pos'].fillna(df['grid'])
    
    # Merge weather
    df = df.merge(weather, on=['season', 'round'], how='left')
    
    # Sort chronologically
    df = df.sort_values(by=['date'])
    
    # Calculate Driver Form (points in last 5 races)
    df['driver_points_last_5'] = 0.0
    df['constructor_points_last_5'] = 0.0
    
    # Simple rolling sum by driver and constructor
    # To avoid data leakage, we shift by 1 within each group
    df['driver_points_shifted'] = df.groupby('driverId')['points'].shift(1).fillna(0)
    df['driver_form'] = df.groupby('driverId')['driver_points_shifted'].rolling(window=5, min_periods=1).sum().reset_index(level=0, drop=True)
    
    df['constructor_points_shifted'] = df.groupby('constructorId')['points'].shift(1).fillna(0)
    df['constructor_form'] = df.groupby('constructorId')['constructor_points_shifted'].rolling(window=5, min_periods=1).sum().reset_index(level=0, drop=True)
    
    # Drop intermediate columns
    df = df.drop(columns=['driver_points_shifted', 'constructor_points_shifted'])
    
    # Encode categorical variables
    df['circuitId_code'] = df['circuitId'].astype('category').cat.codes
    df['driverId_code'] = df['driverId'].astype('category').cat.codes
    df['constructorId_code'] = df['constructorId'].astype('category').cat.codes
    
    # Target variables
    # We'll use finishing position. If position is 0 (DNF or something), we can set it to 20.
    df['target_position'] = df['position'].replace(0, 20)
    
    # Probability target: Finished Top 3
    df['top_3'] = (df['target_position'] <= 3).astype(int)
    
    # Winner target
    df['winner'] = (df['target_position'] == 1).astype(int)
    
    # Drop rows with NaN in critical columns
    features = ['season', 'round', 'circuitId', 'circuitId_code', 'driverId_code', 'constructorId_code', 
                'grid', 'quali_pos', 'avg_temp', 'total_rain', 'driver_form', 'constructor_form',
                'target_position', 'top_3', 'winner', 'driverId']
    
    return df[features].dropna()

def preprocess():
    races, results, qualifying, weather = load_data()
    processed_df = engineer_features(races, results, qualifying, weather)
    
    os.makedirs('data/processed', exist_ok=True)
    processed_df.to_csv('data/processed/features.csv', index=False)
    print("Preprocessing complete. Features saved to data/processed/features.csv")

if __name__ == "__main__":
    preprocess()
