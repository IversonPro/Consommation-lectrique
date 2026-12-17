from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from joblib import load
from pydantic import BaseModel, Field


MODEL_PATH = Path(__file__).resolve().parent.parent / "model.joblib"

app = FastAPI(title="Prevision de consommation electrique")


class ConsumptionInput(BaseModel):
    hour: int = Field(ge=0, le=23)
    temperature: float
    humidity: float = Field(ge=0, le=100)


@lru_cache(maxsize=1)
def get_model():
    if not MODEL_PATH.is_file():
        raise HTTPException(
            status_code=503,
            detail="Model is not available. Run scripts/train_model.py first.",
        )
    return load(MODEL_PATH)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
def predict(values: ConsumptionInput):
    model = get_model()
    prediction = model.predict([[values.hour, values.temperature, values.humidity]])[0]
    return {"prediction_kwh": round(float(prediction), 3)}
