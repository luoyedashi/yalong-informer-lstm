# -*- coding: utf-8 -*-
"""简化调度与成本参数（可调，非真实电价）。"""
from __future__ import annotations

# 相对成本权重（无量纲，缺供 >> 弃电）
COST_SPILL = 1.0          # 弃电/弃水等价溢出
COST_DEFICIT = 15.0       # 缺供 / 切负荷
COST_RESERVE_MW = 8.0     # 每小时预留的备用容量（MW·h 等价）

# 日前计划：负荷 - 新能源预测 - 水电计划 ≈ 0 时的安全裕度
RESERVE_SIGMA_MULT = 1.28  # ~90% 单侧（新能源预测误差）

# 水电爬坡（MW/h），简化
HYDRO_RAMP_MW = 400.0

# 评估：测试段抽样窗口数（None=全部测试窗）
MAX_EVAL_WINDOWS: int | None = 500
