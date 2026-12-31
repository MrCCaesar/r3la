# Froude 无量纲 MDP 研究归档

2026-12-31 结项，采用方案 A。历史文档中的训练计划、文件清单和原始路径代表当时状态。本归档保留报告、配置和实验数据，不含策略权重、优化器、业务代码及旧版含检查点的 ZIP。历史检查点哈希仅用于标识实验。原工作树相对路径 `logs/` 在归档中对应 `evidence/`。

## 推荐阅读顺序

1. [历史研究与证据索引](research/froude-archive/README.md)，含奖励换算、虚拟缩放、轮驱动、跨机迁移和小扰动实验。
2. [P0 配置与评价验证](research/m20-x3mini-ppo-equivalence/experiments.md)及[运行记录](research/m20-x3mini-ppo-equivalence/p0-evidence.md)。
3. [P1 配对训练报告](research/m20-x3mini-ppo-equivalence/p1.md)和[逐种子数据](evidence/p1_20261220/summary.csv)。两机各三次独立训练均未达到收敛门槛，没有满足条件的同速 CoT 配对，无法认定性能等效。

![P1 训练与验证结果](evidence/p1_20261220/p1.png)

## 资料定位

- [研究记录](research/)和[早期文档快照](history/)保留技术决策、失败记录及结论边界。链接已调整，移除的代码及外部依赖以原路径标注。
- [早期训练索引](evidence/archive/froude-20261218/checkpoints.csv)和[P1 训练索引](evidence/p1_20261220/manifest.csv)保留原始数据。对应配置见[早期 M20](evidence/rsl_rl/deeprobotics_m20_flat/)和[两机配对训练](evidence/rsl_rl/paired_froude_flat/)各运行目录下的 params。
- [逐次收敛](evidence/p1_20261220/curve.csv)、[速度超限](evidence/p1_20261220/limits.csv)、[冻结验证](evidence/p1_20261220/validation_limits.csv)、[能耗](evidence/p1_20261220/mechanics.csv)及[配对筛选](evidence/p1_20261220/energy.csv)保留原始表格。
- 在本目录执行 `sha256sum -c SHA256SUMS` 可核验归档。
