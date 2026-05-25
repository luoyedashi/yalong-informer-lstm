# -*- coding: utf-8 -*-
"""大创/答辩 PPT：预测 → 简化调度（主）+ 点预测附录（次）。"""
from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent
FIG = ROOT / "figures"
RES = ROOT / "results"
OUT = ROOT / "presentation" / "水风光预测与简化调度_大创汇报.pptx"

C_TITLE = RGBColor(0x2C, 0x3E, 0x50)
C_ACCENT = RGBColor(0x48, 0x4E, 0x78)
C_LIGHT = RGBColor(0xF4, 0xF6, 0xF8)
C_TEXT = RGBColor(0x33, 0x33, 0x33)


def bg(slide, rgb: RGBColor):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb


def header(slide, title: str):
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.33), Inches(0.55))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_ACCENT
    bar.line.fill.background()
    tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.08), Inches(12), Inches(0.45))
    tb.text_frame.text = title
    p = tb.text_frame.paragraphs[0]
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = RGBColor(255, 255, 255)


def bullets(slide, items: list[str], notes: str, top=0.85):
    body = slide.shapes.add_textbox(Inches(0.7), Inches(top), Inches(12), Inches(5.8))
    tf = body.text_frame
    tf.word_wrap = True
    for i, b in enumerate(items):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.text = "• " + b
        para.font.size = Pt(18)
        para.font.color.rgb = C_TEXT
        para.space_after = Pt(10)
    slide.notes_slide.notes_text_frame.text = notes


def fig_slide(title: str, fname: str, cap: str, notes: str):
    prs = main._prs  # type: ignore
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg(slide, RGBColor(255, 255, 255))
    header(slide, title)
    p = FIG / fname
    if p.exists():
        slide.shapes.add_picture(str(p), Inches(0.35), Inches(0.7), width=Inches(12.6))
    c = slide.shapes.add_textbox(Inches(0.5), Inches(6.5), Inches(12), Inches(0.45))
    c.text_frame.text = cap
    c.text_frame.paragraphs[0].font.size = Pt(11)
    slide.notes_slide.notes_text_frame.text = notes


def table_slide(title: str, rows: list[list[str]], notes: str):
    prs = main._prs  # type: ignore
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg(slide, RGBColor(255, 255, 255))
    header(slide, title)
    nr, nc = len(rows), len(rows[0])
    tbl = slide.shapes.add_table(nr, nc, Inches(0.4), Inches(0.9), Inches(12.4), Inches(2.8)).table
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.text = val
            for p in cell.text_frame.paragraphs:
                p.font.size = Pt(11 if i else 12)
                if i == 0:
                    p.font.bold = True
    slide.notes_slide.notes_text_frame.text = notes


def main():
    dispatch = {}
    p = RES / "dispatch_study.json"
    if p.exists():
        with open(p, encoding="utf-8") as f:
            dispatch = json.load(f)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    main._prs = prs  # type: ignore

    # 1 标题
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, C_LIGHT)
    box = s.shapes.add_textbox(Inches(0.8), Inches(1.6), Inches(11.5), Inches(2.5))
    tf = box.text_frame
    tf.paragraphs[0].text = "水风光互补短期预测与简化调度接口"
    tf.paragraphs[0].font.size = Pt(30)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = C_TITLE
    for t in ["预测误差 → 弃电 / 缺供 / 备用", "王钰贤 · 四川大学水利水电学院 · 2025级", "合成数据预演 · 大创/组会"]:
        p = tf.add_paragraph()
        p.text = t
        p.font.size = Pt(16)
        p.font.color.rgb = C_ACCENT if "预测" in t else C_TEXT
    s.notes_slide.notes_text_frame.text = "主轴是调度接口，不是 Informer 打 LSTM。"

    # 2 问题
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, RGBColor(255, 255, 255))
    header(s, "为什么换方向？")
    bullets(
        s,
        [
            "调度员要的是：多弃多少电？会不会缺供？要多留多少备用？",
            "MAE 差 0.4% 可能改变不了任何运行决策",
            "Informer vs LSTM 在合成数据上 ≈ 岭回归，信息量不足",
            "本课题：把预测接进简化日前计划，用成本量化情景",
        ],
        "直接承认旧方向局限，评委反而加分。",
    )

    # 3 模型
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, RGBColor(255, 255, 255))
    header(s, "简化调度模型（单节点）")
    bullets(
        s,
        [
            "聚合：负荷 L | 水电 H（三站可调）| 新能源 R（风+光）",
            "日前：Ĥ ≈ clip(L − R̂ + 备用裕度, 0, 装机)",
            "执行：用实际 R 结算 spill（溢出）与 deficit（缺供）",
            "成本 = 1×弃电 + 15×缺供 + 8×备用（相对权重，非真实电价）",
            "不含：潮流、机组组合、库容（预演边界）",
        ],
        "强调不是全流域优化，是接口预演。",
    )

    # 4 情景表
    rows = [["情景", "含义", "平均总成本", "平均缺供 MWh"]]
    for sc in dispatch.get("scenarios", []):
        rows.append(
            [
                sc["scenario"].replace("_", " "),
                sc["description"][:22] + "…" if len(sc["description"]) > 22 else sc["description"],
                f"{sc['mean_total_cost']:.0f}",
                f"{sc['mean_deficit_mwh']:.0f}",
            ]
        )
    if len(rows) > 1:
        table_slide(
            "表2  调度情景结果（500 窗 × 24 h）",
            rows,
            "重点 S3 vs S2 备用权衡；S4 说明烂预测计划代价。",
        )

    # 5–7 图
    fig_slide(
        "Fig4  情景成本与弃电/缺供",
        "Fig4_dispatch_scenarios.png",
        "S4 水电 LSTM 计划 >> S2 负荷跟踪",
        "指着 S4 柱讲预测接入决策的风险。",
    )
    fig_slide(
        "Fig5  新能源预测误差敏感性",
        "Fig5_forecast_error_sensitivity.png",
        "k 放大预测误差 → 总成本上升",
        "接真数据后用历史残差替代 k。",
    )
    fig_slide(
        "Fig6  示例日功率平衡",
        "Fig6_example_day_balance.png",
        "负荷、新能源预测/实际、水电计划",
        "峰段偏差对应计划偏离。",
    )

    # 8 发现
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, RGBColor(255, 255, 255))
    header(s, "三条可写进报告的结论")
    bullets(
        s,
        [
            "取消备用（S3）总成本 ↓约 11%，但缺供尾部风险 ↑",
            "LSTM 水电计划接入调度（S4）成本约为 S2 的 4.8 倍",
            "点预测：LSTM/Informer/岭回归 MAE 同量级 → 附录即可",
            "合成数据负荷>本地装机时有大缺供 → 接真数据须说明",
        ],
        "结论诚实，不吹模型。",
    )

    # 9 下一步
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, RGBColor(255, 255, 255))
    header(s, "下一步（大创 / 厂站数据）")
    bullets(
        s,
        [
            "安康/雅砻江脱敏 SCADA 替换合成 CSV",
            "厂站备用考核 → 改成本权重",
            "分位数预测 → 备用 = f(预测区间宽度)",
            "汇报：MAE 降 X MW → 弃电/缺供降 Y MWh",
        ],
        "与导师对齐数据渠道。",
    )

    # 10 Q&A
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, C_LIGHT)
    box = s.shapes.add_textbox(Inches(2), Inches(2.5), Inches(9), Inches(1.5))
    box.text_frame.paragraphs[0].text = "谢谢 · 欢迎批评"
    box.text_frame.paragraphs[0].font.size = Pt(32)
    box.text_frame.paragraphs[0].font.color.rgb = C_TITLE

    prs.save(str(OUT))
    print("已生成:", OUT, "共", len(prs.slides), "页")


if __name__ == "__main__":
    main()
