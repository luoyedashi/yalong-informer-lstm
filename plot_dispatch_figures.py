# -*- coding: utf-8 -*-
"""调度情景分析图：Fig4 成本对比，Fig5 示例日平衡。"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from config import FIGURES_DIR, RESULTS_DIR

plt.rcParams.update(
    {
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans"],
        "axes.unicode_minus": False,
        "font.size": 10,
        "axes.linewidth": 0.8,
    }
)


def main() -> None:
    path = RESULTS_DIR / "dispatch_study.json"
    if not path.exists():
        raise FileNotFoundError("请先运行 python run_dispatch_study.py")

    with open(path, encoding="utf-8") as f:
        rep = json.load(f)

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    scenarios = rep["scenarios"]
    names = [s["scenario"].replace("_", "\n") for s in scenarios]
    costs = [s["mean_total_cost"] for s in scenarios]
    deficits = [s["mean_deficit_mwh"] for s in scenarios]
    spills = [s["mean_spill_mwh"] for s in scenarios]

    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    x = np.arange(len(names))
    colors = ["#484E78", "#6B8E7A", "#C45C4A", "#8B7AA8", "#5A9BD5"][: len(names)]

    axes[0].bar(x, costs, color=colors)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(names, fontsize=7)
    axes[0].set_ylabel("平均总成本（相对单位）")
    axes[0].set_title("Fig4-a  情景总成本")

    axes[1].bar(x, deficits, color=colors)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(names, fontsize=7)
    axes[1].set_ylabel("MWh")
    axes[1].set_title("Fig4-b  平均缺供电量")

    axes[2].bar(x, spills, color=colors)
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(names, fontsize=7)
    axes[2].set_ylabel("MWh")
    axes[2].set_title("Fig4-c  平均弃电/溢出")

    fig.suptitle("预测误差对简化日调度代价的影响（合成流域）", fontsize=11, y=1.02)
    fig.tight_layout()
    for ext in ("png", "pdf", "svg"):
        fig.savefig(FIGURES_DIR / f"Fig4_dispatch_scenarios.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)

    sens = rep["forecast_error_sensitivity"]
    ks = [d["error_scale_k"] for d in sens]
    fig2, ax2 = plt.subplots(figsize=(6, 4))
    ax2.plot(ks, [d["mean_total_cost"] for d in sens], "o-", color="#484E78", lw=2)
    ax2.set_xlabel("预测误差放大系数 k")
    ax2.set_ylabel("平均总成本")
    ax2.set_title("Fig5  新能源预测误差敏感性")
    ax2.grid(True, alpha=0.3)
    fig2.tight_layout()
    for ext in ("png", "pdf", "svg"):
        fig2.savefig(FIGURES_DIR / f"Fig5_forecast_error_sensitivity.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig2)

    ex = rep["example_window"]
    h = np.arange(len(ex["load_mw"]))
    fig3, ax = plt.subplots(figsize=(10, 4))
    ax.plot(h, ex["load_mw"], "k-", label="负荷", lw=2)
    ax.plot(h, ex["renewable_actual_mw"], color="#E8A838", label="新能源实际")
    ax.plot(h, ex["renewable_forecast_mw"], "--", color="#E8A838", label="新能源预测")
    ax.plot(h, ex["hydro_plan_S2_mw"], color="#484E78", label="水电计划(S2)")
    ax.plot(h, ex["hydro_actual_mw"], ":", color="#6B8E7A", label="水电实际")
    ax.set_xlabel("提前步长 (h)")
    ax.set_ylabel("MW")
    ax.set_title(f"示例窗 {ex['timestamp_start'][:16]}")
    ax.legend(fontsize=8, ncol=2)
    fig3.tight_layout()
    for ext in ("png", "pdf", "svg"):
        fig3.savefig(FIGURES_DIR / f"Fig6_example_day_balance.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig3)

    print("图已保存至 figures/Fig4–Fig6")


if __name__ == "__main__":
    main()
