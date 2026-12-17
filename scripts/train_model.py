import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split


MAX_MAE_KWH = 12.0
SEED = 42
ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    rng = np.random.default_rng(SEED)
    hour = rng.integers(0, 24, 3000)
    temperature = rng.uniform(-5, 35, 3000)
    humidity = rng.uniform(30, 95, 3000)
    consumption = (
        55
        + 4 * np.sin((hour - 6) * np.pi / 12)
        + 1.5 * temperature
        + 0.08 * humidity
        + rng.normal(0, 4, 3000)
    )

    features = np.column_stack([hour, temperature, humidity])
    x_train, x_test, y_train, y_test = train_test_split(
        features, consumption, test_size=0.2, random_state=SEED
    )
    model = Ridge(alpha=1.0)
    model.fit(x_train, y_train)
    mae = mean_absolute_error(y_test, model.predict(x_test))

    joblib.dump(model, ROOT / "model.joblib")
    (ROOT / "training-metrics.json").write_text(
        json.dumps({"mae_kwh": round(mae, 3), "max_mae_kwh": MAX_MAE_KWH}, indent=2),
        encoding="utf-8",
    )
    print(f"MAE: {mae:.3f} kWh (limite: {MAX_MAE_KWH:.3f} kWh)")

    if mae > MAX_MAE_KWH:
        raise SystemExit("Porte de qualite echouee: MAE superieure au seuil")


if __name__ == "__main__":
    main()
