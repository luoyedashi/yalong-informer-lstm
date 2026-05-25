# -*- coding: utf-8 -*-
"""生成组会/答辩用中文 PPTX（nature-paper2ppt 叙事逻辑）。"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent
FIG = ROOT / "figures"
OUT = ROOT / "presentation" / "雅砻江水电出力预测_Informer与LSTM_汇报.pptx"

# 配色：低饱和、偏学术
C_TITLE = RGBColor(0x2C, 0x3E, 0x50)
C_ACCENT = RGBColor(0x48, 0x4E, 0x78)
C_LIGHT = RGBColor(0xF4, 0xF6, 0xF8)
C_TEXT = RGBColor(0x33, 0x33, 0x33)


def set_slide_bg(slide, rgb: RGBColor):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb


def add_title_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    set_slide_bg(slide, C_LIGHT)
    box = slide.shapes.add_textbox(Inches(0.6), Inches(1.8), Inches(12.0), Inches(2.2))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "雅砻江梯级水电站短期出力预测"
    p.font.size = Pt(32)
    p.font.bold = True
    p.font.color.rgb = C_TITLE
    p.alignment = PP_ALIGN.CENTER

    p2 = tf.add_paragraph()
    p2.text = "Informer 与 LSTM 对比研究（合成数据预演）"
    p2.font.size = Pt(20)
    p2.font.color.rgb = C_ACCENT
    p2.alignment = PP_ALIGN.CENTER

    p3 = tf.add_paragraph()
    p3.text = "王钰贤 · 四川大学水利水电学院 · 水利科学与工程 · 2025级"
    p3.font.size = Pt(14)
    p3.font.color.rgb = C_TEXT
    p3.alignment = PP_ALIGN.CENTER

    notes = slide.notes_slide.notes_text_frame
    notes.text = "开场：说明这是大创/预演项目，数据为合成序列，重点是可复现对照框架。"


def add_bullet_slide(prs, title: str, bullets: list[str], notes: str, sub: str = ""):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, RGBColor(255, 255, 255))
    # 顶栏
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.33), Inches(0.55))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_ACCENT
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.08), Inches(12), Inches(0.45))
    tb.text_frame.text = title
    tb.text_frame.paragraphs[0].font.size = Pt(22)
    tb.text_frame.paragraphs[0].font.bold = True
    tb.text_frame.paragraphs[0].font.color.rgb = RGBColor(255, 255, 255)

    body = slide.shapes.add_textbox(Inches(0.7), Inches(0.85), Inches(12), Inches(5.8))
    tf = body.text_frame
    tf.word_wrap = True
    if sub:
        sp = tf.paragraphs[0]
        sp.text = sub
        sp.font.size = Pt(14)
        sp.font.color.rgb = C_ACCENT
        sp.space_after = Pt(10)
    for i, b in enumerate(bullets):
        para = tf.paragraphs[0] if i == 0 and not sub else tf.add_paragraph()
        if i == 0 and not sub:
            para = tf.paragraphs[0]
        para.text = "• " + b
        para.font.size = Pt(18)
        para.font.color.rgb = C_TEXT
        para.space_after = Pt(8)
        para.level = 0

    slide.notes_slide.notes_text_frame.text = notes


def add_table_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, RGBColor(255, 255, 255))
    slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(12), Inches(0.6)).text_frame.text = "测试集主要结果（两河口站，合成数据）"
    rows, cols = 3, 6
    left, top, width, height = Inches(0.5), Inches(1.0), Inches(12.3), Inches(2.2)
    table = slide.shapes.add_table(rows, cols, left, top, width, height).table
    headers = ["模型", "MAE (MW)", "RMSE (MW)", "MAPE (%)", "参数量", "训练 (s)"]
    data = [
        ["LSTM", "30.36", "39.09", "10.44", "211k", "68"],
        ["Informer", "30.49", "39.15", "10.20", "180k", "138"],
    ]
    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        cell.text = h
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_ACCENT
        for p in cell.text_frame.paragraphs:
            p.font.bold = True
            p.font.size = Pt(12)
            p.font.color.rgb = RGBColor(255, 255, 255)
    for i, row in enumerate(data, 1):
        for j, val in enumerate(row):
            cell = table.cell(i, j)
            cell.text = val
            for p in cell.text_frame.paragraphs:
                p.font.size = Pt(14)
    slide.notes_slide.notes_text_frame.text = (
        "强调：差异小于0.5%，LSTM在MAE/RMSE略优，Informer MAPE略优；不要夸大Transformer优势。"
    )


def add_figure_slide(prs, img_name: str, title: str, caption: str, notes: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, RGBColor(255, 255, 255))
    slide.shapes.add_textbox(Inches(0.5), Inches(0.25), Inches(12), Inches(0.5)).text_frame.text = title
    path = FIG / img_name
    if path.exists():
        slide.shapes.add_picture(str(path), Inches(0.4), Inches(0.75), width=Inches(12.5))
    cap = slide.shapes.add_textbox(Inches(0.5), Inches(6.55), Inches(12), Inches(0.5))
    cap.text_frame.text = caption
    cap.text_frame.paragraphs[0].font.size = Pt(12)
    cap.text_frame.paragraphs[0].font.color.rgb = C_TEXT
    slide.notes_slide.notes_text_frame.text = notes


def add_closing_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_LIGHT)
    box = slide.shapes.add_textbox(Inches(1), Inches(2.2), Inches(11), Inches(2.5))
    tf = box.text_frame
    tf.paragraphs[0].text = "结论与下一步"
    tf.paragraphs[0].font.size = Pt(28)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = C_TITLE
    for t in [
        "可复现对照框架已建立；合成数据上 LSTM 点预测略优",
        "下一步：安康/雅砻江脱敏 SCADA + 超参搜索 + 概率预测",
        "欢迎批评与指导",
    ]:
        p = tf.add_paragraph()
        p.text = t
        p.font.size = Pt(18)
        p.font.color.rgb = C_TEXT
        p.space_before = Pt(12)
    slide.notes_slide.notes_text_frame.text = "收尾：诚实说明局限，提出大创与论文后续计划。"


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    add_title_slide(prs)
    add_bullet_slide(
        prs,
        "为什么做这件事？",
        [
            "水风光互补基地需要小时—日前尺度的可用功率预见",
            "调度：备用、泄放、新能源消纳都依赖短期预测",
            "雅砻江：高海拔、季风水文、梯级电站耦合复杂",
        ],
        "背景：从流域多能协同引出预测是运行接口而非曲线拟合游戏。",
    )
    add_bullet_slide(
        prs,
        "科学问题与空白",
        [
            "任务：168 h 输入 → 24 h 两河口站出力（LSTF 形式）",
            "空白1：缺少同管道下 Informer vs LSTM 并排对照",
            "空白2：复杂模块过多，难分离架构本身贡献",
            "空白3：学生预演缺少可审计的长时序基线",
        ],
        "点出本文是方法—实验层面的对照，不是现场精度承诺。",
    )
    add_bullet_slide(
        prs,
        "数据与实验协议",
        sub="合成拟真数据（2020–2024，1 h）· 非 SCADA",
        bullets=[
            "输入：辐照、风速、气温、降水、湿度 + 历史出力（6 维）",
            "划分：时间顺序 70% / 15% / 15%",
            "指标：MAE、RMSE、MAPE；GPU：RTX 5070 Ti",
        ],
        notes="务必口头强调数据为程序合成，结论仅用于流程验证。",
    )
    add_bullet_slide(
        prs,
        "两种模型",
        [
            "LSTM：双层 LSTM → 末状态 → 直接输出 24 h（≈0.21M 参数）",
            "Informer：编码器—解码器 + 48 h 标签段（≈0.18M 参数）",
            "统一 MSE 损失、AdamW、20 epoch",
        ],
        "方法页保持简洁，避免公式堆砌。",
    )
    add_table_slide(prs)
    add_figure_slide(
        prs,
        "Fig1_LSTM_Informer_comparison.png",
        "主要结果可视化",
        "误差对比 · 训练曲线 · 24 h 片段 · 散点图",
        "用图说明两者都能跟踪日周期，峰值有偏差。",
    )
    add_figure_slide(
        prs,
        "Fig3_horizon_MAE.png",
        "分步长误差",
        "1–24 h 提前步平均绝对误差",
        "远期步长误差上升，符合短期预测规律。",
    )
    add_bullet_slide(
        prs,
        "讨论：负结果也有价值",
        [
            "Informer 未在 MAE/RMSE 上超越 LSTM（差约 0.4%）",
            "平滑合成序列上，LSTM 可能已足够",
            "Informer 训练耗时约为 LSTM 的 2 倍",
            "文献：模型优势依赖输入与超参，非注意力本身 [5,6]",
        ],
        "诚实报告负结果，体现科研规范。",
    )
    add_bullet_slide(
        prs,
        "局限与后续（大创/论文）",
        [
            "局限：合成数据、简化 Informer、单站、无概率区间",
            "后续①：安康/雅砻江脱敏实测数据",
            "后续②：持久性基线 + PatchTST + 分位数预测",
            "后续③：分汛枯、检修期分层评价",
        ],
        "与导师沟通时可对照此页列工作计划。",
    )
    add_closing_slide(prs)

    prs.save(str(OUT))
    print("已生成:", OUT)
    print("幻灯片数:", len(prs.slides))


if __name__ == "__main__":
    main()
