# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, Dataset

from config import (
    DATA_DIR,
    FEATURE_COLS,
    LABEL_LEN,
    PRED_LEN,
    SEQ_LEN,
    STATION,
    TARGET_COL,
    TRAIN_RATIO,
    VAL_RATIO,
)


def load_merged_dataframe(data_dir: Path | None = None) -> pd.DataFrame:
    data_dir = data_dir or DATA_DIR
    weather = pd.read_csv(data_dir / "yalong_weather.csv", parse_dates=["timestamp"])
    hydro = pd.read_csv(data_dir / "yalong_hydropower.csv", parse_dates=["timestamp"])
    sub = hydro[hydro["station"] == STATION].copy()
    df = pd.merge(weather, sub, on="timestamp", how="inner").sort_values("timestamp")
    return df


def prepare_arrays(df: pd.DataFrame):
    n = len(df)
    train_size = int(TRAIN_RATIO * n)
    val_size = int(VAL_RATIO * n)
    cols = FEATURE_COLS + [TARGET_COL]
    train_slice = df.iloc[:train_size][cols].values
    scaler = StandardScaler().fit(train_slice)
    data = scaler.transform(df[cols].values).astype(np.float32)
    n_feat = len(cols)
    return data, train_size, val_size, n, scaler, n_feat


def split_indices(train_size: int, val_size: int, n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    need = SEQ_LEN + LABEL_LEN + PRED_LEN
    train_end = train_size
    val_end = train_size + val_size
    train_idx = np.arange(0, train_end - need, dtype=np.int64)
    val_idx = np.arange(train_end - need, val_end - need, dtype=np.int64)
    test_idx = np.arange(val_end - need, n - need, dtype=np.int64)
    return train_idx, val_idx, test_idx


class SeqForecastDataset(Dataset):
    """LSTM：输入 [seq_len, n_feat]，目标 [pred_len] 出力（最后一维）。"""

    def __init__(self, data: np.ndarray, indices: np.ndarray, n_target_idx: int = -1):
        self.data = data
        self.indices = indices
        self.n_target_idx = n_target_idx

    def __len__(self) -> int:
        return len(self.indices)

    def __getitem__(self, idx: int):
        i = int(self.indices[idx])
        x = self.data[i : i + SEQ_LEN]
        y = self.data[i + SEQ_LEN : i + SEQ_LEN + PRED_LEN, self.n_target_idx]
        return torch.from_numpy(x), torch.from_numpy(y)


class InformerDataset(Dataset):
    """Informer 编码器—解码器样本。"""

    def __init__(self, data: np.ndarray, indices: np.ndarray, n_target_idx: int = -1):
        self.data = data
        self.indices = indices
        self.n_target_idx = n_target_idx

    def __len__(self) -> int:
        return len(self.indices)

    def __getitem__(self, idx: int):
        i = int(self.indices[idx])
        seq_x = self.data[i : i + SEQ_LEN]
        seq_y = self.data[i + SEQ_LEN - LABEL_LEN : i + SEQ_LEN + PRED_LEN]
        dec_inp = np.zeros_like(seq_y)
        dec_inp[:LABEL_LEN] = seq_y[:LABEL_LEN]
        target = seq_y[LABEL_LEN:, self.n_target_idx]
        return (
            torch.from_numpy(seq_x),
            torch.from_numpy(dec_inp),
            torch.from_numpy(target),
        )


def build_loaders(batch_size: int, data_dir: Path | None = None):
    df = load_merged_dataframe(data_dir)
    data, train_size, val_size, n, scaler, n_feat = prepare_arrays(df)
    train_idx, val_idx, test_idx = split_indices(train_size, val_size, n)
    n_target_idx = n_feat - 1

    lstm_tr = SeqForecastDataset(data, train_idx, n_target_idx)
    lstm_va = SeqForecastDataset(data, val_idx, n_target_idx)
    lstm_te = SeqForecastDataset(data, test_idx, n_target_idx)

    inf_tr = InformerDataset(data, train_idx, n_target_idx)
    inf_va = InformerDataset(data, val_idx, n_target_idx)
    inf_te = InformerDataset(data, test_idx, n_target_idx)

    loaders = {
        "lstm": {
            "train": DataLoader(lstm_tr, batch_size=batch_size, shuffle=True, num_workers=0),
            "val": DataLoader(lstm_va, batch_size=batch_size, shuffle=False, num_workers=0),
            "test": DataLoader(lstm_te, batch_size=batch_size, shuffle=False, num_workers=0),
        },
        "informer": {
            "train": DataLoader(inf_tr, batch_size=batch_size, shuffle=True, num_workers=0),
            "val": DataLoader(inf_va, batch_size=batch_size, shuffle=False, num_workers=0),
            "test": DataLoader(inf_te, batch_size=batch_size, shuffle=False, num_workers=0),
        },
    }
    meta = {
        "n_feat": n_feat,
        "train_size": len(train_idx),
        "val_size": len(val_idx),
        "test_size": len(test_idx),
        "scaler": scaler,
        "n_target_idx": n_target_idx,
    }
    return loaders, meta
