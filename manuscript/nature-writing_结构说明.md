# nature-writing 应用说明（本稿）

## 一句话论点

在雅砻江两河口站合成小时数据上，我们表明：在统一 LSTF 协议下，**Informer 未在 MAE/RMSE 上优于 LSTM**，但提供了可复现的对照框架与分步长诊断，为真实 SCADA 验证奠定基础。

## Section outline（引言）

1. 流域水风光基地 → 短期出力预测作为调度接口  
2. 任务形式化（168 h → 24 h）与 LSTF 对齐  
3. LSTM / Informer / 混合水文 DL 脉络 + 三处研究空白  
4. 四项贡献 + 创新边界（方法—实验，非现场精度）  

## Section outline（讨论）

1. 核心结果：略优 LSTM + 负结果的科研价值  
2. 与 Informer 原文、水电 DL、水文综述的关系  
3. 四条局限（合成数据、简化实现、基线不全、单站）  
4. 向安康/雅砻江数据迁移的五步路线  

## Claim–Evidence map

| Claim | Evidence | Status |
|-------|----------|--------|
| 两模型误差同量级 | 表 1：MAE≈30.4 MW，相对差<0.5% | supported |
| LSTM MAE/RMSE 略优 | 表 1 | supported |
| Informer 训练更慢 | 表 1：137.7 s vs 68.1 s | supported |
| Informer 普适优于 LSTM | 无 | **未支持（已明确否定）** |
| 适用于真实电厂 | 无 SCADA 实验 | needs evidence |

## 假设与待补材料

- [4] 中国电机工程学报条目建议在 CNKI 核对卷期页。  
- 若投英文稿，可用 nature-polishing 将引言/讨论译为 Nature-leaning English。  
- 若导师要求 CNS-only 引用，需缩小范围并改写部分背景句（见 `文献与引用说明.md`）。
