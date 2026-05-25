# -*- coding: utf-8 -*-
"""实验配置：数据路径指向既有雅砻江拟真数据集。"""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
_LOCAL_DATA = PROJECT_ROOT / "data" / "raw"
_FALLBACK_DATA = PROJECT_ROOT.parent / "yalong_basin_preplay"
DATA_DIR = _LOCAL_DATA if (_LOCAL_DATA / "yalong_weather.csv").exists() else _FALLBACK_DATA
RESULTS_DIR = PROJECT_ROOT / "results"
FIGURES_DIR = PROJECT_ROOT / "figures"
MANUSCRIPT_DIR = PROJECT_ROOT / "manuscript"

STATION = "lianghekou"
FEATURE_COLS = [
    "solar_irradiance",
    "wind_speed",
    "temperature",
    "precipitation",
    "humidity",
]
TARGET_COL = "power_output"

SEQ_LEN = 168
LABEL_LEN = 48
PRED_LEN = 24

TRAIN_RATIO = 0.70
VAL_RATIO = 0.15

BATCH_SIZE = 128
EPOCHS = 20
LR = 1e-4
SEED = 42

# Informer
D_MODEL = 64
N_HEADS = 4
E_LAYERS = 2
D_LAYERS = 1
D_FF = 256
DROPOUT = 0.1
FACTOR = 5

# LSTM
LSTM_HIDDEN = 128
LSTM_LAYERS = 2
