# 雅砻江水电短期出力预测：Informer 与 LSTM 对比研究

## 数据

默认读取 `../yalong_basin_preplay/` 中的拟真 CSV（两河口站 `lianghekou`）。

## 运行

```powershell
cd d:\agent\雅砻江Informer_LSTM对比研究
pip install -r requirements.txt
python train_compare.py
python plot_nature_figures.py
```

## 产出

- `results/metrics.json` — 测试集 MAE/RMSE/MAPE
- `results/*_predictions.npz` — 预测与训练曲线
- `figures/Fig1–Fig3` — Nature 风格图（SVG/PDF/PNG）
- `manuscript/论文_雅砻江水电短期出力Informer与LSTM对比.md` — 完整论文稿
- `manuscript/论文_雅砻江水电短期出力Informer与LSTM对比.pdf` — 可打印/提交的 PDF
- `presentation/雅砻江水电出力预测_Informer与LSTM_汇报.pptx` — 组会汇报幻灯片（11 页）

## 导出 PDF 与 PPT

**推荐（Pandoc + XeLaTeX，公式与版式更好）：**

```powershell
# 首次：安装工具（Pandoc 便携包 + MiKTeX Basic，约 150 MB）
powershell -ExecutionPolicy Bypass -File scripts\install_pandoc_miktex.ps1

# 导出 PDF（需将 MiKTeX/Pandoc 加入 PATH，或新开终端）
python export_paper_pandoc.py
```

**备选（无 LaTeX 时）：**

```powershell
pip install fpdf2 python-pptx
python export_paper_pdf.py
python build_presentation.py
```

## 用 llm + Claude Sonnet（可选）

需 [Anthropic API key](https://console.anthropic.com/settings/keys)：

```powershell
pip install llm llm-anthropic
python -m llm keys set anthropic
```

项目内快捷脚本（输出到 `manuscript/llm_outputs/`）：

```powershell
.\scripts\llm_sonnet.ps1 review       # 中文审稿意见
.\scripts\llm_sonnet.ps1 abstract-en  # 英文摘要草稿
.\scripts\llm_sonnet.ps1 fig 2          # Fig2 图注与追问
.\scripts\llm_sonnet.ps1 chat           # 多轮对话
```

Cursor 中已挂载 skill：`llm-claude-sonnet`（`.cursor/skills/`）。在对话里说「用 llm 审稿」即可让 Agent 按上述流程执行。
