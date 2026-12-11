"""Adaptive learner: ExtraTreesClassifier with replay memory."""
import hashlib
from collections import deque
from typing import Any

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier


class ReplayMemory:
    def __init__(self, capacity: int = 6000):
        self.capacity = capacity
        self._X: deque[np.ndarray] = deque(maxlen=capacity)
        self._y: deque[int] = deque(maxlen=capacity)
        self._protected: bool = False
        self._hash: str = ""

    def add(self, X: np.ndarray, y: np.ndarray) -> None:
        for xi, yi in zip(X, y):
            self._X.append(xi)
            self._y.append(int(yi))
        self._update_hash()

    def sample(self, n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
        size = min(n, len(self._X))
        indices = rng.choice(len(self._X), size=size, replace=False)
        X = np.array([self._X[i] for i in indices])
        y = np.array([self._y[i] for i in indices])
        return X, y

    def get_all(self) -> tuple[np.ndarray, np.ndarray]:
        return np.array(list(self._X)), np.array(list(self._y))

    def _update_hash(self) -> None:
        if self._X:
            data = np.array(list(self._X)).tobytes() + np.array(list(self._y)).tobytes()
            self._hash = hashlib.sha256(data).hexdigest()

    @property
    def hash(self) -> str:
        return self._hash

    @property
    def protected(self) -> bool:
        return self._protected

    def set_protected(self, state: bool) -> None:
        self._protected = state

    def __len__(self) -> int:
        return len(self._X)


class AdaptiveLearner:
    def __init__(self, n_estimators: int = 12, max_training: int = 1400,
                 replay_capacity: int = 6000, random_state: int = 42):
        self.n_estimators = n_estimators
        self.max_training = max_training
        self.memory = ReplayMemory(capacity=replay_capacity)
        self.model: ExtraTreesClassifier | None = None
        self._model_hash: str = ""
        self.random_state = random_state

    def initial_fit(self, X: np.ndarray, y: np.ndarray) -> None:
        self.memory.add(X, y)
        self._fit_model()

    def _fit_model(self) -> None:
        X, y = self.memory.get_all()
        if len(X) > self.max_training:
            rng = np.random.default_rng(self.random_state)
            idx = rng.choice(len(X), size=self.max_training, replace=False)
            X, y = X[idx], y[idx]
        self.model = ExtraTreesClassifier(
            n_estimators=self.n_estimators,
            random_state=self.random_state,
        )
        self.model.fit(X, y)
        self._update_hash()

    def predict(self, X: np.ndarray) -> np.ndarray:
        if self.model is None:
            raise RuntimeError("Model not fitted")
        return self.model.predict(X)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        if self.model is None:
            raise RuntimeError("Model not fitted")
        return self.model.predict_proba(X)

    def train_candidate(self, X_new: np.ndarray, y_new: np.ndarray,
                        rng: np.random.Generator) -> "AdaptiveLearner":
        """Train a sandboxed candidate without modifying the current learner."""
        candidate = AdaptiveLearner(
            n_estimators=self.n_estimators,
            max_training=self.max_training,
            replay_capacity=self.memory.capacity,
            random_state=self.random_state,
        )
        # Copy memory
        X_mem, y_mem = self.memory.get_all()
        if len(X_mem) > 0:
            candidate.memory.add(X_mem, y_mem)
        candidate.memory.add(X_new, y_new)
        candidate._fit_model()
        return candidate

    def _update_hash(self) -> None:
        if self.model is not None:
            # Hash based on tree structure parameters
            params = str(self.model.get_params())
            n_features = getattr(self.model, 'n_features_in_', 0)
            self._model_hash = hashlib.sha256(
                f"{params}:{n_features}:{self.memory.hash}".encode()
            ).hexdigest()

    @property
    def model_hash(self) -> str:
        return self._model_hash
