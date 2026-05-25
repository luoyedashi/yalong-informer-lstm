# -*- coding: utf-8 -*-
"""
重做版评估：统计基线 + 可选 DL（读取已有 metrics 或重新训练）。
多随机种子；输出 results/benchmark.json。
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from baselines import collect_true, persistence_last, ridge_ar, seasonal_week
from config import RESULTS_DIR, SEED
from dataset import build_loaders, load_merged_dataframe, prepare_arrays, split_indices
from train_compare import inverse_target, metrics_mw, set_seed

SEEDS = [42, 43, 44]


def eval_baselines_mw(data, train_idx, test_idx, n_target_idx, scaler) -> dict:
    preds = {
        "persistence_last": persistence_last(data, test_idx, n_target_idx),
        "seasonal_week": seasonal_week(data, test_idx, n_target_idx),
        "ridge_ar": ridge_ar(data, train_idx, test_idx, n_target_idx),
    }
    true_s = collect_true(data, test_idx, n_target_idx)
    true_mw = inverse_target(scaler, true_s, n_target_idx)
    out = {}
    for name, pred_s in preds.items():
        pred_mw = inverse_target(scaler, pred_s, n_target_idx)
        out[name] = metrics_mw(pred_mw, true_mw)
    return out


def load_dl_metrics() -> dict | None:
    p = RESULTS_DIR / "metrics.json"
    if not p.exists():
        return None
    with open(p, encoding="utf-8") as f:
        raw = json.load(f)
    return {
        "LSTM": raw["models"]["LSTM"],
        "Informer": raw["models"]["Informer"],
        "_note": "单次训练 metrics.json（seed=42），非本脚本重训",
    }


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    df = load_merged_dataframe()
    data, train_size, val_size, n, scaler, n_feat = prepare_arrays(df)
    train_idx, val_idx, test_idx = split_indices(train_size, val_size, n)
    n_target_idx = n_feat - 1

    report = {
        "data_dir": str(df.attrs.get("data_dir", "")),
        "n_hours": int(n),
        "test_windows": int(len(test_idx)),
        "seeds_planned": SEEDS,
        "baselines": eval_baselines_mw(data, train_idx, test_idx, n_target_idx, scaler),
        "deep_learning": load_dl_metrics(),
        "warnings": [
            "合成数据；装机 3000 MW 与合成出力峰值 ~884 MW 不一致",
            "测试窗高度重叠，指标非独立样本",
            "DL 与基线应用相同 scaler；基线未使用气象变量",
        ],
    }

    # 多 seed：仅重算基线（确定性，结果相同）；DL 需 train_compare 扩展 seed 循环
    report["baselines_multiseed"] = {}
    for seed in SEEDS:
        set_seed(seed)
        report["baselines_multiseed"][str(seed)] = eval_baselines_mw(
            data, train_idx, test_idx, n_target_idx, scaler
        )

    out_path = RESULTS_DIR / "benchmark.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(json.dumps(report["baselines"], indent=2, ensure_ascii=False))
    print("已写入", out_path)


if __name__ == "__main__":
    main()
