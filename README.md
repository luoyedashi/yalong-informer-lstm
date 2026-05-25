# 雅砻江水风光互补：预测 → 简化调度（主方向）+ 深度学习预演（附录）

**主方向：** 预测误差如何转化为**弃电、缺供、备用**成本（`dispatch/` + `run_dispatch_study.py`）。  
**附录：** Informer vs LSTM 对比（合成数据上信息量有限，见 [`AUDIT.md`](AUDIT.md)）。

## 数据

```powershell
python scripts/generate_data.py   # 写入 data/raw/（可复现）
```

若未生成，则回退读取 `../yalong_basin_preplay/`。

**声明：** 出力由简化公式生成，峰值约 0.88 GW，与元数据装机 3 GW 不一致。

## 预测 → 决策（推荐主流程）

```powershell
pip install -r requirements.txt
python run_dispatch_study.py     # results/dispatch_study.json
python plot_dispatch_figures.py  # figures/Fig4–Fig6
python build_presentation.py   # presentation/水风光预测与简化调度_大创汇报.pptx
python export_dispatch_pdf.py  # 可选：主报告 PDF
```

说明见 [`manuscript/调度接口_预测到决策.md`](manuscript/调度接口_预测到决策.md)。

## 预测精度评估（附录）

```powershell
python run_benchmark.py          # 统计基线 → results/benchmark.json
```

## 深度模型训练

```powershell
python train_compare.py
python plot_nature_figures.py
```

## 产出

| 文件 | 含义 |
|------|------|
| `results/dispatch_study.json` | **调度情景成本、敏感性、示例窗** |
| `figures/Fig4–Fig6` | 情景成本、误差敏感性、示例日平衡 |
| `results/benchmark.json` | 持久性 / 周季节 / 岭回归 + DL 对照 |
| `results/metrics.json` | LSTM/Informer 单次训练（seed=42） |
| `figures/Fig1–Fig3` | 论文图（matplotlib 样式，非期刊投稿包） |
| `manuscript/论文_水风光预测与简化调度研究.md` | **主报告稿** |
| `manuscript/论文_水风光预测与简化调度研究.pdf` | 主报告 PDF |
| `presentation/水风光预测与简化调度_大创汇报.pptx` | **大创汇报 PPT** |
| `manuscript/论文_雅砻江…Informer与LSTM….md` | 附录：点预测对比 |
| `AUDIT.md` | 缺陷清单与重做标准 |

## 导出 PDF / PPT（附录稿）

```powershell
python export_paper_pandoc.py      # 旧版 Informer/LSTM 论文 PDF
```

## GitHub

https://github.com/luoyedashi/yalong-informer-lstm
