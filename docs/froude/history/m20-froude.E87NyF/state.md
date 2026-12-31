# M20 Froude 奖励

- codex/m20-froude-se，基线 codex/isaaclab3-se-training（ebc8326）。已完成 [实施方案](decisions.md)、M20 奖励及权重换算、[回放、性能与训练对照](experiments.md)。未提交或推送。
- 全仓 17 项测试通过，pre-commit 全量与新增文件检查通过。Rough、Flat 同状态回放和梯度检查通过。两组 Flat PPO 各完成 2000 轮，末 100 轮回报原版 72.14、新版 78.58。曲线及 CSV 在 logs/froude/。
- 当前任务已完成。单种子结果不足以说明稳定提升。如果后续要评估学习收益，下一步用多种子配对训练和独立固定命令评估。
