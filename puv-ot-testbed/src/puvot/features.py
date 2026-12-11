"""Feature engineering: 86 sensor values + first differences."""
import numpy as np
import pandas as pd


def extract_features(batch: pd.DataFrame, n_channels: int = 86) -> np.ndarray:
    """Extract features from a batch: raw values + first differences."""
    numeric = batch.select_dtypes(include=[np.number])
    cols = [c for c in numeric.columns if c not in ("Attack", "timestamp")][:n_channels]
    values = numeric[cols].values

    diffs = np.diff(values, axis=0, prepend=values[:1])
    return np.hstack([values, diffs])


def extract_labels(batch: pd.DataFrame) -> np.ndarray:
    """Extract binary attack labels."""
    if "Attack" in batch.columns:
        return (batch["Attack"].values > 0).astype(int)
    return np.zeros(len(batch), dtype=int)
