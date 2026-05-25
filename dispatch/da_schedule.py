# -*- coding: utf-8 -*-
"""
日前简化调度（单节点水风光）：

计划阶段：根据负荷与新能源预测，确定水电出力计划与旋转备用预留；
执行阶段：用实际新能源出力结算弃电（溢出）与缺供（不足）。

非全流域优化，不含机组组合、不含网约束。
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from dispatch.config_dispatch import (
    COST_DEFICIT,
    COST_RESERVE_MW,
    COST_SPILL,
    HYDRO_RAMP_MW,
    RESERVE_SIGMA_MULT,
)


@dataclass
class ScheduleResult:
    hydro_plan: np.ndarray
    reserve_margin: float
    spill_mwh: float
    deficit_mwh: float
    reserve_mwh: float
    total_cost: float
    spill_series: np.ndarray
    deficit_series: np.ndarray


def _clip_ramp(p: np.ndarray, p_prev: float, ramp: float) -> np.ndarray:
    out = p.copy()
    prev = p_prev
    for t in range(len(out)):
        out[t] = np.clip(out[t], prev - ramp, prev + ramp)
        prev = out[t]
    return out


def day_ahead_plan(
    load: np.ndarray,
    ren_forecast: np.ndarray,
    hydro_cap: float,
    hydro_min: float = 0.0,
    ren_sigma: float = 0.0,
    reserve_mult: float = RESERVE_SIGMA_MULT,
    p_hydro_init: float | None = None,
) -> tuple[np.ndarray, float]:
    """
    计划：水电 ≈ 负荷 - 新能源预测 + 备用裕度，再裁剪到装机与爬坡。
    """
    margin = reserve_mult * ren_sigma
    target = load - ren_forecast + margin
    p0 = float(p_hydro_init if p_hydro_init is not None else hydro_cap * 0.5)
    plan = np.clip(target, hydro_min, hydro_cap)
    plan = _clip_ramp(plan, p0, HYDRO_RAMP_MW)
    return plan, margin


def realize(
    load: np.ndarray,
    ren_actual: np.ndarray,
    hydro_plan: np.ndarray,
    reserve_margin: float,
) -> ScheduleResult:
    """执行：固定水电计划，用实际新能源与负荷结算溢出与缺供。"""
    net = hydro_plan + ren_actual - load
    spill = np.maximum(net, 0.0)
    deficit = np.maximum(-net, 0.0)
    reserve_mwh = reserve_margin * len(load)
    cost = (
        COST_SPILL * spill.sum()
        + COST_DEFICIT * deficit.sum()
        + COST_RESERVE_MW * reserve_mwh
    )
    return ScheduleResult(
        hydro_plan=hydro_plan,
        reserve_margin=reserve_margin,
        spill_mwh=float(spill.sum()),
        deficit_mwh=float(deficit.sum()),
        reserve_mwh=float(reserve_mwh),
        total_cost=float(cost),
        spill_series=spill,
        deficit_series=deficit,
    )


def run_window(
    load: np.ndarray,
    ren_actual: np.ndarray,
    ren_forecast: np.ndarray,
    hydro_cap: float,
    ren_sigma: float,
    reserve_mult: float = RESERVE_SIGMA_MULT,
    p_hydro_init: float | None = None,
) -> ScheduleResult:
    plan, margin = day_ahead_plan(
        load,
        ren_forecast,
        hydro_cap,
        ren_sigma=ren_sigma,
        reserve_mult=reserve_mult,
        p_hydro_init=p_hydro_init,
    )
    return realize(load, ren_actual, plan, margin)
