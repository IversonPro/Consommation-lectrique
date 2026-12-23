import json
import os
from pathlib import Path
import joblib
import mlflow
import mlflow.sklearn
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.model_selection import train_test_split

from src.generate_data import generate_dataset

MAE_THRESHOLD = float(os.getenv("MAE_THRESHOLD", "3.0"))
ARTIFACT_DIR = Path(os.getenv("MODEL_OUTPUT_DIR", "artifacts"))


def main() -> None:
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "file:./mlruns"))
    mlflow.set_experiment(os.getenv("MLFLOW_EXPERIMENT", "elec-load-forecast"))

    df = generate_dataset(n=2500, seed=42, heatwave=False)
    X_train, X_test, y_train, y_test = train_test_split(
        df[["hour", "temp"]], df["consumption_mw"], test_size=0.2, random_state=42
    )

    candidates = {
        "ridge": Ridge(alpha=1.0),
        "random_forest": RandomForestRegressor(n_estimators=120, max_depth=10, random_state=42, n_jobs=-1),
        "hist_gbr": HistGradientBoostingRegressor(max_iter=150, max_depth=6, learning_rate=0.08, random_state=42),
    }

    best_name, best_model, best_mae, best_rmse = None, None, float("inf"), float("inf")

    for name, model in candidates.items():
        with mlflow.start_run(run_name=name):
            model.fit(X_train, y_train)
            preds = model.predict(X_test)
            mae = float(mean_absolute_error(y_test, preds))
            rmse = float(root_mean_squared_error(y_test, preds))
            mlflow.log_params({"model_family": name, "mae_threshold": MAE_THRESHOLD})
            mlflow.log_metrics({"mae": mae, "rmse": rmse})
            mlflow.sklearn.log_model(model, artifact_path="model")
            print(f"[{name}] MAE={mae:.3f} | RMSE={rmse:.3f}")
            if mae < best_mae:
                best_name, best_model, best_mae, best_rmse = name, model, mae, rmse

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    (ARTIFACT_DIR / "metrics.json").write_text(json.dumps({
        "selected_model": best_name,
        "mae": round(best_mae, 4),
        "rmse": round(best_rmse, 4),
        "mae_threshold": MAE_THRESHOLD,
        "passed_quality_gate": best_mae <= MAE_THRESHOLD,
    }, indent=2))

    if best_mae > MAE_THRESHOLD:
        raise RuntimeError(f"Quality gate failed: MAE={best_mae:.3f} > {MAE_THRESHOLD:.3f}")

    joblib.dump(best_model, ARTIFACT_DIR / "model.joblib")


if __name__ == "__main__":
    main()
