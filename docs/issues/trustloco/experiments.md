# 核对与验证记录

## E01 · 2026-12-31 · 固定来源

- 两个主工作区分别在 feat/m20-rough-newton-shac 和 dev。r3la 有未提交修改。新工作树使用本地 master `57251b0dbcdd3860b6c8df86cc2c1a3f96cfd637`（领先 origin/master 五次提交）和 main `ed2364882dca70728ac678d431f50b57460b2569`。未切换原工作区。
- 读取 [论文 v1](https://arxiv.org/pdf/2612.23745) 的第 3–7 页，核对图 2、4、式 1–8、表 1–2。GitHub 目录 API 返回 403，改以只读 Git 目录和 [固定版本](https://github.com/ShengqianChen/TrustLoco/tree/4577e8b0b90489a41b6d6d53b88e67a1334ce349) 逐文件核对。公开命令仅覆盖训练、干净采集、标定。未发现可直接运行的表 1–2 评测入口。
- 对照 [控制循环](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L743-L790)、[配置](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w_config.py)、[掩码](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/rsl_rl/utils/depth_mask_curriculum.py#L200-L258)、[特征库](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/calibration.py#L65-L110) 和 [全局判别](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/vte.py#L126-L142)。确认全环境参与、gap 覆盖规则、全局门控历史状态和外部阈值依赖。未得到本项目训练后模型对应的真实遮挡标定值。
- 本机 Isaac Lab `618b1d313a1f7a5d947d3a7a35d741d684247e06`，VERSION 3.1.0。对应检出内 `source/isaaclab/isaaclab/envs/direct_rl_env.py:434–474` 为先判结束再算奖励、重置、输出观测。`source/isaaclab_rl/isaaclab_rl/rsl_rl/vecenv_wrapper.py` 合并结束标志。`entrypoints/backends/runner_rsl_rl.py` 支持算法配置与环境 checkpoint/restore。根 pyproject.toml 第 87、174 行引用 extras 包，需实测环境隔离。
- 预算按元素数 × 4 字节换算。847 维状态为 317.625 MiB，24 步深度为 1753.125 MiB，8 个视觉帧为 584.375 MiB。未实测 GPU 峰值、梯度或收敛。

## E02 · 2026-12-31 · 基线预检

为隔离自动修复，在临时目录对本地功能分支 HEAD 的完整副本运行 `pre-commit run --all-files`。使用 r3la 原有虚拟环境的 pre-commit。最初用空索引导入归档会误判全部旧文件为新增，已改用保留 HEAD 的本地 Git 副本重新验证。未加入本次文档时，rsl_rl 通过，r3la 的 Ruff 检查与格式、YAML、文件末尾和拼写五项失败。Ruff 报 24 项，副本自动修复 7 项后剩 17 项。既有 YAML 含 Python tuple 标签。不可在本次仅文档范围内修复既有业务代码。

## E03 · 2026-12-31 · 交付检查

在完整临时副本中加入本次五份文档，运行 `git diff --cached --check`、`pre-commit run --files docs/issues/trustloco/*.md` 和 `pre-commit run --all-files`。前两项通过。全仓结果与 E02 的无文档基线按行排序后完全相同。以下为可按基线提交复查的定位信息。

| 钩子 | 已有问题 |
|---|---|
| ruff-check | 余 4 项 E501、12 项 B008、1 项 SIM118。例见 [M20 注册](../../../src/r3la/tasks/velocity/config/DeepRobotics/M20/__init__.py#L25) 和 [步态项](../../../src/r3la/tasks/velocity/mdp/gait.py#L22) |
| ruff-format | 副本会重排 3 个旧 Python 文件 |
| check-yaml | docs/froude/evidence 下多份 params/env.yaml 第 5 行含 Python tuple 标签 |
| end-of-file-fixer | 既有 pyproject.toml、配置及历史资料缺少规范结尾 |
| codespell | 既有 README 第 25 行拼写和历史资料里的关节缩写 |

自动修复仅影响隔离副本。原分支没有业务变更。文档链接和需求一致性另行核对。检查日志为临时本机证据，见 [基线输出](/tmp/trustloco-verify-wa1WBE/r3la.log)、[含文档输出](/tmp/trustloco-verify-UxCByR/r3la.log) 和 [文档专检](/tmp/trustloco-verify-UxCByR/r3la-docs.log)。基线修复后再跑全仓检查。

## E04 · 2026-12-31 · 时序观测与管理器可行性

在 CPU 上用 `/home/sevnce-mr/r3la/.venv/bin/python` 导入本机 Isaac Lab 3.1.0，inspect 确认 ObservationManager 来自 `/home/sevnce-mr/IsaacLab`。从 [上游本地测试文件](/home/sevnce-mr/IsaacLab/source/isaaclab/test/managers/test_observation_manager.py#L460-L493) 选取 `group_history_flatten_order or compute_updates_history_only_when_requested`。仅运行该文件的选定用例，禁用项目 conftest 与缓存，8 个通过，38 个未选。独立运行未注册 unit 标记，产生 1 条提示。

额外用两个 CPU 模拟环境和真实 ObservationManager，设置 9、32、16 维三个观测项。按帧号每步递增 100，另给环境和维度编号，连续写 14 次。每次写后读取一次，断言普通读不推进时间。第 13 步结果如下。

| 历史长度 | policy | 当前帧 | Hist | TCF | 拼接特权字段后的宽度 |
|---|---|---|---|---|---|
| 11 | [2,627] | 13 | 3–12 | 8–12 | 847 |
| 10 | [2,570] | 13 | 4–13 | 9–13 | 790，去重 |

单独重置第 2 行再写一帧，该行所有槽位填入首样本，另一行按时间平移一帧。上述检查验证时序和合成张量尺寸，没有运行 Go2-W 或 critic。按 [Manager 步进顺序](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/envs/manager_based_rl_env.py#L209-L274) 静态核对终止、奖励、重置、命令和观测。子步力矩、到点判定及课程恢复仍待集成验证。
## E05 · 2026-12-31 · 修订 2 文档检查

按 E03 同一隔离方式执行，五份文档的差异空白检查、文档专检通过。全仓 `pre-commit run --all-files` 有五项失败，将输出逐行排序，与 E02 同基线未加入文档时的结果完全一致。未将自动修复带回工作树。[本机文档日志](/tmp/trustloco-verify-XFVLtA/r3la-docs.log) 和 [全仓日志](/tmp/trustloco-verify-XFVLtA/r3la.log) 为临时证据。

## E06 · 2026-12-31 · 资产、安装和物理步进

独立工作树使用本机 Isaac Lab 3.1.0 的 618b1d3 和相邻的 rsl-rl-lib 6.1.0。离线解析缺锁定 Git 依赖，联网重锁后执行 `uv sync --locked --extra ovphysx --extra importers` 成功，仅一个发行包提供 rsl_rl。实际启动输出两个工作树导入路径及提交号。见 [URDF 清单](asset-inventory.md)。

- RTX A5000，OVPhysX，4 环境平地，无粗糙度，轮动作 1，腿动作 0，150 步有限。控制步 120 的前向位移约 1.00–1.38 m。仿真关节索引按动作顺序为 0、4、8、12、1、5、9、13、2、6、10、14、3、7、11、15。见临时日志 [/tmp/tl-flat.log](/tmp/tl-flat.log)。
- GPU 混合地形首次启动失败。日志先报 128 MiB 分配失败和场景创建失败，再报 articulation 绑定失败，当时空闲显存约 1.1 GiB。未终止其他进程。CPU 隐藏 CUDA 时 Warp 固定页分配失败，保留驱动可见并显式选择 CPU 后通过四地形 32 步随机动作测试。见 [/tmp/tl-mix.log](/tmp/tl-mix.log) 和 [/tmp/tl-cpu.log](/tmp/tl-cpu.log)。
- 增加指令时钟、超时 999/1000/1001、部分重置、末航点、历史顺序、16 轴子步、20 个奖励公式和时间缩放测试。墙面为解析射程输入，悬崖为已知高度格。更新训练粗糙度和楼梯后复测。`python -m pytest -q tests` 共 17 通过，109 个警告，含 OVPhysX 接口弃用提示。见 [/tmp/tl-envtest.log](/tmp/tl-envtest.log)。

## E07 · 2026-12-31 · 训练和数据流程

执行[指南](runbook.md)中的 CPU 短调度，seed 0。每轮 96 个环境步。4 轮实际学生比例为 0、0.5、1、1，最后一轮总可见率约 83%，gap 为 100%。另跑 MLP 消融和原检查点续训，见[临时输出](/tmp/tl-run-pvRhFp)。本次短调度模型 model_3.pt 的 SHA256 为 `938444eb604e69f1f3fe3a19a9b096c33e511b180057b7f15775d12188ba83da`。

- 沟壑 7 级，seed 100，8 个环境，采集到 8 个结束回合，400 个唯一的步号与环境号组合，图像尺寸 55×85。只验证一份建库样本。
- 渐进沟壑，GD，seed 300，2 个环境各 1 回合。两行都在 3101 步即 62.02 s 超时。每行 621 个视觉时刻均拒绝 25 块，视觉权重 0，本体 1。见[临时汇总](/tmp/tl-run-pvRhFp/gd/summary.json)。这是流程检查，模型未正式训练。
- 变更文件和空白检查通过。按 E03 方式在临时 Git 副本执行 `pre-commit run --all-files`，r3la 的 ruff check、ruff format、check yaml、end-of-file-fixer、codespell 仍失败，涉及已有 velocity 配置、历史 YAML、记录和 README。最近一次业务代码检查日志见 [全仓](/tmp/trustloco-verify-WEMPCi/r3la.log) 和 [变更](/tmp/trustloco-verify-WEMPCi/r3la-changes.log)。
