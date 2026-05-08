# F1 Race Winner Predictor

An end-to-end Machine Learning pipeline that predicts the top ranked drivers for upcoming Formula 1 races based on historical data, qualifying grid positions, track characteristics, and live weather conditions.

## Project Architecture

1. **Data Ingestion (`src/data/ingestion.py`)**
   - Fetches historical F1 race results, grid positions, and qualifying data from the [Jolpica API](https://api.jolpi.ca) (a mirror for the Ergast API).
   - Fetches historical weather data using the [Open-Meteo Archive API](https://archive-api.open-meteo.com).

2. **Data Preprocessing (`src/data/preprocessing.py`)**
   - Computes rolling features for "driver form" and "constructor form" (points in the last 5 races).
   - Encodes categorical variables and prepares the dataset for regression.

3. **Model Training (`src/models/train.py`)**
   - Implements **Hyperparameter Tuning** via `GridSearchCV` to automatically find the best configurations.
   - Evaluates algorithms: Linear Regression, Random Forest Regressor, XGBoost Regressor.
   - Linear Regression acts as the best predictive ranking model in this repository because it reliably captures the strong linear relationship between qualifying grid position and final race position.

4. **Live Prediction (`src/models/predict.py`)**
   - **Live FastF1 Integration:** Uses `fastf1` to fetch the *actual* qualifying grid for the current or upcoming race weekend.
   - **Live Weather Forecast:** Pulls live track temperature and precipitation forecasts from Open-Meteo.
   - Outputs a ranked list of the expected top drivers.

## Setup & Installation

Install the required dependencies:
```bash
pip install -r requirements.txt
pip install fastapi uvicorn
```

## Running the Dashboard (Recommended)

To launch the Premium F1.com-style dashboard, you need to start both the backend and the frontend:

1. **Start the API Backend:**
   ```bash
   python api/main.py
   ```
2. **Start the Frontend (in a new terminal):**
   ```bash
   cd dashboard
   npm install
   npm run dev
   ```
3. Open [http://localhost:5173/](http://localhost:5173/) in your browser.

## Running the Pipeline (CLI)

Run the entire pipeline (Ingestion -> Preprocessing -> Training -> Prediction):
```bash
python main.py
```

Or just run a live prediction in your terminal:
```bash
python src/models/predict.py
```

## Credits

© Yashwanth Gandham
