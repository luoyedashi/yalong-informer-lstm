# -*- coding: utf-8 -*-
"""Pandoc 导出调度方向论文 PDF。"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANUSCRIPT = ROOT / "manuscript"
SRC = MANUSCRIPT / "论文_水风光预测与简化调度研究.md"
FIG_MD = MANUSCRIPT / "pandoc-dispatch-figures.md"
META = MANUSCRIPT / "pandoc-metadata.yaml"
OUT = MANUSCRIPT / "论文_水风光预测与简化调度研究.pdf"
PANDOC = Path(r"d:\agent\tools\pandoc-3.9.0.2\pandoc.exe")
MIKTEX = Path(__file__).resolve().parents[0]  # placeholder


def main():
    import os

    miktex = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64"
    os.environ["PATH"] = f"{PANDOC.parent};{miktex};" + os.environ.get("PATH", "")
    if not PANDOC.exists():
        print("Pandoc 未安装，跳过 PDF；请运行 scripts/install_pandoc_miktex.ps1")
        sys.exit(0)

    FIG_MD.write_text(
        """
## 图件

![Fig4](../figures/Fig4_dispatch_scenarios.png){ width=100% }

![Fig5](../figures/Fig5_forecast_error_sensitivity.png){ width=85% }

![Fig6](../figures/Fig6_example_day_balance.png){ width=100% }
""",
        encoding="utf-8",
    )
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
    ]
    proc = subprocess.run(cmd, cwd=str(MANUSCRIPT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        print(proc.stderr[-8000:] if proc.stderr else proc.stdout)
        sys.exit(proc.returncode)
    print("OK:", OUT)


if __name__ == "__main__":
    main()
