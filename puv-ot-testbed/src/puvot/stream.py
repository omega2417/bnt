"""Data stream handling: HAI 23.05 loading and batch creation."""
import hashlib
from pathlib import Path
from typing import Iterator

import numpy as np
import pandas as pd


HAI_URL = "https://github.com/icsdataset/hai/tree/master/hai-23.05"
HAI_TEST1_FILENAME = "test1.csv"


def load_hai_test1(data_dir: Path) -> pd.DataFrame:
    """Load HAI 23.05 test1 dataset."""
    path = data_dir / HAI_TEST1_FILENAME
    if not path.exists():
        raise FileNotFoundError(
            f"HAI test1 not found at {path}. "
            f"Download from {HAI_URL}"
        )
    df = pd.read_csv(path)
    return df


def select_numeric_channels(df: pd.DataFrame, n_channels: int = 86) -> pd.DataFrame:
    """Select the 86 numeric sensor channels."""
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if "Attack" in numeric_cols:
        numeric_cols.remove("Attack")
    if "timestamp" in numeric_cols:
        numeric_cols.remove("timestamp")
    return df[numeric_cols[:n_channels]]


def compute_features(values: pd.DataFrame) -> pd.DataFrame:
    """86 raw values + first differences = 172 features."""
    diffs = values.diff().fillna(0)
    diffs.columns = [f"{c}_diff" for c in diffs.columns]
    return pd.concat([values, diffs], axis=1)


def split_stream(df: pd.DataFrame, initial_size: int = 9000,
                 anchor_size: int = 1200, batch_size: int = 100,
                 num_batches: int = 450):
    """Split into initial training, anchor, and 450 batches of 100."""
    n_total = initial_size + num_batches * batch_size  # 54000
    if len(df) < n_total:
        raise ValueError(f"Need {n_total} rows, got {len(df)}")

    initial = df.iloc[:initial_size]
    # Anchor: 1200 from initial, non-overlapping with training
    # 120 attacks, disjoint from main training data
    batches_start = initial_size
    stream_batches = []
    for i in range(num_batches):
        start = batches_start + i * batch_size
        end = start + batch_size
        stream_batches.append(df.iloc[start:end])

    return initial, stream_batches


def batch_hash(batch_df: pd.DataFrame) -> str:
    """Deterministic hash of a batch for integrity checks."""
    data = batch_df.values.tobytes()
    return hashlib.sha256(data).hexdigest()
