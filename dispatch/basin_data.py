# -*- coding: utf-8 -*-
"""聚合流域小时数据：负荷、水电、风电、光伏。"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from config import DATA_DIR, PRED_LEN, SEQ_LEN, TRAIN_RATIO, VAL_RATIO


def load_basin_hourly(data_dir: Path | None = None) -> pd.DataFrame:
    data_dir = data_dir or DATA_DIR
    load_df = pd.read_csv(data_dir / "yalong_load.csv", parse_dates=["timestamp"])
    hydro = pd.read_csv(data_dir / "yalong_hydropower.csv", parse_dates=["timestamp"])
    pv = pd.read_csv(data_dir / "yalong_pv.csv", parse_dates=["timestamp"])
    wind = pd.read_csv(data_dir / "yalong_wind.csv", parse_dates=["timestamp"])

    h = hydro.groupby("timestamp", as_index=False)["power_output"].sum().rename(columns={"power_output": "hydro_mw"})
    p = pv.groupby("timestamp", as_index=False)["power_output"].sum().rename(columns={"power_output": "pv_mw"})
    w = wind.groupby("timestamp", as_index=False)["power_output"].sum().rename(columns={"power_output": "wind_mw"})

    df = load_df.merge(h, on="timestamp").merge(p, on="timestamp").merge(w, on="timestamp")
    df["renewable_mw"] = df["pv_mw"] + df["wind_mw"]
    lhk = hydro[hydro["station"] == "lianghekou"][["timestamp", "power_output"]].rename(
        columns={"power_output": "lianghekou_mw"}
    )
    df = df.merge(lhk, on="timestamp", how="left")
    df = df.sort_values("timestamp").reset_index(drop=True)
    return df


def test_window_starts(n: int) -> np.ndarray:
    need = SEQ_LEN + PRED_LEN
    train_size = int(TRAIN_RATIO * n)
    val_size = int(VAL_RATIO * n)
    val_end = train_size + val_size
    return np.arange(val_end - need, n - need, dtype=np.int64)


def align_lstm_hydro_forecast(df: pd.DataFrame, npz_path: Path) -> pd.DataFrame:
    """将 LSTM 24h 预测对齐到每个测试窗起点（两河口单站，此处近似为水电调度参考）。"""
    if not npz_path.exists():
        return pd.DataFrame()
    z = np.load(npz_path)
    pred = z["predictions"]  # (n_win, 24)
    n = len(df)
    starts = test_window_starts(n)
    rows = []
    for k, i in enumerate(starts[: len(pred)]):
        for h in range(PRED_LEN):
            t = i + SEQ_LEN + h
            rows.append(
                {
                    "window_id": k,
                    "start_idx": int(i),
                    "hour_offset": h,
                    "timestamp": df.loc[t, "timestamp"],
                    "hydro_lstm_mw": float(pred[k, h]),
                }
            )
    return pd.DataFrame(rows)
