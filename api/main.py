from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import sys
import os

# Add the project root to sys.path so we can import src.models.predict
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models.predict import get_predictions_data, get_schedule

app = FastAPI(title="F1 Race Winner Predictor API")

# Enable CORS for the frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/schedule")
async def schedule():
    try:
        return get_schedule()
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/predict")
async def predict(round: int = None):
    try:
        data = get_predictions_data(target_round=round)
        return data
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
