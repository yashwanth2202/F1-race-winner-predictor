import os
import pandas as pd
import numpy as np
import joblib
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import GridSearchCV

def load_processed_data(file_path='data/processed/features.csv'):
    df = pd.read_csv(file_path)
    return df

def train_and_evaluate():
    df = load_processed_data()
    
    # Chronological split
    train_df = df[df['season'] < 2023]
    test_df = df[df['season'] >= 2023]
    
    features = ['circuitId_code', 'driverId_code', 'constructorId_code', 'grid', 
                'quali_pos', 'avg_temp', 'total_rain', 'driver_form', 'constructor_form']
    
    X_train = train_df[features]
    y_train = train_df['target_position']
    
    X_test = test_df[features]
    y_test = test_df['target_position']
    
    models_to_tune = {
        'Linear Regression': {
            'model': LinearRegression(),
            'params': {}
        },
        'Random Forest': {
            'model': RandomForestRegressor(random_state=42),
            'params': {
                'n_estimators': [50, 100, 200],
                'max_depth': [None, 10, 20],
                'min_samples_split': [2, 5]
            }
        },
        'XGBoost': {
            'model': XGBRegressor(random_state=42),
            'params': {
                'n_estimators': [50, 100, 200],
                'learning_rate': [0.01, 0.1, 0.2],
                'max_depth': [3, 5, 7]
            }
        }
    }
    
    best_model = None
    best_mae = float('inf')
    best_model_name = ""
    
    for name, config in models_to_tune.items():
        print(f"Training and tuning {name}...")
        
        if config['params']:
            grid_search = GridSearchCV(config['model'], config['params'], cv=3, scoring='neg_mean_absolute_error', n_jobs=-1)
            grid_search.fit(X_train, y_train)
            model = grid_search.best_estimator_
            print(f"Best params for {name}: {grid_search.best_params_}")
        else:
            model = config['model']
            model.fit(X_train, y_train)
        
        preds = model.predict(X_test)
        mae = mean_absolute_error(y_test, preds)
        
        print(f"{name} MAE: {mae:.2f}")
        
        # Evaluate Top-3 accuracy on test set
        test_df_copy = test_df.copy()
        test_df_copy['pred_position'] = preds
        
        top3_hits = 0
        total_races = 0
        
        for (season, round_val), group in test_df_copy.groupby(['season', 'round']):
            actual_top3 = group.sort_values('target_position').head(3)['driverId'].tolist()
            predicted_top3 = group.sort_values('pred_position').head(3)['driverId'].tolist()
            
            # Intersection
            hits = len(set(actual_top3).intersection(set(predicted_top3)))
            top3_hits += hits
            total_races += 1
            
        avg_top3_hits = top3_hits / total_races if total_races > 0 else 0
        print(f"{name} Average Top-3 Hits per race: {avg_top3_hits:.2f}/3.0")
        
        if mae < best_mae:
            best_mae = mae
            best_model = model
            best_model_name = name
            
    print(f"Best Model: {best_model_name} with MAE: {best_mae:.2f}")
    
    os.makedirs('models', exist_ok=True)
    joblib.dump(best_model, 'models/best_model.pkl')
    print("Saved best model to models/best_model.pkl")

if __name__ == "__main__":
    train_and_evaluate()
