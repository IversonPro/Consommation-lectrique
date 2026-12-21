from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_metrics_exposees():
    # Bug evite : Prometheus n'a plus de donnees, les alertes se taisent
    client.post("/predict", json={"hour": 18, "temperature": 5, "humidity": 60})
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "predictions_total" in r.text


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_predict():
    response = client.post(
        "/predict",
        json={"hour": 12, "temperature": 20.0, "humidity": 50.0},
    )
    assert response.status_code == 200
    assert isinstance(response.json()["prediction_kwh"], float)


def test_predict_without_model_returns_service_unavailable(monkeypatch, tmp_path):
    import app.main as api

    monkeypatch.setattr(api, "MODEL_PATH", tmp_path / "missing.joblib")
    api.get_model.cache_clear()

    response = client.post(
        "/predict",
        json={"hour": 12, "temperature": 20.0, "humidity": 50.0},
    )

    assert response.status_code == 503
    assert "Model is not available" in response.json()["detail"]
