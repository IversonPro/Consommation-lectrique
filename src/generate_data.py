from pathlib import Path
import numpy as np
import pandas as pd


def generate_dataset(n: int = 2500, seed: int = 42, heatwave: bool = False) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    hour = rng.integers(0, 24, size=n)
    is_peak = np.isin(hour, [18, 19, 20, 21]).astype(float)

    base_temp = 18.0 + 7.5 * np.sin((hour - 6) * np.pi / 12.0) + rng.normal(0, 2.5, size=n)
    temp = base_temp + 10.0 if heatwave else base_temp
    peak_boost = 18.0 if heatwave else 12.0

    heat_effect = 1.6 * np.maximum(temp - 20.0, 0.0) ** 1.35
    consumption_mw = 52.0 + heat_effect + peak_boost * is_peak + rng.normal(0, 1.8, size=n)

    return pd.DataFrame({
        "hour": hour,
        "temp": np.round(temp, 2),
        "consumption_mw": np.round(consumption_mw, 2),
    })


if __name__ == "__main__":
    out_dir = Path("data")
    out_dir.mkdir(parents=True, exist_ok=True)
    generate_dataset(seed=42, heatwave=False).to_csv(out_dir / "train_val.csv", index=False)
    generate_dataset(seed=99, heatwave=True).to_csv(out_dir / "heatwave.csv", index=False)
