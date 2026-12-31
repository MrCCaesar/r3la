# TrustLoco 复现进度 · r3la

2026-12-31 · [需求修订 18](requirements.md) · [本仓方案](technical-design.md) · [设计决策](decisions.md) · [实验记录](experiments.md) · [rsl_rl 进度](../../../../rsl_rl/docs/issues/trust-loco-reproduction/state.md)

## 当前进度

- **修订 18**　已更新 [README](../../../README.md#准备环境)，覆盖环境准备、训练与续训、播放、视觉标定、评估和实机接入边界。13 个 Bash 示例通过语法检查，18 项测试通过。两种融合方式的学生权重提取通过 CPU 对照，合成深度打包结果与仿真一致。详见 [README 核验](experiments.md#readme-核验)。
- **交付范围**　仅提交 r3la 的 README 和本目录工作记录，交付时核对本地提交与 `origin/codex/trustloco` 是否一致。文档专项检查通过，全仓仍有五类存量问题，保持开放。未改业务代码或 rsl_rl。
- **修订 17 交付**　归并文档、旧目录清理和用户的 Go2W 配置（`run_name = "ReproductionRun"`）已推送，已核验 r3la `acc466e` 和 rsl_rl `9afecf8` 分别与各自远端一致。
- **文档归并**　两仓统一使用 `docs/issues/trust-loco-reproduction/`。修订 16 仅整理文档，当时未提交或推送。原目录的 41 份 Markdown 正文和 8 个附件已核对。详见[归并核验](experiments.md#文档归并核验)。
- **复现基线**　r3la `19885f8`、rsl_rl `07c439b`。Isaac Lab 原生训练入口，默认 Newton MJWarp，55 维单帧、11 帧历史、825 维 critic。默认规模已完成短训，长期训练、全量标定、论文规模对照和实机验证仍未完成。
- **性能**　[Go2W 专项](experiments.md#go2w-训练性能)已停止 N1，未接入正式流程。5 万轮 ≤ 24 小时的目标尚未达成。
- **后续**　继续在本目录记录进展。原有 r3la 全库检查问题仍待处理。[四项源码分析](experiments.md#源码分析)中的建议尚未成为实现要求。

[运行指南](runbook.md) · [资产清单](asset-inventory.md) · [地形截图](evidence/resolution/overview.jpg) · [性能数据](evidence/newton-profile.json) · [N1 测量摘要](evidence/n1-evidence.json) · [仓库历史附录](repository-history.md)

## 历史进度

以下为各阶段完成时的记录。提交权限和待办事项以[本次交付](requirements.md#本次交付)和上方当前进度为准。

### 原生训练入口与复现验证

2026-12-31 · [需求修订 15](requirements.md) 与[方案修订 7](technical-design.md)。默认 Newton MJWarp，保留 OVPhysX，本次仅本地提交，不推送。

- 已实现 0.075 m 粗糙面、独立立面、横向通道、单网格、MDP 延迟导出及环境引用。保留 DelayedPD、55×11 和 825 维 critic，算法不变。
- 双后端小场景通过。Newton 10×40 地图、4096 环境完成两轮常规训练和五轮计时，损失有限。详见 [E22–E23](experiments.md)。只做 Profiling 与可行性分析。
- OVPhysX 全图两轮、Newton 短调度与续训、单层深度采集完成。短调度楼梯回放 2 次均超时。r3la 测试 23 项通过，rsl_rl 312 项通过、1 项跳过。详见 [E24](experiments.md)。
- 两仓专项检查和 rsl_rl 全仓检查通过。r3la 全仓尚有任务外的 Ruff、YAML、文件结尾及拼写问题，未将隔离副本的自动修改带入工作树。议题保持开放，下一步需单独处理存量检查问题。尚未开展长期训练、全量标定、论文规模对照或实机验证。
- 已分别本地提交 r3la `5bac584` 和 rsl_rl `7aad4cc`。两个主目录均已切到 `codex/trustloco`，未推送，原有议题文件校验一致。主目录虚拟环境已指向本地源码，四轮 GPU 短训练完成，全部损失有限，详见 [E25](experiments.md)。已复核两仓检查，r3la 上述存量问题未变。
- 修订 13 已实现并更新两仓方案与运行指南，详见 [E26–E27](experiments.md)。11 组地形的 88 个数组完全匹配。注册和任务测试通过 24 项。默认无可视化、Viser 短训均完成四轮。Viser 4096 环境两轮损失有限，已验证本地场景传输。沟壑采集 100 帧，短训策略楼梯回放超时。未测量浏览器帧率。
- 修订 14 完成。删除独立训练脚本，改用 `isaaclab train`。两仓方案已更新，运行指南包含启动、短训练、录制与续训。默认 4096 环境带 Viser 的两轮 PPO 完成，13 项损失有限。四环境覆盖默认恢复优化器、旧检查点重置优化器、视频解码、MLP 回放、TCF 采集与 OVPhysX。详见 [E28–E29](experiments.md)。
- r3la 26 项测试和 rsl_rl 13 项相关测试通过。两仓变更检查、rsl_rl 全仓检查通过，r3la 全仓 5 项历史问题仍待独立处理，议题保持开放。未改 Isaac Lab 或 rsl_rl 业务代码。仍限单设备 FP32，未做长期训练。
- 修订 15 交付范围已确认。两仓分别提交本任务文件，保留其他议题和本地生成物，不推送。

### 旧工作树清理

2026-12-31 已完成清理。两个旧工作树无待提交代码，已检查忽略文件。使用 `git worktree remove` 移除两个分离 HEAD 工作树，未使用强制参数。两个路径和工作树登记均已移除，保留父目录中的 IsaacLab 符号链接。

主目录仍在 `codex/trustloco`，r3la 的 `6402db7` 和 rsl_rl 的 `ee3806d` 均未移动，旧提交分别为其父提交。另一工作树 `codex/isaaclab3-se-training` 未变。主目录虚拟环境已成功导入两个主目录中的源码，rsl-rl-lib 为 6.1.0。未改业务代码，未提交或推送。清理范围内无后续操作。

隔离副本中清理记录专项检查通过。rsl_rl 全仓通过，r3la 全仓仍有 5 项存量检查失败，输出与清理前一致，待原议题处理。临时日志位于 `/tmp/trust-cleanup-4Yn1AAtB/`。

### Go2W 训练性能

2026-12-31 按[修订 3](requirements.md#go2w-训练性能)终止 N1，清理完成。N1 不再安排验证或接入。5 万轮训练控制在 24 小时以内的总体目标尚未达成。

- [E4](experiments.md#性能-e4) 分组版生成时间降低 22.77%，直接筛选降低 13.86%。[E5](experiments.md#性能-e5) 分组版物理步进降低 13.70%，每轮从 4.918 降至 4.650 秒，短窗线性折算 5 万轮约 64.6 小时，离 24 小时尚远。
- [E6](experiments.md#性能-e6) 默认配置存在接触点及力差异。原始自对照也有差异。[E7](experiments.md#性能-e7) 固定顺序诊断 9 帧几何一致，线性力误差接近自对照。含预热的进程峰值分组版高 2 MiB。非视觉梯度完全一致，视觉梯度有微小差异。详见[测量摘要](evidence/n1-evidence.json)。
- 已删除第一阶段 E3 和 N1 两个临时目录，清理前合计约 4.90 GiB。已核实两个目录均不存在，测量摘要校验值未变。保留此前的 E2 基线。
- [终止决定](decisions.md#11-终止-n1)已记录。未改动 Newton、r3la 或 rsl_rl 正式源码和训练配置，保留清理前已有的 Go2W 配置改动。未提交或推送。
- [E8](experiments.md#性能-e8) 两仓差异检查通过。独立副本全量 pre-commit 中 rsl_rl 通过，r3la 与原始 HEAD 均有五类既有失败，未触及本议题文件。需单独处理既有检查问题才能全绿。
