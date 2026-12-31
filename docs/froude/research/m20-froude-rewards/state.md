# M20 Froude 奖励

- codex/m20-froude-se，基线 codex/isaaclab3-se-training（ebc8326）。已完成 [实施方案](decisions.md)、M20 奖励及权重换算、[回放、性能与训练对照](experiments.md)。未提交或推送。
- 全仓 17 项测试通过，pre-commit 全量与新增文件检查通过。Rough、Flat 同状态回放和梯度检查通过。两组 Flat PPO 各完成 2000 轮，末 100 轮回报原版 72.14、新版 78.58。曲线及 CSV 在 logs/froude/。
- 新增 7、123、2026 的 6 次配对训练均已完成，配置、检查点及 12000 条回报已核验。[结果](experiments.md#三组配对结果)与曲线见 logs/froude/multi/。无量纲版平均提前 5 轮达到 70，末 100 轮平均低 7.07%，跨种子波动较大。
- 无待完成的训练。本轮只更新实验记录及本地日志。若要解释差异，下一步可做同版同种子重复训练及独立策略评估。
