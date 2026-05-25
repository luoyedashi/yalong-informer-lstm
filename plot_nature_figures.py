# -*- coding: utf-8 -*-
"""
Nature 风格多面板图：LSTM vs Informer 对比（Python / matplotlib）。
Figure contract: 证明 Informer 在相同数据划分下相对 LSTM 的预测精度与训练收敛差异。
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

from config import FIGURES_DIR, PRED_LEN, RESULTS_DIR

PALETTE = {
    "baseline_dark": "#484878",
    "baseline_mid": "#7884B4",
    "ours_base": "#E4CCD8",
    "ours_large": "#F0C0CC",
    "neutral_dark": "#606060",
    "delta_up": "#2E9E44",
    "delta_down": "#E53935",
}


def setup_rc():
    mpl.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans", "sans-serif"],
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
            "font.size": 7,
            "axes.labelsize": 7,
            "axes.titlesize": 8,
            "xtick.labelsize": 6,
            "ytick.labelsize": 6,
            "legend.fontsize": 6,
            "axes.spines.right": False,
            "axes.spines.top": False,
            "axes.linewidth": 0.8,
            "legend.frameon": False,
        }
    )
    for font in ("SimHei", "Microsoft YaHei", "Arial Unicode MS"):
        try:
            mpl.rcParams["font.sans-serif"] = [font] + mpl.rcParams["font.sans-serif"]
            mpl.rcParams["axes.unicode_minus"] = False
            break
        except Exception:
            pass


def save_pub(fig, stem: Path):
    fig.savefig(stem.with_suffix(".svg"), bbox_inches="tight")
    fig.savefig(stem.with_suffix(".pdf"), bbox_inches="tight")
    fig.savefig(stem.with_suffix(".png"), dpi=600, bbox_inches="tight")
    plt.close(fig)


def load_results():
    with open(RESULTS_DIR / "metrics.json", encoding="utf-8") as f:
        metrics = json.load(f)
    lstm = np.load(RESULTS_DIR / "lstm_predictions.npz")
    inf = np.load(RESULTS_DIR / "informer_predictions.npz")
    return metrics, lstm, inf


def fig_main_comparison(metrics, lstm, inf):
    """Fig1: 四宫格 — 指标柱状、训练曲线、预测片段、散点。"""
    fig = plt.figure(figsize=(7.2, 5.4))
    gs = fig.add_gridspec(2, 2, hspace=0.38, wspace=0.32)

    m_l = metrics["models"]["LSTM"]
    m_i = metrics["models"]["Informer"]
    names = ["MAE", "RMSE", "MAPE"]
    vals_l = [m_l["MAE_MW"], m_l["RMSE_MW"], m_l["MAPE_pct"]]
    vals_i = [m_i["MAE_MW"], m_i["RMSE_MW"], m_i["MAPE_pct"]]

    ax0 = fig.add_subplot(gs[0, 0])
    x = np.arange(len(names))
    w = 0.35
    ax0.bar(x - w / 2, vals_l, w, color=PALETTE["baseline_mid"], label="LSTM")
    ax0.bar(x + w / 2, vals_i, w, color=PALETTE["ours_large"], label="Informer")
    ax0.set_xticks(x)
    ax0.set_xticklabels(names)
    ax0.set_ylabel("数值（MAE/RMSE: MW）")
    ax0.set_title("a  测试集误差对比", loc="left", fontweight="bold")
    ax0.legend(loc="upper right")

    ax1 = fig.add_subplot(gs[0, 1])
    ep = np.arange(1, len(lstm["train_loss"]) + 1)
    ax1.plot(ep, lstm["train_loss"], color=PALETTE["baseline_dark"], lw=1.2, label="LSTM train")
    ax1.plot(ep, lstm["val_loss"], color=PALETTE["baseline_mid"], lw=1.2, ls="--", label="LSTM val")
    ax1.plot(ep, inf["train_loss"], color="#9A4D8E", lw=1.2, label="Inf. train")
    ax1.plot(ep, inf["val_loss"], color=PALETTE["ours_large"], lw=1.2, ls="--", label="Inf. val")
    ax1.set_xlabel("Epoch")
    ax1.set_ylabel("MSE (scaled)")
    ax1.set_title("b  训练/验证损失", loc="left", fontweight="bold")
    ax1.legend(ncol=2, loc="upper right", fontsize=5)

    ax2 = fig.add_subplot(gs[1, 0])
    idx = min(40, lstm["predictions"].shape[0] - 1)
    h = np.arange(PRED_LEN)
    ax2.plot(h, lstm["targets"][idx], "k-", lw=1.8, label="实测")
    ax2.plot(h, lstm["predictions"][idx], color=PALETTE["baseline_mid"], ls="--", lw=1.5, label="LSTM")
    ax2.plot(h, inf["predictions"][idx], color=PALETTE["ours_large"], ls="-.", lw=1.5, label="Informer")
    ax2.set_xlabel("提前小时")
    ax2.set_ylabel("出力 (MW)")
    ax2.set_title(f"c  24h 预测片段 (样本 #{idx})", loc="left", fontweight="bold")
    ax2.legend(loc="best", fontsize=5)

    ax3 = fig.add_subplot(gs[1, 1])
    t_flat = inf["targets"].flatten()
    p_l = lstm["predictions"].flatten()
    p_i = inf["predictions"].flatten()
    ax3.scatter(t_flat, p_l, s=4, alpha=0.15, c=PALETTE["baseline_mid"], edgecolors="none", label="LSTM")
    ax3.scatter(t_flat, p_i, s=4, alpha=0.15, c=PALETTE["ours_large"], edgecolors="none", label="Informer")
    lo, hi = float(t_flat.min()), float(t_flat.max())
    ax3.plot([lo, hi], [lo, hi], "k--", lw=0.8)
    ax3.set_xlabel("实测 (MW)")
    ax3.set_ylabel("预测 (MW)")
    ax3.set_title("d  测试集散点", loc="left", fontweight="bold")
    ax3.set_aspect("equal", adjustable="box")
    ax3.legend(loc="upper left", fontsize=5, markerscale=2)

    fig.suptitle(
        "雅砻江两河口站短期水电出力：Informer 与 LSTM 对比（合成数据预演）",
        fontsize=9,
        fontweight="bold",
        y=1.02,
    )
    return fig


def fig_error_distribution(lstm, inf):
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8))
    err_l = (lstm["predictions"] - lstm["targets"]).flatten()
    err_i = (inf["predictions"] - inf["targets"]).flatten()
    axes[0].hist(err_l, bins=50, color=PALETTE["baseline_mid"], alpha=0.85, edgecolor="white", linewidth=0.3)
    axes[0].axvline(0, color="k", lw=0.6)
    axes[0].set_xlabel("误差 (MW)")
    axes[0].set_ylabel("频数")
    axes[0].set_title("a  LSTM 误差分布", loc="left", fontweight="bold")
    axes[1].hist(err_i, bins=50, color=PALETTE["ours_large"], alpha=0.85, edgecolor="white", linewidth=0.3)
    axes[1].axvline(0, color="k", lw=0.6)
    axes[1].set_xlabel("误差 (MW)")
    axes[1].set_title("b  Informer 误差分布", loc="left", fontweight="bold")
    fig.tight_layout()
    return fig


def fig_horizon_mae(lstm, inf):
    """各提前步长上的平均绝对误差。"""
    fig, ax = plt.subplots(figsize=(4.5, 2.8))
    steps = np.arange(1, PRED_LEN + 1)
    mae_l = np.mean(np.abs(lstm["predictions"] - lstm["targets"]), axis=0)
    mae_i = np.mean(np.abs(inf["predictions"] - inf["targets"]), axis=0)
    ax.plot(steps, mae_l, "o-", color=PALETTE["baseline_mid"], ms=3, lw=1.2, label="LSTM")
    ax.plot(steps, mae_i, "s-", color=PALETTE["ours_large"], ms=3, lw=1.2, label="Informer")
    ax.set_xlabel("预测提前步长 (h)")
    ax.set_ylabel("平均绝对误差 (MW)")
    ax.set_title("分步长 MAE 对比", loc="left", fontweight="bold")
    ax.legend()
    fig.tight_layout()
    return fig


def main():
    setup_rc()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    metrics, lstm, inf = load_results()
    save_pub(fig_main_comparison(metrics, lstm, inf), FIGURES_DIR / "Fig1_LSTM_Informer_comparison")
    save_pub(fig_error_distribution(lstm, inf), FIGURES_DIR / "Fig2_error_distribution")
    save_pub(fig_horizon_mae(lstm, inf), FIGURES_DIR / "Fig3_horizon_MAE")
    print("已导出 figures/Fig1–Fig3 (.svg / .pdf / .png)")


if __name__ == "__main__":
    main()
