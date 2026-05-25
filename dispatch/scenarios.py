# -*- coding: utf-8 -*-
"""预测情景：完美、新能源持久性、鲁棒备用、水电 LSTM 等。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np

from config import PRED_LEN, SEQ_LEN
from dispatch.da_schedule import ScheduleResult, run_window


@dataclass
class ScenarioSpec:
    name: str
    description: str


def ren_persistence(ren: np.ndarray, start: int) -> np.ndarray:
    v = float(ren[start + SEQ_LEN - 1])
    return np.full(PRED_LEN, v, dtype=np.float64)


def hydro_plan_from_load(load: np.ndarray, ren_fcast: np.ndarray, cap: float, sigma: float, mult: float) -> np.ndarray:
    from dispatch.da_schedule import day_ahead_plan

    plan, _ = day_ahead_plan(load, ren_fcast, cap, ren_sigma=sigma, reserve_mult=mult)
    return plan


def evaluate_scenario(
    name: str,
    df_len: int,
    load: np.ndarray,
    hydro: np.ndarray,
    ren: np.ndarray,
    hydro_cap: float,
    ren_sigma: float,
    starts: np.ndarray,
    planner: Callable[..., tuple[np.ndarray, np.ndarray, float]],
) -> dict:
    """planner(start_idx) -> (load_w, ren_act_w, ren_fcast_w) or hydro plan override."""
    spills, deficits, costs, reserves = [], [], [], []
    for i in starts:
        load_w, ren_act_w, ren_fcast_w, hydro_plan, margin = planner(int(i))
        if hydro_plan is None:
            res = run_window(load_w, ren_act_w, ren_fcast_w, hydro_cap, ren_sigma)
        else:
            from dispatch.da_schedule import realize

            res = realize(load_w, ren_act_w, hydro_plan, margin)
        spills.append(res.spill_mwh)
        deficits.append(res.deficit_mwh)
        costs.append(res.total_cost)
        reserves.append(res.reserve_mwh)
    return {
        "scenario": name,
        "n_windows": len(starts),
        "mean_spill_mwh": float(np.mean(spills)),
        "mean_deficit_mwh": float(np.mean(deficits)),
        "mean_reserve_mwh": float(np.mean(reserves)),
        "mean_total_cost": float(np.mean(costs)),
        "p95_deficit_mwh": float(np.percentile(deficits, 95)),
        "p95_spill_mwh": float(np.percentile(spills, 95)),
    }
