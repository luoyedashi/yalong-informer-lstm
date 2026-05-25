# -*- coding: utf-8 -*-
"""将 manuscript 下 Markdown 论文导出为 PDF（需 Windows 中文字体）。"""
from __future__ import annotations

import re
from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parent
MD_PATH = ROOT / "manuscript" / "论文_雅砻江水电短期出力Informer与LSTM对比.md"
OUT_PDF = ROOT / "manuscript" / "论文_雅砻江水电短期出力Informer与LSTM对比.pdf"
FONT_PATH = Path(r"C:\Windows\Fonts\simhei.ttf")
FIG_DIR = ROOT / "figures"


class ChinesePDF(FPDF):
    def footer(self):
        self.set_y(-12)
        self.set_font("hei", size=9)
        self.set_text_color(100, 100, 100)
        self.cell(0, 8, f"第 {self.page_no()} 页", align="C")


def strip_md_line(line: str) -> str:
    line = line.strip()
    if not line:
        return ""
    if line.startswith("```"):
        return ""
    line = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
    line = re.sub(r"\$(.+?)\$", r"\1", line)
    line = re.sub(r"`(.+?)`", r"\1", line)
    if line.startswith("#"):
        line = re.sub(r"^#+\s*", "", line)
    if line.startswith("|") and "---" in line:
        return ""
    return line


def write_block(pdf: ChinesePDF, text: str, size: int = 11, bold: bool = False):
    pdf.set_font("hei", size=size)
    pdf.set_text_color(0, 0, 0)
    pdf.multi_cell(0, 7, text)
    pdf.ln(2)


def main():
    if not FONT_PATH.exists():
        raise FileNotFoundError(f"未找到字体: {FONT_PATH}")
    if not MD_PATH.exists():
        raise FileNotFoundError(MD_PATH)

    text = MD_PATH.read_text(encoding="utf-8")
    lines = text.splitlines()

    pdf = ChinesePDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_font("hei", "", str(FONT_PATH))
    pdf.add_page()

    in_table = False
    table_rows: list[list[str]] = []

    for raw in lines:
        line = raw.rstrip()
        if line.startswith("## 附录") or line.startswith("## 参考文献"):
            # 参考文献单独一页起
            if in_table and table_rows:
                _flush_table(pdf, table_rows)
                table_rows, in_table = [], False
            pdf.add_page()
            write_block(pdf, strip_md_line(line), size=14, bold=True)
            continue
        if line.startswith("```"):
            continue
        if "|" in line and line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue
            in_table = True
            table_rows.append(cells)
            continue
        if in_table and table_rows:
            _flush_table(pdf, table_rows)
            table_rows, in_table = [], False

        s = strip_md_line(line)
        if not s:
            pdf.ln(2)
            continue
        if line.startswith("# "):
            pdf.ln(4)
            write_block(pdf, s, size=18, bold=True)
        elif line.startswith("## "):
            pdf.ln(3)
            write_block(pdf, s, size=14, bold=True)
        elif line.startswith("### "):
            pdf.ln(2)
            write_block(pdf, s, size=12, bold=True)
        else:
            write_block(pdf, s, size=11)

    if in_table and table_rows:
        _flush_table(pdf, table_rows)

    # 附图页
    for fig_name, caption in [
        ("Fig1_LSTM_Informer_comparison.png", "图1  LSTM 与 Informer 对比总览"),
        ("Fig2_error_distribution.png", "图2  预测误差分布"),
        ("Fig3_horizon_MAE.png", "图3  分提前步长 MAE"),
    ]:
        fig_path = FIG_DIR / fig_name
        if fig_path.exists():
            pdf.add_page()
            write_block(pdf, caption, size=12, bold=True)
            pdf.ln(2)
            w = pdf.w - 2 * pdf.l_margin
            pdf.image(str(fig_path), x=pdf.l_margin, w=w)

    pdf.output(str(OUT_PDF))
    print("已生成:", OUT_PDF)


def _flush_table(pdf: ChinesePDF, rows: list[list[str]]):
    if not rows:
        return
    col_n = len(rows[0])
    w = (pdf.w - 2 * pdf.l_margin) / col_n
    pdf.set_font("hei", size=9)
    for row in rows:
        for cell in row:
            pdf.cell(w, 7, cell[:40], border=1)
        pdf.ln()
    pdf.ln(3)


if __name__ == "__main__":
    main()
