# 无量纲 MDP 研究归档与下一阶段

2026-12-18 · codex/m20-froude-se · 基线 ebc8326 · 本页汇总清理前证据

**下一步要验证的是奖励设计能否复用。** 保留同一无量纲奖励函数及权重，在 M20 与 X3mini 上分别从头训练，比较独立策略的运动能力。已有实验没有完成这项验证。

[检查点及配置索引](../../evidence/archive/froude-20261218/checkpoints.csv) · [清理清单](../../evidence/archive/froude-20261218/cleanup.csv) · [归档口径](decisions.md) · [验证记录](experiments.md)

## 按问题回看证据

| 问题 | 结果和边界 | 证据 |
|---|---|---|
| 奖励换算是否保持参考机原有偏好 | 同状态回放和梯度校验支持数值等价。四个种子的末 100 轮训练回报均值为原版 75.23、换算版 72.80，不能据单个种子断言提升 | [权重和公式](../m20-froude-rewards/decisions.md) · [验证](../m20-froude-rewards/experiments.md) · [逐轮记录](../../evidence/froude/multi/returns.csv) |
| 单一无量纲配置怎样映射到不同尺度 | M0～M3 完成了参考尺度、时间、动作、观测、控制和奖励的 Flat 映射。早期回放采用当时的复位逻辑，跨阶段应使用修订后的同批对照 | [文献与设计](../m20-dimensionless-mdp/decisions.md) · [虚拟缩放](../m20-dimensionless-mdp/experiments.md) · [站姿修订](../x3mini-similarity/experiments.md) |
| X3mini 的超限及振荡是否已解决 | 膝峰值受初始落差影响。所测 Newton MJWarp 路径不执行速度硬限幅。G 组原轮体加 0.01 kg·m² 可消除该悬空振荡，不能保证闭环不过速 | [速度与落地](../x3mini-velocity-limits/experiments.md) · [轮稳定性](../x3mini-wheel-stability/experiments.md) · [PACE](../x3mini-pace-comparison/experiments.md) · [G 组](../x3mini-armature-001/experiments.md) |
| 相同拓扑是否足够 | 关节支点、站姿及高轮速下的驱动限值改变状态响应。相近累计奖励还可能掩盖各奖励项相互抵消 | [840 条开环回放](../cross-robot-reuse/experiments.md) · [分项](../../evidence/reuse/terms.csv) |
| 同一个冻结策略能否直接复用 | 原机与虚拟机各完成 18/18，G 完成 15/18，三台 PACE 模型各 12/18。失败集中在转向和组合。63 个 M20 小幅扰动组合均未跌倒，平均回报保持率 99.10% | [2,412 条闭环轨迹](../frozen-transfer/experiments.md) · [任务明细](../../evidence/frozen_transfer/tasks.csv) |

![冻结策略迁移及扰动](../../evidence/frozen_transfer/transfer.png)

## 仍需区分的三个问题

1. **制造参数鲁棒性来自何处**。训练域随机化可能有贡献。当前只冻结评估了一个检查点，缺少其余条件相同、训练时关闭随机化的对照，不能把 99.10% 归因于域随机化。也未训练 X3mini 源策略来检验同型号多台 X3mini 的迁移。
2. **尺度与零样本迁移**。这次相似缩放下表现接近，跨型号直接迁移存在失稳，不能推出所有无量纲 MDP 或其他网络都无法迁移。
3. **同奖励独立训练**。之前的八次正式训练均为 M20。跨机冻结回报和开环评分无法回答 X3mini 用同权重独立训练后的表现。

## 后续 PPO 验证建议，尚未执行

固定无量纲奖励及权重、任务分布、网络结构、训练预算和评估协议。只将单位换算、轴序、站姿及已确认的物理参数放在各机适配层。两机型用配对随机种子独立训练，保留相同的无量纲时间预算，同时报告实际交互步数。明确 G 或辨识参数的使用口径，避免用不同物理模型混合计算主结果。

以独立于训练奖励的指标比较，至少覆盖指令跟踪、转向与组合完成率、跌倒、额定速度越界、饱和、无量纲功率和收敛样本量。预先约定可接受差距，报告跨种子不确定性，不能用均值接近或差异不显著直接判定等效。若要检验域随机化贡献，另设有无随机化的配对训练，使用同一扰动评估集。
