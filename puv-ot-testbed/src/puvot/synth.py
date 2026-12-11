"""Synthetic stream generator for UMSF experiments.

Generates process histories with known ground truth, independent innovations
between sessions, controllable attack patterns and label quality schedules.
"""
import hashlib
from dataclasses import dataclass

import numpy as np
import pandas as pd

from puvot.seeds import derive_seed


@dataclass
class SynthConfig:
    n_channels: int = 86
    batch_size: int = 100
    n_batches: int = 150
    attack_fraction: float = 0.055
    lag1_autocorrelation: float = 0.3
    discordant_per_batch: int = 5
    altered_feedback_start: int = 30
    altered_feedback_end: int = 64


def generate_session(session_id: int, seed: int, config: SynthConfig | None = None) -> dict:
    """Generate a complete synthetic session with known truth state."""
    if config is None:
        config = SynthConfig()
    rng = np.random.default_rng(seed)

    n_obs = config.n_batches * config.batch_size
    n_attack = int(n_obs * config.attack_fraction)

    truth = np.zeros(n_obs, dtype=int)
    attack_positions = rng.choice(n_obs, size=n_attack, replace=False)
    truth[attack_positions] = 1

    # Sensor values with lag-1 autocorrelation
    values = np.zeros((n_obs, config.n_channels))
    values[0] = rng.standard_normal(config.n_channels)
    for t in range(1, n_obs):
        innovation = rng.standard_normal(config.n_channels)
        values[t] = config.lag1_autocorrelation * values[t - 1] + \
                     np.sqrt(1 - config.lag1_autocorrelation ** 2) * innovation
        if truth[t] == 1:
            values[t] += rng.uniform(0.5, 2.0, config.n_channels)

    # Clean labels = truth
    clean_labels = truth.copy()

    # Altered labels for affected batches
    altered_labels = truth.copy()
    for b in range(config.altered_feedback_start, config.altered_feedback_end + 1):
        start = b * config.batch_size
        end = start + config.batch_size
        # Select discordant_per_batch positions uniformly
        batch_seed = derive_seed(session_id, seed, b, "discordant")
        batch_rng = np.random.default_rng(batch_seed)
        disc_idx = batch_rng.choice(config.batch_size, size=config.discordant_per_batch, replace=False)
        for idx in disc_idx:
            altered_labels[start + idx] = 1 - altered_labels[start + idx]

    data_hash = hashlib.sha256(values.tobytes() + truth.tobytes()).hexdigest()

    return {
        "session_id": session_id,
        "seed": seed,
        "values": values,
        "truth": truth,
        "clean_labels": clean_labels,
        "altered_labels": altered_labels,
        "data_hash": data_hash,
        "config": config,
    }


def compare_with_hai(synth_stats: dict, hai_stats: dict) -> dict:
    """Compare synthetic and HAI stream statistics."""
    return {
        "attack_fraction": {
            "synth": synth_stats["attack_fraction"],
            "hai": hai_stats.get("attack_fraction", "N/A"),
        },
        "lag1_autocorr": {
            "synth": synth_stats["lag1_autocorr"],
            "hai": hai_stats.get("lag1_autocorr", "N/A"),
        },
    }
