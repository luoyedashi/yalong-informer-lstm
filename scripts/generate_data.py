# -*- coding: utf-8 -*-
"""生成或同步合成数据到 data/raw/。"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw"
PREPLAY_DIR = ROOT.parent / "yalong_basin_preplay"
GEN_SCRIPT = PREPLAY_DIR / "data_generation.py"

FILES = (
    "yalong_weather.csv",
    "yalong_hydropower.csv",
    "yalong_load.csv",
    "yalong_pv.csv",
    "yalong_wind.csv",
    "yalong_metadata.json",
)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if not GEN_SCRIPT.exists():
        raise FileNotFoundError(GEN_SCRIPT)
    subprocess.run([sys.executable, str(GEN_SCRIPT)], cwd=str(PREPLAY_DIR), check=True)
    for name in FILES:
        src = PREPLAY_DIR / name
        if not src.exists():
            raise FileNotFoundError(src)
        shutil.copy2(src, OUT / name)
    print("data/raw 已就绪:", OUT)


if __name__ == "__main__":
    main()
