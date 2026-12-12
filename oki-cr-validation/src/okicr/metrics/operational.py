"""Операційні метрики БЗ для проєкцій DDoS і фішингу."""

from __future__ import annotations

from typing import Dict, Tuple

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)


def detection_rate(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Частка виявлених атакувальних потоків (true positive rate)."""
    return float(recall_score(y_true, y_pred, zero_division=0.0))


def false_alarm_rate(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Частка хибних тривог (false positive rate)."""
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    if cm.shape == (2, 2):
        tn, fp, fn, tp = cm.ravel()
        if (tn + fp) > 0:
            return float(fp / (tn + fp))
    return 0.0


def time_to_detection(
    timestamps: np.ndarray,
    y_true: np.ndarray,
    y_pred: np.ndarray,
) -> float:
    """Середній час до виявлення (від початку атаки до першого true positive)."""
    attack_starts = []
    in_attack = False
    for i, label in enumerate(y_true):
        if label == 1 and not in_attack:
            attack_starts.append(i)
            in_attack = True
        elif label == 0:
            in_attack = False

    detection_times = []
    for start_idx in attack_starts:
        for j in range(start_idx, len(y_pred)):
            if y_pred[j] == 1:
                detection_times.append(timestamps[j] - timestamps[start_idx])
                break

    if not detection_times:
        return float('inf')
    return float(np.mean(detection_times))


def availability_recovery_fraction(
    service_levels: np.ndarray,
    threshold: float = 0.5,
) -> float:
    """Частка відновленої доступності після інциденту."""
    below = service_levels < threshold
    if not np.any(below):
        return 1.0
    last_below = np.max(np.where(below))
    if last_below >= len(service_levels) - 1:
        return 0.0
    recovery = service_levels[last_below + 1:]
    return float(np.mean(recovery >= threshold))


def compute_bz_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    timestamps: np.ndarray | None = None,
) -> Dict[str, float]:
    """Обчислити повний набір операційних метрик для одного БЗ."""
    metrics = {
        "detection_rate": detection_rate(y_true, y_pred),
        "false_alarm_rate": false_alarm_rate(y_true, y_pred),
        "precision": float(precision_score(y_true, y_pred, zero_division=0.0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0.0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0.0)),
    }
    if timestamps is not None:
        metrics["time_to_detection"] = time_to_detection(timestamps, y_true, y_pred)
    return metrics
