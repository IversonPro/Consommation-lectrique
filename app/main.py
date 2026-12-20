import time
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from joblib import load
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

MODEL_PATH = Path(__file__).resolve().parent.parent / "model.joblib"

app = FastAPI(title="Prevision de consommation electrique")

PREDICTIONS = Counter("predictions_total", "Nombre de predictions reussies")
ERRORS = Counter("prediction_errors_total", "Nombre d'erreurs de prediction")
LATENCY = Histogram("prediction_latency_seconds", "Latence de /predict")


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


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/predict")
def predict(values: ConsumptionInput):
    start = time.perf_counter()
    try:
        model = get_model()
        prediction = model.predict(
            [[values.hour, values.temperature, values.humidity]]
        )[0]
        PREDICTIONS.inc()
        return {"prediction_kwh": round(float(prediction), 3)}
    except Exception:
        ERRORS.inc()
        raise
    finally:
        LATENCY.observe(time.perf_counter() - start)
