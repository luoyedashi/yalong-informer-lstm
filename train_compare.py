# -*- coding: utf-8 -*-
"""训练 LSTM 基线与 Informer，保存对比指标与预测结果。"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim

from config import (
    BATCH_SIZE,
    D_FF,
    D_LAYERS,
    D_MODEL,
    DROPOUT,
    E_LAYERS,
    EPOCHS,
    FACTOR,
    LABEL_LEN,
    LSTM_HIDDEN,
    LSTM_LAYERS,
    LR,
    N_HEADS,
    PRED_LEN,
    RESULTS_DIR,
    SEED,
    SEQ_LEN,
)
from dataset import build_loaders
from models import InformerForecaster, LSTMForecaster


def set_seed(seed: int) -> None:
    torch.manual_seed(seed)
    np.random.seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def inverse_target(scaler, arr: np.ndarray, idx: int) -> np.ndarray:
    flat = np.zeros((arr.size, scaler.n_features_in_))
    flat[:, idx] = arr.reshape(-1)
    inv = scaler.inverse_transform(flat)[:, idx]
    return inv.reshape(arr.shape)


def metrics_mw(pred: np.ndarray, true: np.ndarray) -> dict:
    mae = float(np.mean(np.abs(pred - true)))
    rmse = float(np.sqrt(np.mean((pred - true) ** 2)))
    denom = np.maximum(np.abs(true), 1e-3)
    mape = float(np.mean(np.abs(pred - true) / denom) * 100)
    return {"MAE_MW": mae, "RMSE_MW": rmse, "MAPE_pct": mape}


def train_lstm(model, loaders, device, epochs, lr):
    opt = optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-5)
    sched = optim.lr_scheduler.ReduceLROnPlateau(opt, mode="min", factor=0.5, patience=3)
    crit = nn.MSELoss()
    tr_hist, va_hist = [], []
    best_val = float("inf")
    best_state = None

    for ep in range(epochs):
        model.train()
        tr = 0.0
        for xb, yb in loaders["train"]:
            xb, yb = xb.to(device), yb.to(device)
            opt.zero_grad(set_to_none=True)
            loss = crit(model(xb), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            tr += loss.item()
        tr /= max(len(loaders["train"]), 1)

        model.eval()
        va = 0.0
        with torch.no_grad():
            for xb, yb in loaders["val"]:
                xb, yb = xb.to(device), yb.to(device)
                va += crit(model(xb), yb).item()
        va /= max(len(loaders["val"]), 1)
        sched.step(va)
        tr_hist.append(tr)
        va_hist.append(va)
        if va < best_val:
            best_val = va
            best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}
        print(f"  [LSTM] Epoch {ep+1}/{epochs} train={tr:.5f} val={va:.5f}")

    model.load_state_dict(best_state)
    return tr_hist, va_hist


def train_informer(model, loaders, device, epochs, lr):
    opt = optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-5)
    sched = optim.lr_scheduler.ReduceLROnPlateau(opt, mode="min", factor=0.5, patience=3)
    crit = nn.MSELoss()
    tr_hist, va_hist = [], []
    best_val = float("inf")
    best_state = None

    for ep in range(epochs):
        model.train()
        tr = 0.0
        for xb, xd, yb in loaders["train"]:
            xb, xd, yb = xb.to(device), xd.to(device), yb.to(device)
            opt.zero_grad(set_to_none=True)
            loss = crit(model(xb, xd), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            tr += loss.item()
        tr /= max(len(loaders["train"]), 1)

        model.eval()
        va = 0.0
        with torch.no_grad():
            for xb, xd, yb in loaders["val"]:
                xb, xd, yb = xb.to(device), xd.to(device), yb.to(device)
                va += crit(model(xb, xd), yb).item()
        va /= max(len(loaders["val"]), 1)
        sched.step(va)
        tr_hist.append(tr)
        va_hist.append(va)
        if va < best_val:
            best_val = va
            best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}
        print(f"  [Informer] Epoch {ep+1}/{epochs} train={tr:.5f} val={va:.5f}")

    model.load_state_dict(best_state)
    return tr_hist, va_hist


@torch.no_grad()
def predict_lstm(model, loader, device, scaler, idx):
    model.eval()
    preds, targs = [], []
    for xb, yb in loader:
        xb = xb.to(device)
        pt = model(xb).cpu().numpy()
        preds.append(pt)
        targs.append(yb.numpy())
    pred = np.concatenate(preds, axis=0)
    true = np.concatenate(targs, axis=0)
    return inverse_target(scaler, pred, idx), inverse_target(scaler, true, idx)


@torch.no_grad()
def predict_informer(model, loader, device, scaler, idx):
    model.eval()
    preds, targs = [], []
    for xb, xd, yb in loader:
        xb, xd = xb.to(device), xd.to(device)
        pt = model(xb, xd).cpu().numpy()
        preds.append(pt)
        targs.append(yb.numpy())
    pred = np.concatenate(preds, axis=0)
    true = np.concatenate(targs, axis=0)
    return inverse_target(scaler, pred, idx), inverse_target(scaler, true, idx)


def main():
    set_seed(SEED)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("设备:", device)

    loaders, meta = build_loaders(BATCH_SIZE)
    n_feat = meta["n_feat"]
    idx = meta["n_target_idx"]
    print(f"样本 train/val/test = {meta['train_size']}/{meta['val_size']}/{meta['test_size']}")

    report = {"device": str(device), "station": "lianghekou", "models": {}}

    # ----- LSTM -----
    print("\n=== 训练 LSTM 基线 ===")
    lstm = LSTMForecaster(n_feat, PRED_LEN, LSTM_HIDDEN, LSTM_LAYERS, DROPOUT).to(device)
    n_lstm = sum(p.numel() for p in lstm.parameters())
    t0 = time.time()
    lstm_tr, lstm_va = train_lstm(lstm, loaders["lstm"], device, EPOCHS, LR)
    lstm_time = time.time() - t0
    pred_l, true_l = predict_lstm(lstm, loaders["lstm"]["test"], device, meta["scaler"], idx)
    m_lstm = metrics_mw(pred_l, true_l)
    torch.save(lstm.state_dict(), RESULTS_DIR / "lstm_best.pth")
    np.savez(
        RESULTS_DIR / "lstm_predictions.npz",
        predictions=pred_l,
        targets=true_l,
        train_loss=np.array(lstm_tr),
        val_loss=np.array(lstm_va),
    )
    report["models"]["LSTM"] = {**m_lstm, "params": n_lstm, "train_seconds": round(lstm_time, 1)}
    print(f"LSTM 测试: MAE={m_lstm['MAE_MW']:.3f} MW  RMSE={m_lstm['RMSE_MW']:.3f} MW")

    # ----- Informer -----
    print("\n=== 训练 Informer ===")
    informer = InformerForecaster(
        enc_in=n_feat,
        dec_in=n_feat,
        c_out=1,
        seq_len=SEQ_LEN,
        label_len=LABEL_LEN,
        out_len=PRED_LEN,
        factor=FACTOR,
        d_model=D_MODEL,
        n_heads=N_HEADS,
        e_layers=E_LAYERS,
        d_layers=D_LAYERS,
        d_ff=D_FF,
        dropout=DROPOUT,
    ).to(device)
    n_inf = sum(p.numel() for p in informer.parameters())
    t0 = time.time()
    inf_tr, inf_va = train_informer(informer, loaders["informer"], device, EPOCHS, LR)
    inf_time = time.time() - t0
    pred_i, true_i = predict_informer(informer, loaders["informer"]["test"], device, meta["scaler"], idx)
    m_inf = metrics_mw(pred_i, true_i)
    torch.save(informer.state_dict(), RESULTS_DIR / "informer_best.pth")
    np.savez(
        RESULTS_DIR / "informer_predictions.npz",
        predictions=pred_i,
        targets=true_i,
        train_loss=np.array(inf_tr),
        val_loss=np.array(inf_va),
    )
    report["models"]["Informer"] = {**m_inf, "params": n_inf, "train_seconds": round(inf_time, 1)}
    print(f"Informer 测试: MAE={m_inf['MAE_MW']:.3f} MW  RMSE={m_inf['RMSE_MW']:.3f} MW")

    report["config"] = {
        "seq_len": SEQ_LEN,
        "label_len": LABEL_LEN,
        "pred_len": PRED_LEN,
        "epochs": EPOCHS,
        "batch_size": BATCH_SIZE,
    }
    with open(RESULTS_DIR / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print("\n已保存 results/metrics.json 及预测 npz")


if __name__ == "__main__":
    main()
