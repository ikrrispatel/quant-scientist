"""Small interpretable predictive baselines."""

from __future__ import annotations

import numpy as np
import pandas as pd


def historical_mean_predict(train_target: pd.Series, n_rows: int) -> np.ndarray:
    return np.repeat(float(train_target.mean()), n_rows)


def ridge_predict(
    train_x: pd.DataFrame, train_y: pd.Series, predict_x: pd.DataFrame, *, alpha: float = 1.0
) -> np.ndarray:
    """Fit ridge with train-only standardization and a deterministic solve."""

    x_train = train_x.to_numpy(dtype=float)
    x_predict = predict_x.to_numpy(dtype=float)
    y_train = train_y.to_numpy(dtype=float)
    mean = x_train.mean(axis=0)
    scale = x_train.std(axis=0, ddof=0)
    scale[scale == 0] = 1.0
    x_train = (x_train - mean) / scale
    x_predict = (x_predict - mean) / scale
    x_train = np.column_stack([np.ones(len(x_train)), x_train])
    x_predict = np.column_stack([np.ones(len(x_predict)), x_predict])
    penalty = np.eye(x_train.shape[1]) * alpha
    penalty[0, 0] = 0.0
    coefficients = np.linalg.solve(x_train.T @ x_train + penalty, x_train.T @ y_train)
    return x_predict @ coefficients
