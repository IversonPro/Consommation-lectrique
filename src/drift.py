import json
from pathlib import Path
import joblib
import numpy as np
from scipy.stats import ks_2samp
from sklearn.metrics import mean_absolute_error

from src.generate_data import generate_dataset


def compute_psi(expected: np.ndarray, actual: np.ndarray, bins: int = 10) -> float:
    edges = np.unique(np.percentile(expected, np.linspace(0, 100, bins + 1)))
    if len(edges) < 3:
        return 0.0
    exp_pct = np.clip(np.histogram(expected, bins=edges)[0] / max(len(expected), 1), 1e-6, None)
    act_pct = np.clip(np.histogram(actual, bins=edges)[0] / max(len(actual), 1), 1e-6, None)
    return float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))


def main() -> None:
    model = joblib.load(Path("artifacts/model.joblib"))
    ref_df = generate_dataset(n=1000, seed=42, heatwave=False)
    cur_df = generate_dataset(n=1000, seed=99, heatwave=True)

    ref_pred = model.predict(ref_df[["hour", "temp"]])
    cur_pred = model.predict(cur_df[["hour", "temp"]])
    ref_mae = float(mean_absolute_error(ref_df["consumption_mw"], ref_pred))
    cur_mae = float(mean_absolute_error(cur_df["consumption_mw"], cur_pred))
    temp_psi = compute_psi(ref_df["temp"].to_numpy(), cur_df["temp"].to_numpy())

    report = {
        "temp_psi": round(temp_psi, 4),
        "temp_ks_pvalue": float(ks_2samp(ref_df["temp"], cur_df["temp"]).pvalue),
        "pred_psi": round(compute_psi(ref_pred, cur_pred), 4),
        "mae_ref": round(ref_mae, 3),
        "mae_heatwave": round(cur_mae, 3),
        "drift_detected": bool(temp_psi >= 0.2 or cur_mae > ref_mae * 1.5),
    }
    Path("artifacts/drift_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
