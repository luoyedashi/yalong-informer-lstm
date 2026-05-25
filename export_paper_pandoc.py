# -*- coding: utf-8 -*-
"""Pandoc + XeLaTeX 导出 PDF（避免 PowerShell 中文路径编码问题）。"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANUSCRIPT = ROOT / "manuscript"
SRC = MANUSCRIPT / "论文_雅砻江水电短期出力Informer与LSTM对比.md"
META = MANUSCRIPT / "pandoc-metadata.yaml"
FIG_MD = MANUSCRIPT / "pandoc-figures.md"
OUT = MANUSCRIPT / "论文_雅砻江水电短期出力Informer与LSTM对比.pdf"

PANDOC = Path(r"d:\agent\tools\pandoc-3.9.0.2\pandoc.exe")
MIKTEX_BIN = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64"


def ensure_tools():
    if not PANDOC.exists():
        raise FileNotFoundError("Pandoc missing. Run: scripts/install_pandoc_miktex.ps1")
    xelatex = MIKTEX_BIN / "xelatex.exe"
    if not xelatex.exists():
        raise FileNotFoundError("xelatex missing. Run: scripts/install_pandoc_miktex.ps1")
    os.environ["PATH"] = f"{PANDOC.parent};{MIKTEX_BIN};" + os.environ.get("PATH", "")


def write_figures_md():
    FIG_MD.write_text(
        """## 图件

![图1 LSTM 与 Informer 对比总览](../figures/Fig1_LSTM_Informer_comparison.png){ width=100% }

![图2 预测误差分布](../figures/Fig2_error_distribution.png){ width=90% }

![图3 分提前步长 MAE](../figures/Fig3_horizon_MAE.png){ width=90% }
""",
        encoding="utf-8",
    )


def main():
    ensure_tools()
    if not SRC.exists():
        raise FileNotFoundError(SRC)

    write_figures_md()
    # 工作目录设为 manuscript，用相对路径调用 pandoc
    cmd = [
        str(PANDOC),
        SRC.name,
        FIG_MD.name,
        "--metadata-file",
        META.name,
        "--from",
        "markdown",
        "--to",
        "pdf",
        "--pdf-engine=xelatex",
        "--pdf-engine-opt=-interaction=nonstopmode",
        "--resource-path=.:..;../figures",
        "--output",
        OUT.name,
        "--verbose",
    ]
    print("Running:", " ".join(cmd))
    proc = subprocess.run(cmd, cwd=str(MANUSCRIPT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.stdout:
        print(proc.stdout[-8000:] if len(proc.stdout) > 8000 else proc.stdout)
    if proc.returncode != 0:
        print(proc.stderr[-12000:] if proc.stderr else "")
        sys.exit(proc.returncode)
    if not OUT.exists():
        print(proc.stderr)
        sys.exit("PDF not created")
    print("OK:", OUT, f"({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
