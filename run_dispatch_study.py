# -*- coding: utf-8 -*-
"""
预测 → 决策：情景化日前调度与备用/弃电/缺供成本分析。

用法:
  python run_dispatch_study.py
  python plot_dispatch_figures.py
"""
from __future__ import annotations

import json
import numpy as np

from config import PRED_LEN, RESULTS_DIR, SEQ_LEN
from dispatch.basin_data import align_lstm_hydro_forecast, load_basin_hourly, test_window_starts
from dispatch.config_dispatch import MAX_EVAL_WINDOWS, RESERVE_SIGMA_MULT
from dispatch.da_schedule import day_ahead_plan, realize, run_window

RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def ren_persistence(ren: np.ndarray, start: int) -> np.ndarray:
    v = float(ren[start + SEQ_LEN - 1])
    return np.full(PRED_LEN, v, dtype=np.float64)


def persistence_sigma(ren: np.ndarray, train_end: int, sample_max: int = 3000) -> float:
    errs = []
    need = SEQ_LEN + PRED_LEN
    for i in range(0, train_end - need, 24):
        f = ren_persistence(ren, i)
        a = ren[i + SEQ_LEN : i + SEQ_LEN + PRED_LEN]
        errs.append(f - a)
        if len(errs) * PRED_LEN >= sample_max:
            break
    e = np.concatenate(errs)
    return float(np.sqrt(np.mean(e**2)))


def main() -> None:
    df = load_basin_hourly()
    n = len(df)
    load = df["system_load"].values.astype(np.float64)
    hydro = df["hydro_mw"].values.astype(np.float64)
    lhk = df["lianghekou_mw"].values.astype(np.float64)
    ren = df["renewable_mw"].values.astype(np.float64)

    train_end = int(0.7 * n)
    scale_ratio = float(np.median(hydro[:train_end] / np.maximum(lhk[:train_end], 1.0)))
    hydro_cap = float(np.quantile(hydro[:train_end], 0.995) * 1.02)
    sigma = persistence_sigma(ren, train_end)

    all_starts = test_window_starts(n)
    win_id_by_start = {int(s): k for k, s in enumerate(all_starts)}
    starts = all_starts
    if MAX_EVAL_WINDOWS and len(starts) > MAX_EVAL_WINDOWS:
        rng = np.random.default_rng(42)
        starts = np.sort(rng.choice(starts, MAX_EVAL_WINDOWS, replace=False))

    lstm_df = align_lstm_hydro_forecast(df, RESULTS_DIR / "lstm_predictions.npz")
    lstm_by_win: dict[int, np.ndarray] = {}
    if len(lstm_df):
        for wid, g in lstm_df.groupby("window_id"):
            g = g.sort_values("hour_offset")
            lstm_by_win[int(wid)] = g["hydro_lstm_mw"].values.astype(np.float64)

    def slice_win(i: int):
        sl = slice(i + SEQ_LEN, i + SEQ_LEN + PRED_LEN)
        return load[sl], ren[sl], hydro[sl], lhk[sl]

    specs = [
        ("S1_oracle_renewable", "新能源预测=实际；水电计划=负荷-预测+鲁棒备用"),
        ("S2_ren_persistence", "新能源持久性预测；鲁棒备用"),
        ("S3_no_reserve", "新能源持久性；备用裕度=0"),
        ("S4_hydro_lstm_plan", "水电计划=LSTM(两河口)×全流域缩放比；新能源实际结算"),
        ("S5_hydro_perfect", "水电执行=实际；新能源持久性预测"),
    ]

    scenarios_out = []
    for key, desc in specs:
        spills, deficits, costs, reserves = [], [], [], []
        for i in starts:
            i = int(i)
            lw, rw, hw, lh = slice_win(i)
            rf = rw.copy() if key == "S1_oracle_renewable" else ren_persistence(ren, i)

            if key == "S3_no_reserve":
                plan, margin = day_ahead_plan(lw, rf, hydro_cap, ren_sigma=sigma, reserve_mult=0.0)
                res = realize(lw, rw, plan, margin)
            elif key == "S4_hydro_lstm_plan":
                wid = win_id_by_start.get(i)
                if wid is None or wid not in lstm_by_win:
                    continue
                plan = np.clip(lstm_by_win[wid] * scale_ratio, 0, hydro_cap)
                res = realize(lw, rw, plan, RESERVE_SIGMA_MULT * sigma)
            elif key == "S5_hydro_perfect":
                plan, margin = day_ahead_plan(lw, rf, hydro_cap, ren_sigma=sigma)
                res = realize(lw, rw, hw, margin)
            else:
                res = run_window(lw, rw, rf, hydro_cap, sigma, reserve_mult=RESERVE_SIGMA_MULT)

            spills.append(res.spill_mwh)
            deficits.append(res.deficit_mwh)
            costs.append(res.total_cost)
            reserves.append(res.reserve_mwh)

        scenarios_out.append(
            {
                "scenario": key,
                "description": desc,
                "n_windows": len(costs),
                "ren_forecast_sigma_mw": sigma,
                "hydro_cap_mw": hydro_cap,
                "mean_spill_mwh": float(np.mean(spills)),
                "mean_deficit_mwh": float(np.mean(deficits)),
                "mean_reserve_mwh": float(np.mean(reserves)),
                "mean_total_cost": float(np.mean(costs)),
                "p95_deficit_mwh": float(np.percentile(deficits, 95)),
                "p95_spill_mwh": float(np.percentile(spills, 95)),
            }
        )

    sensitivity = []
    for k in [0.0, 0.5, 1.0, 1.5, 2.0]:
        costs, deficits = [], []
        for i in starts:
            i = int(i)
            lw, rw, _, _ = slice_win(i)
            rf = ren_persistence(ren, i)
            rf_k = rw + k * (rf - rw)
            res = run_window(lw, rw, rf_k, hydro_cap, sigma)
            costs.append(res.total_cost)
            deficits.append(res.deficit_mwh)
        sensitivity.append(
            {
                "error_scale_k": k,
                "mean_total_cost": float(np.mean(costs)),
                "mean_deficit_mwh": float(np.mean(deficits)),
            }
        )

    i0 = int(starts[len(starts) // 2])
    lw, rw, hw, _ = slice_win(i0)
    rf = ren_persistence(ren, i0)
    plan_s2, _ = day_ahead_plan(lw, rf, hydro_cap, ren_sigma=sigma)
    res_s2 = run_window(lw, rw, rf, hydro_cap, sigma)
    res_s3 = run_window(lw, rw, rf, hydro_cap, sigma, reserve_mult=0.0)

    report = {
        "model_scope": "单节点聚合：水电可调=三站之和，新能源=风+光；非潮流/机组组合",
        "cost_weights": {"spill": 1.0, "deficit": 15.0, "reserve_per_mwh": 8.0},
        "hydro_scale_ratio_lhk_to_total": scale_ratio,
        "scenarios": scenarios_out,
        "forecast_error_sensitivity": sensitivity,
        "example_window": {
            "timestamp_start": str(df.loc[i0 + SEQ_LEN, "timestamp"]),
            "load_mw": lw.tolist(),
            "renewable_actual_mw": rw.tolist(),
            "renewable_forecast_mw": rf.tolist(),
            "hydro_actual_mw": hw.tolist(),
            "hydro_plan_S2_mw": plan_s2.tolist(),
            "S2_cost": res_s2.total_cost,
            "S2_spill_mwh": res_s2.spill_mwh,
            "S2_deficit_mwh": res_s2.deficit_mwh,
            "S3_cost": res_s3.total_cost,
            "S3_spill_mwh": res_s3.spill_mwh,
            "S3_deficit_mwh": res_s3.deficit_mwh,
        },
        "interpretation": [
            "mean_total_cost = 弃电×1 + 缺供×15 + 备用×8（相对单位）",
            "合成数据常出现负荷 > 水电装机+新能源，缺供为结构性外购电，非仅预测误差",
            "S3 vs S2：取消备用费可降低总成本，但 p95 缺供上升",
            "S4 vs S2：水电 LSTM 计划劣于负荷跟踪计划时，运行代价显著上升",
            "sensitivity 中 k 放大新能源预测误差",
        ],
    }

    out = RESULTS_DIR / "dispatch_study.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(json.dumps(scenarios_out, indent=2, ensure_ascii=False))
    print("已写入", out)


if __name__ == "__main__":
    main()
