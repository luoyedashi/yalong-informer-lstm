# -*- coding: utf-8 -*-
"""非深度学习基线：持久性、周季节朴素、单变量岭回归。"""
from __future__ import annotations

import numpy as np
from sklearn.linear_model import Ridge

from config import LABEL_LEN, PRED_LEN, SEQ_LEN


def _true_window(data: np.ndarray, i: int, n_target_idx: int) -> np.ndarray:
    return data[i + SEQ_LEN : i + SEQ_LEN + PRED_LEN, n_target_idx].copy()


def persistence_last(data: np.ndarray, indices: np.ndarray, n_target_idx: int) -> np.ndarray:
    """用编码器末时刻出力重复未来 24 h。"""
    out = np.zeros((len(indices), PRED_LEN), dtype=np.float32)
    for j, i in enumerate(indices):
        last = data[int(i) + SEQ_LEN - 1, n_target_idx]
        out[j, :] = last
    return out


def seasonal_week(data: np.ndarray, indices: np.ndarray, n_target_idx: int) -> np.ndarray:
    """用 168 h 前的同期出力作为预测（周周期）。"""
    out = np.zeros((len(indices), PRED_LEN), dtype=np.float32)
    lag = 168
    for j, i in enumerate(indices):
        i = int(i)
        for h in range(PRED_LEN):
            src = i + SEQ_LEN + h - lag
            if src >= 0:
                out[j, h] = data[src, n_target_idx]
            else:
                out[j, h] = data[i + SEQ_LEN - 1, n_target_idx]
    return out


def ridge_ar(
    data: np.ndarray,
    train_indices: np.ndarray,
    test_indices: np.ndarray,
    n_target_idx: int,
) -> np.ndarray:
    """用过去 168 h 出力单变量 + 岭回归，多步直接输出 24 维。"""
    x_tr, y_tr = [], []
    for i in train_indices:
        i = int(i)
        x_tr.append(data[i : i + SEQ_LEN, n_target_idx])
        y_tr.append(_true_window(data, i, n_target_idx))
    model = Ridge(alpha=1.0)
    model.fit(np.stack(x_tr), np.stack(y_tr))
    x_te = np.stack([data[int(i) : int(i) + SEQ_LEN, n_target_idx] for i in test_indices])
    return model.predict(x_te).astype(np.float32)


def collect_true(data: np.ndarray, indices: np.ndarray, n_target_idx: int) -> np.ndarray:
    return np.stack([_true_window(data, int(i), n_target_idx) for i in indices])
