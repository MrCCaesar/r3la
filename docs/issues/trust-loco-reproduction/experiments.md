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

在完整临时副本中加入本次五份文档，运行 `git diff --cached --check`、`pre-commit run --files docs/issues/trust-loco-reproduction/*.md` 和 `pre-commit run --all-files`。前两项通过。全仓结果与 E02 的无文档基线按行排序后完全相同。以下为可按基线提交复查的定位信息。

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

## E08 · 2026-12-31 · 原生延迟和管理器时序可行性

- 环境为本机 Isaac Lab 3.1.0 `618b1d313` 和现有 r3la 虚拟环境。使用 `python -B` 在内存直接实例化单组 DelayedPDActuator。CPU，seed 0，16 个环境、12 腿轴和 4 轮轴，固定关节初值、零速度、无增益扰动。Warp 报 CUDA 不可用，CPU 执行正常。
- 重置后延迟为 `[4,4,3,0,3,4,2,3,2,3,1,1,1,4,3,1]`，位置与速度相同。连续三组各四次 compute，输入依次对应动作 1、0、1。首组立即得到腿 10、轮 5 N·m，后两组在延迟指定的子步切换，逐轴匹配。仅重置行 0、1 后首次输入零得到零力矩，其他行延迟不变，输出按原历史延续。
- 静态核对 [管理器顺序](technical-design.md) 与传感器实现。控制步先终止、奖励、记录，再重置和刷新命令。以上测试未运行 JointAction 与真实关节的整机闭环。OVPhysX 子步、接触历史 0/4、奖励差分和记录项生命周期待集成验证。[算法侧 E07](../../../../rsl_rl/docs/issues/trust-loco-reproduction/experiments.md) 单独验证宽度。

## E09 · 2026-12-31 · 修订 3 环境与动作

- 本机 Isaac Lab 3.1.0 `618b1d313`、OVPhysX、Python 3.12。CPU 测试用 OMP/MKL 各 2 线程。先通过[接触与记录测试](/tmp/trustloco-v3-sfmoKt/contacts.log)，核对重置前末位置、最大进度以及 0/4 两端点与相邻控制步总力一致。
- 首次原生执行器集成在 [startup](/tmp/trustloco-v3-sfmoKt/s2.log) 读 stiffness 失败。关闭该任务的 Newton 执行器接管后，发现[首次步进前](/tmp/trustloco-v3-sfmoKt/s2pd.log)软速度限制缓存仍为零。核对 ActuatorCollection 的写入时机，改成初始化检查执行器额定值、步进后检查软限与求解器值。另修正[测试变量初始化顺序](/tmp/trustloco-v3-sfmoKt/s2full.log)。
- [动作迁移测试](/tmp/trustloco-v3-sfmoKt/s2done.log) 16 项通过。覆盖 0…4 子步延迟、16 轴脉冲和限幅、增益标签、每步 4 次执行器计算、应用力矩、20 项奖励。切换 55 维后新增失败与成功超时同时触发、重置首个目标、重复读取及碰撞分块检查。[最终全套](/tmp/trustloco-v3-sfmoKt/r3la-all.log) 21 通过，406 条警告，含显式执行器及原生 ActionTerm 内部接口弃用提示。
- 裁剪回归测试用真实 ObservationManager、CPU 模拟数据，将角速度、关节速度、动作和实际线速度同时设为 ±120。逐列得到 ±25、±5、±100、±200，且输入未变，符合先裁剪再缩放。
- [CPU TCF](/tmp/trustloco-v3-sfmoKt/train/updates.jsonl)、[MLP](/tmp/trustloco-v3-sfmoKt/mlp/updates.jsonl)、[续训](/tmp/trustloco-v3-sfmoKt/resume/updates.jsonl) 和 [A5000 短调度](/tmp/trustloco-v3-sfmoKt/cuda/updates.jsonl) 均完成，算法侧见 [E08](../../../../rsl_rl/docs/issues/trust-loco-reproduction/experiments.md)。CPU TCF 第 3 轮检查点在沟壑 7 级用 seed 100、8 环境取得 8 个结束回合、[400 张深度](/tmp/trustloco-v3-sfmoKt/data/bank-2-7.pt)。已核对模型摘要、索引唯一、图像有限。渐进沟壑 GD，seed 300，[两个回合](/tmp/trustloco-v3-sfmoKt/gd/summary.json)均 3101 步超时，逐回合 621 个视觉时刻全部拒绝 25 块，视觉权重为零。这里只验证流程。

## E10 · 2026-12-31 · 4096 环境与碰撞几何

A5000、seed 0、每轮 24 步，均只跑 2 轮。先用四类地形各一列、单行地图及短课程完成[两轮更新](/tmp/trustloco-v3-sfmoKt/batch.log)，第二轮包含一个完整视觉窗口。切换默认 10×40 地图和正式调度，[首次日志](/tmp/trustloco-v3-sfmoKt/default.log) 报 PhysX BV4 子节点过多、地形碰撞生成失败。尽管程序正常退出，[两轮均有 4096 次跌落](/tmp/trustloco-v3-sfmoKt/default/updates.jsonl)，此轮产物无效。分行后使用 3×4 测试地图逐三角形对照，全局顶点坐标和顺序完全相同。

[首次分块试验](/tmp/trustloco-v3-sfmoKt/map.log) 的地形构建成功，两轮均无跌落。PhysX 报接触缓冲区溢出，所需容量最高为 343803，超过配置的 327680。该次结果不用于训练验证。将任务的 `gpu_max_rigid_patch_count` 改为 524288，其他训练配置不变。

[相同默认场景复测](/tmp/trustloco-v3-sfmoKt/verified.log) 未再出现 PhysX 错误、BV4 构建失败或缓冲区溢出。[两轮统计](/tmp/trustloco-v3-sfmoKt/verified/updates.jsonl) 中损失和统计量均有限，跌落计数均为零，第二轮有 9 次基座接触和 7 次倾斜，均按项计数，完成 1 个视觉窗口。读取 model_1.pt，已完成更新数为 2，窗口为 11×55，actor 和 critic 首层权重分别为 [512,110] 和 [512,825]。PyTorch 的最大已分配显存为 6071857664 字节，不包含完整仿真器开销。这里只覆盖正式调度前两轮。

## E11 · 2026-12-31 · Newton MJWarp 兼容性评估

用户确认仅评估迁移可行性。两仓均使用 `codex/trustloco` 当前工作树，未变更业务代码、需求、技术方案或默认后端。Isaac Lab 3.1.0（618b1d313）、Newton 1.9.0rc1、MuJoCo Warp 4.1.0、RTX A5000、seed 0。用临时进程加载 Isaac Lab 速度任务的 `RoughPhysicsCfg.newton_mjwarp`，保留显式延迟 PD 和 5 ms 物理步、4 倍降频，求解器每步两个子步。所有临时适配均随进程退出失效。

- [仅替换物理配置](/tmp/trust-newton-iRDY6j/newton0.log) 时接触传感器未匹配刚体。Newton 标签从 Robot/Geometry/base 向下嵌套。临时采用 `{ENV_REGEX_NS}/Robot/.*` 后，[启动事件](/tmp/trust-newton-iRDY6j/newton1.log) 因 ArticulationView 缺少 get_material_properties 而中止。
- 保留质量、质心及增益采样，临时将每个环境的同一摩擦标签广播到该机器人所有形状的 shape_material_mu，并通知 SHAPE_PROPERTIES。[4 环境、120 控制步](/tmp/trust-newton-iRDY6j/newton2.log) 包含两次单环境超时重置，观测与奖励有限，新深度帧 24 次。非重置行接触历史索引 4 与上个控制步的读数一致，执行器集合与显式 PD 的 applied_effort 一致。此项未验证实际接触力和力矩与 OVPhysX 等价。
- 同优先级接触按较大摩擦系数合成。PPO 试验临时将地面摩擦设为 0.05，低于机器人采样下限 0.125。[首次联调](/tmp/trust-newton-iRDY6j/newton3.log) 在训练完成后读取诊断属性多取了一层 native。改读 backend.solver.mjw_model 后，[64 环境、2×4 地图](/tmp/trust-newton-iRDY6j/newton4.log) 完成短调度 4 轮，每轮 24 步，全部损失有限。机器人几何体摩擦与标签最大绝对差为 0，未验证轮地牵引力等价。
- 64 环境中 43 个在控制步采样时至少有一个关节超过标注速度上限 0.01 rad/s 以上。固定初始高度 1.2 m、默认关节位置、零延迟、无域随机化，四轮给定 60 rad/s，连续 6 个控制步接触力为零。末步首个环境的四轮在 [OVPhysX](/tmp/trust-newton-iRDY6j/ovspin.log) 约为 30.1 rad/s，在 [MJWarp](/tmp/trust-newton-iRDY6j/nspin.log) 约为 60 rad/s。现有软限速奖励不能替代硬约束。
- [4096 环境、2×4 地图](/tmp/trust-newton-iRDY6j/newton5.log) 完成短调度 2 轮，每轮 24 步。损失有限，1887 个环境在上述采样中出现超速。
- [默认 10×40 地图、4096 环境](/tmp/trust-newton-iRDY6j/newton6.log) 使用正式调度，计划 2 轮。场景创建 19.48 s，物理模型构建 106.59 s。接触传感器构建后、第一轮更新前进程退出 137。2026-12-31 13:57:54（上海时间）内核日志确认 global_oom，终止本次 python 进程 PID 340597，anon-rss 25048472 kB。主机内存 31 GiB、交换区 8 GiB。nvidia-smi 每秒采样本进程显存，最高观测值 9408 MiB，未覆盖训练期。未定位导致峰值的具体分配点。求解器注册地形网格时复制顶点和面是待验证的内存来源。为避免再次耗尽主机内存，未按相同条件重试。
- 后续若批准迁移，先隔离默认地形与并行规模对主机内存的影响，复测默认场景并验证关节限速、接触阈值和有效摩擦。以上不构成训练收敛、性能或物理等价结论。

## E12 · 2026-12-31 · 主动与被动超速

沿用 E11 的本机版本与 A5000。4 个 Newton MJWarp 环境、seed 0、1×4 无粗糙度地图，基座初高 1.2 m，关节初始缩放 1，无随机化和延迟。保持轮关节 armature、PD、5 ms 物理步和两次内部积分，每个物理步采集四轮，表中为每环境左前轮。检查执行器组与单个执行器的 `applied_effort` 相同，悬空接触力为零。脚本和日志置于 `/tmp/trust-r4-MuclSG/`，与仓库实现分开。

- [PD 对照](/tmp/trust-r4-MuclSG/pd1.log) 和 [DCMotor](/tmp/trust-r4-MuclSG/dc1.log) 分别使用零延迟的 DelayedPD 和无延迟的原生 DCMotor。按 hip/thigh、calf、foot 分别以 23.7、35.55、23.7 N·m 同时充当堵转与额定力矩，以 30.1、20.07、30.1 rad/s 充当空载速度。数值来自 URDF 限值，只用来构造反例，未确认是真实电机曲线。四行目标为 60、30.1、0、−60 rad/s。以下为注入任何外部扰动之前的实测速度，单位 rad/s。

| 执行器 | 目标 | 第 1 步 | 第 2 步 | 第 24 步 |
|---|---:|---:|---:|---:|
| PD | 60 | 54.605 | 60.715 | 59.999 |
| DCMotor | 60 | 54.605 | 10.046 | 29.871 |
| PD | 30.1 | 34.675 | 29.338 | 30.100 |
| DCMotor | 30.1 | 34.675 | 26.309 | 30.099 |

- [外力矩试验](/tmp/trust-r4-MuclSG/dc2.log) 使用上述 DCMotor。24 步后目标归零 6 步，四行各轮沿局部 Y 轴施加 0、10、20、−20 N·m，仅持续一个物理步。左前轮分别达到 0.029、22.496、44.933、−44.963 rad/s。正向 20 N·m 行下一物理步电机施加 −22.467 N·m，轮速回到 −6.756 rad/s。该试验只隔离外力作用，没有模拟特定障碍物的实际冲量。
- 主动给定在上限内仍出现瞬态超速，外部扰动也可超速。真实堵转力矩、空载速度及温升降额未知。没有验证完整步态和真机。
- [共享延迟补测](/tmp/trust-r4-MuclSG/dclag.log) 通过临时组合原生 DelayedPDActuator 与 DCMotor 的计算路径，固定延迟 2 个物理步。相同 30.1 rad/s 阶跃和首轴腿位置阶跃在前两步未生效，第三步腿力矩为 10 N·m。轮阻尼为 0.4、0.5、0.6 时第三步左前轮速度分别为 27.74、34.67、41.61 rad/s。仅清空第 0 行执行器历史后该行立即响应零指令，其余行延迟两步。已对照执行器集合与单组力矩。该试验依赖本版本的继承顺序，未引入生产类，也未验证完整随机延迟分布。

## E13 · 2026-12-31 · 按阶段隔离主机内存

沿用 E12 软件与硬件，独立进程，seed 0。为隔离初始化，固定初态、禁用域随机化及延迟、粗糙度归零，不创建 PPO。记录 Linux 进程 RSS（/proc/self/statm）及累计峰值（ru_maxrss），单位 MiB。用调用包装和行追踪区分模型构建、[网格注册](../../../.venv/lib/python3.12/site-packages/newton/_src/solvers/mujoco/solver_mujoco.py#L8317)、MuJoCo 的 spec.compile()（9639 行）与 MJWarp put_model()（9758 行）。缩小试验设进程 RSS 9800 MiB 或系统可用内存低于 6 GiB 时退出的保护。以下为诊断分段读数，不能作为性能基准。

| 日志 | 环境数 | 地图 | 物理表示 | 编译前 RSS | 编译后 RSS | put_model 前 RSS | 至 reset 的进程峰值 |
|---|---:|---|---|---:|---:|---:|---:|
| [mem4](/tmp/trust-r4-MuclSG/mem4.log) | 4 | 2×4 | 2 Mesh | 2014.0 | 2758.9 | 2846.5 | 2877.0 |
| [mem4096](/tmp/trust-r4-MuclSG/mem4096.log) | 4096 | 2×4 | 2 Mesh | 2204.1 | 2993.8 | 3081.3 | 4269.9 |
| [mem50](/tmp/trust-r4-MuclSG/mem50.log) | 4 | 5×10 | 5 Mesh | 2828.7 | 5997.8 | 6363.7 | 6499.4 |
| [hf50](/tmp/trust-r4-MuclSG/hf50.log) | 4 | 5×10 | 5 Heightfield | 2236.3 | 2237.9 | 2238.1 | 2306.4 |

- 2×4、5×10 的三角形数分别为 953922 和 3994002。同为 4 环境时，编译前后增加约 745 和 3169 MiB。5×10 下进入 put_model 前又增加约 366 MiB。源码在两者之间复制 bvh_aabb 并创建 MjData。没有分离各次底层分配。E11 的全图 OOM 未记录具体失败行，不能由缩小试验断定是哪次分配。
- 在临时进程对每个分块写入 0.05 m 分辨率标签，hf50 确认 0 个 Mesh 和 5 个 Heightfield，32 步奖励与观测有限，接触非零。只替换物理表示，Warp 射线网格仍完整。未重试 E11 的全量 Mesh。

## E14 · 2026-12-31 · 默认地图与几何对照

A5000、seed 0、4096 环境、恢复默认粗糙度与域随机化、显式 DelayedPD、24 步、正式调度两轮。沿用 E11 临时路径与材质适配，地面 0.05，Heightfield 额外将 Newton 默认形状 μ 设为 0.05，机器人启动时按标签覆盖。临时进程设置 RSS 超 14 GiB 或系统可用内存低于 8 GiB 时退出的保护，这些不是性能验收阈值。未重新运行原 10×40 全 Mesh。每秒采样一次进程显存，峰值可能漏采。

- [首次 Heightfield 联调](/tmp/trust-r4-MuclSG/hf4096.log) 已通过求解器初始化。临时目录下同名 rsl_rl 文档备份目录影响包解析，rsl_rl.__file__ 为 None，MLPModel 短名查找失败。修正临时脚本的导入路径，确认加载两仓工作树后复测。
- [10×40 Heightfield](/tmp/trust-r4-MuclSG/hf4096b.log) 及[临时脚本](/tmp/trust-r4-MuclSG/hf4096b.py) 对十个分块逐个标记，确认求解器中 10 个 Heightfield、0 个 Mesh。出现 Heightfield 之间不支持相互碰撞的警告，十块均为静态地面，不需要彼此碰撞。仍需实测接缝处的轮地接触。主机进程至训练后峰值 5363.1 MiB，进程显存最大采样值 16880 MiB，PyTorch 峰值 6072119808 字节。
- [10×10 Mesh](/tmp/trust-r4-MuclSG/mesh10.log) 及[临时脚本](/tmp/trust-r4-MuclSG/mesh10.py) 保留 10 个碰撞网格、0 个 Heightfield，主机进程峰值 11930.1 MiB，进程显存最大采样值 11712 MiB，PyTorch 峰值 6025231360 字节。
- 两次均完成两轮，损失有限。机器人几何体摩擦和标签最大绝对差为 0。按 E11 控制步末采样，分别有 1873 和 1908 个环境发生关节超速。两张地图、形状表示和物理轨迹不同，不能据此比较性能、奖励优劣或归因。没有验证长课程。
- 在 10×40 的第 0、5、9 行，各列取车道中心附近 350 个网格单元中心，排除两端各五格。对照原始 Warp 网格向下射线高度和 Newton 高度场按单元对角线两端插值得到的中心高度，所有射线均命中。下表的 0.10 m 用于描述误差分布，不是放行阈值。

| 地形 | 样本数 | 绝对高差超过 0.10 m 的点数 | 最大绝对高差 m |
|---|---:|---:|---:|
| 平地 | 4200 | 0 | 0.0400 |
| 平台 | 12600 | 91 | 0.4250 |
| 沟壑 | 16800 | 599 | 0.5125 |
| 台阶 | 8400 | 82 | 0.1275 |

完整地图/原三角网格的内存风险与 Heightfield 的陡边差异尚未同时解决。上述样本只覆盖中心附近，不含侧壁法向、分块接缝和车轮扫掠。暂不切换默认后端。

## E15 · 2026-12-31 · 原生子地形与轮地接缝

复核 [论文 §3–4](https://arxiv.org/pdf/2612.23745)、[Go2-W 地形参数](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w_config.py#L269-L277)、[采样](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/utils/terrain.py#L301-L310)、[四类调用](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/utils/terrain.py#L471-L529)及[深度几何](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L1961-L2012)。四类均在宏观几何上叠加随机高度，幅值参数抽自 0.02–0.06 m，采样范围正负对称，步长 0.005 m，粗网格间隔 0.075 m。论文未单独报告去除地形粗糙度的消融。源码里的相机与物理共用三角形。上游坡度阈值 1.5，本地转换为 1.0，不能将本地对照称为逐点复刻。

- [几何探针](/tmp/trust-terrain-YUXBEo/geom.log) 用本机 Isaac Lab 3.1 原生 Plane、Box、Gap、PyramidStairs，每块 18×4 m，平台和沟的中心宽 1.5 m，楼梯步宽 0.3 m、中心宽 2.5 m、外边 0.2 m。难度 0、0.5、1，中心线按 1 mm 间隔向下投射，按七个相对高度水平投射到平台前壁、沟内壁、楼梯首级。所测壁面位置最大绝对误差约 0.000001 m。满级平台在 x=8.25–9.75 m，两个 0.9 m 沟区向下未命中，楼梯在 x=0.2、0.5、0.8 m 处升至 0.6 m。不能据此推断接触求解精度。
- [接缝探针](/tmp/trust-terrain-YUXBEo/seam.log) 用一整块 Box、两块首尾相接的同高 Box、一整片平面、两片同高平面，经相同网格导入路径。Go2-W 使用原生 DelayedPD，禁用延迟与随机化，固定姿态起步，轮速从 0 渐增至 8、14、22 rad/s，195 个控制步。12 组四轮均越过 x=7.5 m 的接缝或相应对照位置。逐 5 ms 统计各轮离该线 ±5 cm 内的净力。22 rad/s 下单 Box 和拼接 Box 最大竖向力约 239 和 291 N，低速差异方向不一致。仅做正向直行单次检查，没有分解重复接触点、侧向刮碰或高差接缝，无法证明零冲击。
- [悬空持续驱动](/tmp/trust-terrain-YUXBEo/speed.log) 在初高 1.2 m、零扰动、启用延迟的四行施加 ±60 与 ±30.1 rad/s 恒定目标。12 个控制步无接触，末步速度幅值约 60.01 和 30.10 rad/s。仅改变请求的目标，未修改动作配置。建议对轮目标做额定限幅，继续保留实际超速记录。阈值与持续时长尚未约定。

## E16 · 2026-12-31 · 匹配位姿的深度对照

[临时脚本](/tmp/trust-terrain-YUXBEo/depth.py)与[结果](/tmp/trust-terrain-YUXBEo/depth.log)。使用 r3la 的 lane、相机射线及 axial_depth。seed 0，四类各取难度 0、5、9，每级五组，距首处几何变化 0.1–2.0 m 取 20 个相机位置，平地使用虚拟参考线。固定相机高度 0.49 m、俯角 10°、同一几何轮廓，106×60 射线，轴向深度裁至 2 m 后取 55×85 输出并还原米。每种表示 1200 帧。局部版本在陡边两侧各 0.2 m 内取消噪声，至 0.4 m 渐增，平地不变。三个版本均使用稠密网格以隔离粗糙度。不同于 E17 的局部几何带。

| 地形 | 平整与全粗糙 MAE cm | 绝对误差 P95 cm | 超过 5 cm 的像素占比 | 局部与全粗糙 MAE cm |
|---|---:|---:|---:|---:|
| 平地 | 1.126 | 5.250 | 5.69% | 0 |
| 平台 | 1.273 | 4.932 | 4.87% | 0.615 |
| 沟壑 | 1.061 | 4.758 | 4.52% | 0.596 |
| 楼梯 | 1.345 | 5.563 | 6.13% | 1.012 |

上述统计包含截断像素。未引入实际行驶的俯仰、打滑或颠簸。只验证输入变化，未训练收敛的 TCF、AE、VTE 或比较实机成功率。深度像素扰动不能同步改变视线遮挡、接触与本体反馈。

## E17 · 2026-12-31 · Newton MJWarp 地图接入与容量

沿用 E14 的本机版本、RTX A5000、seed 0、临时材质及接触路径适配、DelayedPD、相同内存保护。临时脚本均在 /tmp 下。10×40，18×4 m，5 m 边界，四类列数 4/12/16/8，4096 环境、24 步、正式调度 2 轮。按行构造高度采样格供扫描，原始 Warp 射线与碰撞使用同一合并网格。三种路径在 MuJoCo 模型中均为 1 个 Mesh、0 个 Heightfield，两轮损失有限。RSS 为 Linux ru_maxrss 至第二轮更新后的累计峰值，GPU 为 nvidia-smi 每秒一次的进程最大采样值，可能漏采。未比较训练质量、收敛或性能收益。

| 试验 | 三角形数 | 主机峰值 MiB | GPU 采样 MiB | PyTorch 峰值字节 |
|---|---:|---:|---:|---:|
| [原生四类](/tmp/trust-terrain-YUXBEo/nativez.log) | 25048 | 3338.7 | 8406 | 6071570432 |
| [沿用赛道的平整 Box](/tmp/trust-terrain-YUXBEo/corridor.log) | 51896 | 3308.4 | 8112 | 6073043968 |
| [同赛道局部粗糙带](/tmp/trust-terrain-YUXBEo/patch.log) | 1976696 | 5502.8 | 9040 | 6073043968 |

- [原生试验](/tmp/trust-terrain-YUXBEo/nativez.py) 使用 E15 四类配置，TerrainGenerator 按行随机取难度，平移到原坐标，起点距入口 1 m，临时只设一个前方终点。无底沟的扫描未命中值临时取 −1 m。只验证容量与接口，不作为课程通过判据。[初次试验](/tmp/trust-terrain-YUXBEo/native.log) 统一设置地面起始高度为 0，忽略了金字塔中心高台，首轮基座碰撞与倾斜分别累计 154、201 次。保留楼梯平台高度后首轮两项均为 0。后续应检查起点足迹和每轮支撑，不能简单把原生中心原点平移到入口。
- [平整直道](/tmp/trust-terrain-YUXBEo/corridor.py) 复用生成器、当前 lane、难度 i/9、按原序抽样、航点与 lateral，按纵向等高区间生成跨整条车道的 Box，沟有底。用一张合并网格替代行主序三角网格导入，边缘按纵向高度变化识别。400 条中心线各 360 点，采样向网格内偏移 0.1 mm，与设计高度最大差约 0.00000105 m。此结果不含接触求解、侧壁或斜向穿越误差。
- [局部粗糙带](/tmp/trust-terrain-YUXBEo/patch.py) 在每块 x=0.5–2.0 m 的 1.5×4 m 区域用局部高度网格替换平面，四边 0.2 m 淡出，步长 0.05 m，幅值 0.02–0.06 m，无重叠底面。边缘标记排除该带。仅验证构建与短训练，未验证每处过渡的接触。该实验只对带外轮廓检查高差，与 E16 的深度对照方式不同。
- [E11 和 E14](experiments.md) 的全量稠密三角网格曾耗尽主机内存，Heightfield 全图可以运行但有陡边误差。只把高程扰动设为零仍会生成 25825602 个三角形。后续选型需区分几何表示、噪声与训练分布。

## E18 · 2026-12-31 · 同源粗糙面与独立立面

[临时构造器](/tmp/trust-res-CeAU4i/geom.py) 用 seed 0，按原地图顺序调用 lane，保留难度、目标点、横向偏移和粗糙度随机序列。取 240×53 个整数噪声，经双线性插值到 360×80，再按候选网格位置双线性取值，叠加纵向轮廓后量化至 5 mm。每段等高区间长度除以目标步长后取整，至少一格。转折处左右端点共用 x 和噪声，以不同高程连为立面。赛道外沿顶点的噪声归零，按相邻纵向轮廓断点的并集，仅补有高差的侧壁。5 m 外围用四片平面。合并索引后仍有分片边界及 T 形连接，未做布尔并集或全局焊接。

[几何检查](/tmp/trust-res-CeAU4i/geometry.py) 和[输出](/tmp/trust-res-CeAU4i/geometry.log) 覆盖 400 条赛道、3924 个纵向断点。三档局部坐标立面 x 最大误差均小于 0.001 mm，高差相对未量化轮廓的最大误差小于 5 mm。各块外沿满足零噪声条件，410 处横向边界共补 6913 片侧壁。0.075、0.10、0.15 m 均为目标步长，实际纵向间距范围分别约 0.067–0.100、0.088–0.125、0.100–0.200 m，横向为 0.07547、0.10、0.14815 m。

[配对测量](/tmp/trust-res-CeAU4i/paired2.py) 和[输出](/tmp/trust-res-CeAU4i/paired2.log) 取 0、5、9 级，每类每级前四条，合计 48 条。每条在首障碍前 0.1–2 m 取 20 个位姿，平地以 5 m 为参照，y=1.975 m，高 0.49 m，俯角 10°。调用任务 pinhole 与 axial_depth，106×60 射线，轴向截断 2 m、裁剪及双三次缩放到 55×85，恢复米制后逐像素取绝对差。每种网格各 960 帧、4488000 像素。基准为现有 0.05 m 网格含坡度修正。另取同立面 0.05 m 控制组。高度指标按每条 26196 个内部点向下投射。[首次探测](/tmp/trust-res-CeAU4i/paired.log) 靠近独立子块外沿出现非有限高度，未记录具体几何，原因未定。内缩采样并加入漏射计数后均有效，未用这批点证明外沿连续。

| 目标步长 m | 深度 MAE / P95 mm | 超过 5 cm | 平地 / 高台 / 沟 / 楼梯 MAE mm | 对同立面 0.05 m 深度 MAE mm | 对同立面 0.05 m 高度 MAE mm |
| --- | --- | --- | --- | --- | --- |
| 0.05 控制 | 2.17 / 3.03 | 0.51% | 0.14 / 0.82 / 6.18 / 1.53 | 0 | 0 |
| 0.075 | 6.31 / 22.12 | 1.62% | 3.74 / 5.90 / 9.14 / 6.45 | 4.69 | 3.69 |
| 0.10 | 8.15 / 32.45 | 2.44% | 5.85 / 7.57 / 10.66 / 8.51 | 6.71 | 5.98 |
| 0.15 | 11.35 / 47.05 | 4.48% | 9.30 / 11.28 / 12.66 / 12.17 | 10.13 | 9.14 |

立面以 lane 索引 i×0.05 m 为设计真值。按未叠加噪声的高差中点，从低侧 7 cm 处水平投射，每立面 31 条。高差 ≥0.10 m 时三档各 10292 条在 0.1 mm 内命中。低于 0.10 m 时三档分别 1816、1842、1970 / 2356 在该范围内，79、80、108 条在 14 cm 内无命中。粗糙面可遮挡或使固定射线越过低立面，此指标不等于立面缺失率。

独立核对相同子块的旧网格顶点。高差至少 0.10 m 的下降沿 12284 对中 12184 对位于设计位置前 50 mm，另 100 对为斜面。上升沿 12284 对中 12133 对位于设计位置，151 对为斜面。旧网格的坡度修正会改变沟宽，候选方案将边缘固定到设计位置。即使保持 0.05 m 采样，沟的平均深度差仍有 6.18 mm。以上静态深度样本未覆盖运动模糊、相机姿态漂移、视觉信任判定或训练通过率。

为检验 2 m 截断对全图均值的影响，[另取原网格输出深度在 0.01–1.98 m 内的像素](/tmp/trust-res-CeAU4i/roi.log)，约占 52.01%。三档 MAE 为 11.28、14.73、20.77 mm，P95 为 33.49、46.71、65.12 mm。此掩码仅用于分析，未改变观测处理。

## E19 · 2026-12-31 · 10×40 全图单网格容量

[临时测试入口](/tmp/trust-res-CeAU4i/series.py) 每档独立进程，顺序 0.15、0.10、0.075 m。[全图接入](/tmp/trust-res-CeAU4i/full.py) 沿用 E17 的软硬件、Newton MJWarp、接触路径与材质适配。RTX A5000 24 GiB、31 GiB 主机，seed 0，4096 环境，正式调度前两轮，每轮 24 步，保留 DelayedPD。每 50 ms 检查一次，若本进程 RSS 超过 17500 MiB 或系统可用内存不足 5500 MiB 则停止该临时进程。三组均未触发。未重跑 E11 已耗尽内存的稠密网格。

| 步长 m | 三角形数 | 主机峰值 MiB | GPU 最高采样 MiB | 启动至训练前 s | 两轮训练 s |
| --- | ---: | ---: | ---: | ---: | ---: |
| [0.075](/tmp/trust-res-CeAU4i/s0.075.log) | 10608322 | 14181.3 | 13168 | 178.17 | 20.52 |
| [0.10](/tmp/trust-res-CeAU4i/s0.1.log) | 6095674 | 9792.6 | 11024 | 103.89 | 24.82 |
| [0.15](/tmp/trust-res-CeAU4i/s0.15.log) | 2816434 | 6322.0 | 9456 | 51.71 | 25.52 |

全部为 1 个地形碰撞 Mesh、0 个 Heightfield。碰撞和 Warp 相机使用相同三角形，但各有数据结构。特权扫描以 5 cm 间距向同一网格投射，向内偏移 0.1 mm，3800×3400 个采样点均未记录漏射。边缘标记只来自原轮廓断点。主机峰值取学习结束前的进程 ru_maxrss，最高值均在求解器初始化期间出现。GPU 为 nvidia-smi 每秒采样，可能低估瞬时峰值。三档 PyTorch 峰值均为 6072667136 字节，两轮所有损失有限。单次、无专门预热，耗时仅供容量诊断，未据此判断吞吐量或训练收敛。

三档执行期间检测到环境配置及包导出文件有并行改动。0.15 m 首轮加载时间早于环境配置文件时间戳，另外两组晚于该时间。以 E20 的临时副本[复测 0.15 m](/tmp/trust-res-CeAU4i/s15check.log)，两轮损失有限，RSS 峰值 6322.8 MiB，显存最高采样 9456 MiB。容量结论一致，未要求逐步轨迹相同。

## E20 · 2026-12-31 · 轮地接触

运行期间工作树有独立编辑。[第一次轮地检查](/tmp/trust-res-CeAU4i/drive.log) 在载入尚未写完的 mdp/__init__.pyi 时发生 SyntaxError。用 /tmp 下的源文件副本和 HEAD 中的包初始化文件隔离导入，未覆盖工作树。[复测脚本](/tmp/trust-res-CeAU4i/drive2.py) 与[测量结果](/tmp/trust-res-CeAU4i/drive2.log) 使用 240 个环境。8 个粗糙样本 × 平地或单个 4 cm 上台阶 × 5 种几何 × 8、14、22 rad/s 三档目标轮速。固定腿部命令，关闭延迟和域随机化，前 0.5 s 落地，随后 0.5 s 提速，按 5 ms 采样，统计 1.0–3.9 s。每格汇总 24 条轨迹，接触比例以单轮世界系竖直力大于 1 N 计。该诊断专门测接触，未使用学习策略。

| 网格 | 平地接触比例 | 平地竖直力 P95 N | 台阶接触比例 | 台阶竖直力 P95 N | 台阶基座竖直速度 RMS m/s | 终点四轮均超过台阶 6 cm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| r3la 0.05 m | 47.85% | 113.96 | 44.72% | 116.49 | 0.107 | 4/24 |
| 同立面 0.05 m | 47.79% | 113.09 | 46.30% | 122.40 | 0.110 | 6/24 |
| 0.075 m | 50.83% | 111.14 | 48.98% | 115.36 | 0.127 | 6/24 |
| 0.10 m | 53.88% | 102.08 | 49.53% | 111.13 | 0.130 | 7/24 |
| 0.15 m | 58.99% | 89.73 | 55.15% | 98.53 | 0.156 | 13/24 |

即使平地，三档在相同时间内四轮通过对应位置的数量也有 10、11、16 条。台阶统计混入行进速度及未到达的样本，不能当作成功率。粗化后接触比例增加，竖直力 P95 降低，同时基座竖直速度 RMS 增大。尚未验证斜向跨车道接缝、所有障碍或闭环稳定性。

## E21 · 2026-12-31 · 四类地形截图

[总览](evidence/resolution/overview.jpg) · [平地](evidence/resolution/flat.jpg) · [高台](evidence/resolution/platform.jpg) · [沟壑](evidence/resolution/gap.jpg) · [楼梯](evidence/resolution/stairs.jpg)

- 首列由 [TrustLoco 官方函数](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/utils/terrain.py#L471-L529) 和 [Go2-W 参数](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w_config.py#L255-L347) 生成。调用 make_terrain、四个 parkour 函数、add_roughness、convert_heightfield_to_trimesh，坡度阈值 1.5，seed 0，分别选择 0.001、0.101、0.401、0.801。[本地适配](/tmp/trust-res-CeAU4i/official_run.py) 使用数组代替未安装的 Isaac Gym SubTerrain，按官方参数以均匀整数抽样、双线性插值及取整实现随机粗糙度。[四类输出](/tmp/trust-res-CeAU4i/original.log) 的地形编号为 17、18、19、21。未验证与 Isaac Gym 原运行时逐点一致。
- 后三列取 E18 第 5 行难度索引的第 0、1、2、3 列。用 [Warp 射线](/tmp/trust-res-CeAU4i/visual.py) 渲染单个子块，统一正交视角、光照、比例和逐面法线，橙框示意局部中心。无相邻车道、机器人或界面。相机在各自首障碍前 1 m，平地取 x=4 m，采用相同 r3la 深度处理，颜色范围 0–2 m。12 张候选深度数组与 E18 对应帧逐像素最大绝对差为 0。原版与候选的轮廓和粗糙度样本不同，首列只用于对照布局。
- 官方高台与楼梯保留横向边界，沟壑含窄桥和侧坑。当前 lane 是一维纵向剖面，测试网格把障碍铺满 4 m，深度中会缺失相应侧缘。三档实验说明全覆盖粗糙单网格可承载当前赛道。若以官方赛道为目标，需要另外验证横向几何、接缝与训练分布。

## E22 · 2026-12-31 · 横向通道、延迟导出与双后端

[官方与本次三维及深度对照](evidence/lateral.jpg) 选用 5/9 难度，同一取景方式和 0–2 m 色标。左侧沿用 E21 的官方函数与本地粗糙度接口，右侧由当前 ParkourMap 生成 1×4 地图，取实际子块三角形渲染。高台侧壁、沟间窄桥和楼梯外侧已进入相机视野。纵向障碍间距、噪声、位姿序列仍有差异，不能把 E18 的配对误差直接用于新布局。

- 按用户的 lazy_export() 补全 .pyi。Go2-W 和共享环境统一引用任务 mdp，保留原生项回退。首次解析直接访问 RoughPhysicsCfg 类属性失败，改为取实例上的 newton_mjwarp 预设。原测试导入顶层 PolicyCfg、VelocityCfg 失败，改为访问用户已嵌套的 ObservationsCfg。原生动作的 class_type 是延迟解析字符串，改为验证配置类型。上述问题均已复测。
- [四环境检查](/tmp/trust-impl-sZKzzn/small.py) 各后端独立进程，seed 0，前 24 个控制步零动作，后 24 步随机小动作，第 31 步第一行触发超时。[Newton](/tmp/trust-impl-sZKzzn/newton.log) 和 [OVPhysX](/tmp/trust-impl-sZKzzn/ovphysx.log) 均识别 17 个刚体及四轮，轮接触力存在，非重置行的历史 0、4 帧与当前及上一个控制步末的力一致。观测和奖励有限。本体 605、扫描 176、速度 3、特权 41、深度 55×85。Newton 地面 μ=0.05，每台机器人各形状参数等于对应标签。
- 无噪声时按 x、y 两个方向检查平面法线、独立立面、单元间高差及边缘掩码。全图导入对 3800×3400 个采样点作有限性检查。未证明所有斜向接缝的接触连续性。
- [全图启动](/tmp/trust-impl-sZKzzn/run.py) 使用 r3la 的 make_runner 和工作树 rsl_rl，Isaac Lab 3.1.0、Newton 1.9.0rc1、MJWarp 4.1.0、RTX A5000 24 GiB、主机 31 GiB，seed 0，OMP/MKL 各 2 线程。临时监护在 RSS 超过 20000 MiB 或系统可用内存低于 3900 MiB 时终止该进程，未触发。以上只用作本机试验保护。
- [正式调度日志](/tmp/trust-impl-sZKzzn/full.log) 显示 10×40、4096 环境、24 步、1 个地形碰撞 Mesh、0 个 Heightfield，5499152 个 USD 顶点、10759706 个三角形。critic 输入 825。进程启动至进入训练约 160.1 s，求解器初始化前后 RSS 峰值由 7767.2 升至 14602.8 MiB。nvidia-smi 每 0.5 s 采样本进程最高 13540 MiB，可能漏掉瞬时峰值，PyTorch 峰值 6072568832 字节。两轮常规训练分别耗时 5.13、6.03 s，后续 5 轮计时。7 轮损失均有限。单独接续 24 步零动作，以额定值加 0.01 rad/s 为诊断阈值，最长连续超限为一个控制采样点。未覆盖所有加载条件或积分子步。
- 日志包含 USD 关节未提供刚度阻尼、显示透明度采用首值、Newton 质心姿态与显式 PD 路径提示。任务由 DelayedPD 提供目标及增益，透明度不参与碰撞网格射线。后续版本需复查接口，短测不代表长期训练或论文结果。

## E23 · 2026-12-31 · PPO 每轮耗时和 Warp 可行性

[逐轮损失与分段数据](evidence/newton-profile.json) 包含七轮日志、后五轮各段设备与主机时间和单独跟踪的主要内核。迭代编号从 0 起算，嵌套路径表示含子项的区间。[计时脚本](/tmp/trust-impl-sZKzzn/profile_parts.py) 在 E22 的同一进程中，前两轮不做分段插桩，第 3–7 轮使用临时 Python 包装、CUDA Event 和轮末同步。未改变算法、精度、批量与学习调度。下列每轮墙钟取 OnPolicyRunner 日志，不含场景初始化、保存和回调。子阶段取 CUDA 事件区间。Torch 和 Warp 流不同，事件区间可能包含等待及空闲，不能等同于独占内核时间。单种子短窗口只说明当前阶段的耗时构成。

| 轮次 | 采样 s | 学习 s | 合计 s | 新深度帧 | 8 帧窗口 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [3](/tmp/trust-impl-sZKzzn/iter2.json) | 3.227 | 1.353 | 4.58 | 5 | 0 |
| [4](/tmp/trust-impl-sZKzzn/iter3.json) | 3.287 | 2.514 | 5.80 | 5 | 1 |
| [5](/tmp/trust-impl-sZKzzn/iter4.json) | 3.315 | 2.361 | 5.68 | 4 | 1 |
| [6](/tmp/trust-impl-sZKzzn/iter5.json) | 3.269 | 1.359 | 4.63 | 5 | 0 |
| [7](/tmp/trust-impl-sZKzzn/iter6.json) | 3.391 | 2.524 | 5.92 | 5 | 1 |
| 均值 | 3.298 | 2.022 | 5.320 | 4.8 | 0.6 |

| 分段 | 平均每轮 ms | 说明 |
| --- | ---: | --- |
| 环境 step | 3130 | 包含 96 次物理步进、重置、传感器和管理器 |
| 其中物理步进 | 2404 | 每步 5 ms 仿真时间，内部两个求解器子步 |
| 其中深度 | 525 | 批量光线投射、轴向换算、截断及双三次缩放 |
| 其中其他观测 | 30 | 扫描约 12，本体约 15 |
| 其中命令、奖励、终止 | 28 | 约 12、13、4，分项有舍入 |
| 其中重置 | 95 | 受当轮终止数量影响 |
| 策略采样 | 146 | 视觉融合 98，其中视觉编码约 82，注意力约 1.5 |
| PPO 主更新 | 295 | 20 个小批，取批 11，actor 47，critic 58，反向 135，优化器 22 |
| 深度自编码器 | 912 | 前向 317，反向 584，优化器约 4 |
| 时序融合蒸馏 | 700 | 仅完整窗口触发，每次约 1167，其中反向约 708 |
| 其余更新 | 114 | 速度、本体历史监督及其他统计，按总更新时间减去前三项 |

**物理热点。** 训练后用 5 个零动作控制步做[单独 GPU 跟踪](/tmp/trust-impl-sZKzzn/kernels.json)。20 次 CUDA Graph 回放。CUDA 活动时间之和约 724 ms，mesh_triangle_contacts_to_reducer_kernel 约 434 ms，三角形重叠查询约 76 ms，深度 raycast_mesh_kernel 约 73 ms。前两项占 CUDA 活动和约 70.5%。另在临时进程停用回放，预热 2 步后测 5 步，[分段](/tmp/trust-impl-sZKzzn/eager_loop.json) 为碰撞约 568 ms、求解子步约 216 ms、传感器更新约 2.6 ms。与[图回放](/tmp/trust-impl-sZKzzn/graph_loop.json) 的执行条件及状态不同，只用于定位，不能推算优化收益。

**同步与拷贝。** 额外跟踪的 5 步内，CPU 侧 cudaStreamSynchronize 共约 636 ms，与 nonzero 等待高度重叠，主机到设备及反向显式拷贝合计约 0.086 ms。采样 5 轮中环境重置索引的 nonzero 平均每轮占用主机约 2.33 s，设备事件约 4.5 ms。AE 的 item() 主机时间约 854 ms，其间有异步前向及反向在执行。不能将这些等待再加到设备耗时上，也不能把它们全算成删除同步可节省的时间。未发现大批跨主机数据搬运主导迭代的证据。

**判断。** 首先核对 Newton 碰撞候选、三角形接触归约和地形细节之间的关系。物理及深度射线已使用 Warp，物理图也已启用。普通观测、命令、奖励和终止合计约 58 ms，占全轮约 1.1%，即便这一部分耗时减半也只影响约 0.55% 的整轮时间。自定义 Warp 融合可能减少小算子调度，但不消除三角形接触工作量。深度后处理存在融合空间，需验证插值和遮挡边缘。视觉更新占学习阶段约 80%，应分别研究 CNN 前反向、时序批量及同步。完整训练步存在异步重置、视觉时钟和跨轮缓存，直接捕获整轮的收益与兼容性尚未验证。未实施上述优化。

## E24 · 2026-12-31 · 对照、回放和检查

- [OVPhysX 全图日志](/tmp/trust-impl-sZKzzn/ov-full.log) 与[更新记录](/tmp/trust-impl-sZKzzn/ov-full/updates.jsonl) 使用训练脚本 `--physics ovphysx`、seed 0、4096 环境、同一 10×40 单网格，完成两轮且损失有限。主机 RSS 峰值 9347.8 MiB，未发现 BV4、三角网格构建或容量溢出错误。未按吞吐量基准对比两后端。
- [Newton 短调度](/tmp/trust-impl-sZKzzn/smoke/updates.jsonl) 运行 0–3 轮，加载 model_3.pt [续训](/tmp/trust-impl-sZKzzn/resume/updates.jsonl) 得到 4–7 轮，损失均有限。单层 [held 采集](/tmp/trust-impl-sZKzzn/samples/held-2-5.pt) 为沟壑 5 级、seed 123，累计 16 个回合，100×55×85 深度均有限，physics 字段为 newton_mjwarp。短调度模型在 [GD 楼梯评估](/tmp/trust-impl-sZKzzn/eval/summary.json) 的两条轨迹均于 62.02 s 超时，只确认回放、轨迹和结算路径。
- [r3la 测试](/tmp/trust-impl-sZKzzn/all.log) 23 项通过。[rsl_rl 测试](/tmp/trust-impl-sZKzzn/rltest.log) 312 项通过、1 项跳过。后者原 shell 在 pytest 输出完成后向只读的 status 变量赋值失败，测试数量取自 pytest 结尾。未修改 rsl_rl 算法。
- 在两仓工作树的独立副本执行 pre-commit，避免自动修复改写其他工作。[r3la 专检](/tmp/trust-impl-sZKzzn/r3la-doc.log)、[rsl_rl 专检](/tmp/trust-impl-sZKzzn/rsl_rl-doc.log)、[rsl_rl 全仓](/tmp/trust-impl-sZKzzn/rsl_rl-all.log) 通过。[r3la 全仓](/tmp/trust-impl-sZKzzn/r3la-all.log) 的 ruff check、ruff format、check yaml、end-of-file-fixer、codespell 仍失败。涉及 velocity、历史资料、配置等。与修订 3 基线对比只有 Ruff 未改动文件数变化，未自动改写任务外文件。议题保持开放。

## E25 · 2026-12-31 · 主目录切换与短训练

在 `/home/sevnce-mr/r3la` 执行以下命令。日志中的模块路径均来自两个主目录，提交分别为 r3la `5bac584` 和 rsl_rl `7aad4cc`，唯一 rsl_rl 提供包为 `rsl-rl-lib` 6.1.0。

```sh
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 .venv/bin/python -u scripts/trustloco/train.py /tmp/trust-handoff-AOQc3u/smoke --device cuda:0 --smoke
```

Newton MJWarp 在 RTX A5000 上完成 4 环境 × 24 步 × 4 轮，退出码 0。逐行读取 `updates.jsonl`，第 0 至 3 轮的全部 26 个损失值均有限，生成 `model_3.pt`。该测试只验证短调度和本地导入。重跑时需更换输出目录。临时日志在 `/tmp/trust-handoff-AOQc3u/smoke.log`，不随仓库分发。

切换后，原先未跟踪的三个议题目录中文件的 SHA-256 均一致，本地远程跟踪引用未变。rsl_rl 的 dev 分支忽略 `graphify-out/`，切换后两处已有输出目录显示为未跟踪，均保留在原处。

在临时副本复核本次改动，两仓专项检查和 rsl_rl 的 `pre-commit run --all-files` 通过。r3la 全仓的 Ruff 检查、Ruff 格式化、YAML、文件结尾及拼写仍失败，与上次全仓检查日志按行排序后比较一致。检查工具的自动修改仅留在临时副本。日志位于 `/tmp/trust-handoff-AOQc3u/{r3la,rsl_rl}-all.log`。

## E26 · 2026-12-31 · 子地形拆分前后的一致性

重构前从 r3la `6402db7` 的 `mdp.terrain.ParkourMap` 取样。重构后改为 `terrains.ParkourMap`。两次均在主目录使用同一 Python 环境，在 CPU 上逐组构造网格。临时脚本和两份摘要位于 `/tmp/trust-viz-p09yQEP9/{geometry.py,expected,actual}`。

- seed 0，默认 10×40 与 1×4 短训练地图。
- seed 123，3×7、固定等级 7，无边框，无粗糙度。
- seed 42，四种类别分别生成 1×1、固定等级 9 的 18×4 m 常规赛道和 33×4 m 渐进赛道，共 8 组。

对顶点、三角面、原点、类别、航点、横向偏移、航点数和边缘掩码分别比较数据类型、形状和连续字节的 SHA-256。11 组共 88 个数组全部匹配。默认全图为单个网格，5,499,152 个顶点和 10,759,706 个三角面。顶点摘要为 `d0d700f52c0c522bc5246e27f853824c0e846efa0fcbc3a96741d47ddf643769`，面摘要为 `6669c1dd7eb6f8193435b09c0555e56181e5a659a2ad7c2be7f8c241f84857e2`。这些结果针对所列输入，不断言不同运行的 PPO 轨迹完全相同。

渐进测试改用网格射线高度。首次测试高台采样为 0.80000114 m，超出原先检查解析轮廓所用的默认容差。保留网格最高点为 0.8 m 的断言，射线结果单独采用 0.00001 m 绝对容差。重跑 `tests/trustloco` 和 `tests/test_registration.py`，共 24 项通过，包含两种物理后端和启动参数。

## E27 · 2026-12-31 · 原生启动器、Viser 和 PPO

在 r3la 主目录使用 RTX A5000、Newton MJWarp、CUDA 0，OMP 和 MKL 各 2 线程。临时日志目录为 `/tmp/trust-viz-p09yQEP9/`。三条脚本的帮助均列出 `--visualizer` 和 `--viz`。

- 短训练 `--smoke` 使用 4 个环境，每轮 24 步，共 4 轮。重构前开启 Viser、重构后开启 Viser、重构后省略可视化参数共三次，每次 26 个损失值均有限并生成 `model_3.pt`。默认配置记录 `visualizer=null`，未启动网页。
- 第一次探测只连接 WebSocket，收到初始化包后随训练结束关闭。补发客户端相机消息后，重构后的短训练实测回环监听、首页 HTTP 200、协议 `viser-v1.1.1`、12 条批量网格消息、连续场景更新和训练曲线。见 `post.probe`。退出日志确认服务关闭。
- 使用无可视化短训练的检查点，以 `--kind 3 --seed 45 --num-envs 2 --method bypass --episodes 1 --viz viser` 回放，生成协议、回合和摘要。首回合 62.02 s 超时。仅验证脚本与服务，未评估正式策略通过率。
- 默认规模运行 `uv run --extra viser python scripts/trustloco/train.py <新目录> --device cuda:0 --viz viser --iterations 2`。10×40，4096 环境，每轮 24 步，输出 `model_1.pt`，退出码 0。两轮分别 7.11 s、6.01 s，6 项和 7 项损失全部有限。见 `full.log` 和 `full/updates.jsonl`。服务启动前约 3 分钟，包括场景创建 13.29 s 和仿真启动 160.97 s。系统可用内存保护未触发。监护脚本的 RSS 汇总遗漏了实际训练进程，不能用于估算进程内存峰值。
- 全图本地客户端取得 HTTP 200，确认监听 `127.0.0.1:8080`。首个含批量网格的 WebSocket 消息 522,460,884 字节，连续场景更新消息示例 3,555,720 字节，另有训练曲线。见 `full.probe`。客户端读取了 10 个消息包后断开，未持续观测到训练结束，也未测浏览器实际渲染帧率。
- `collect.py` 复用无可视化短训练检查点，开启 Viser，沟壑等级 3，seed 202，8 个环境。8 回合后输出 `held/held-2-3.pt`，重读确认 100 张 55×85 深度图均有限，附 100 条采样索引。
- 两仓在隔离副本运行变更检查和 `pre-commit run --all-files`。首次变更检查发现奖励文件导入顺序，调整后变更检查通过。rsl_rl 全仓通过。r3la 的 Ruff 检查、Ruff 格式化、YAML、文件结尾及拼写仍未通过。按行排序并消除格式化文件数差异后，与清理前全仓日志一致。无关文件的自动修改仅留在临时副本。

## E28 · 2026-12-31 · 原生训练、检查点和视频

使用 r3la 主目录、Isaac Lab `618b1d313`、本地 rsl_rl 6.1.0、RTX A5000、CUDA 0，OMP 和 MKL 各 2 线程。临时日志根目录为 `/tmp/trust-native-l46aeJx9`，各组输出位于 `nat/<组名>/`。命令见[运行指南](runbook.md)。以下五组统一使用 4 环境、1×4 地图、每轮 24 步和 0、2、3 的课程覆盖。未传 `--rl_library`，由任务自动选择 RSL-RL。

| 组名 | 输入 | 更新轮次 | 检查结果 |
|---|---|---|---|
| base | Newton，seed 17，无可视化 | 0–3 | 26 项损失均有限，策略优化器步数 80，保存 model_3.pt |
| resume | base 的 model_3.pt，seed 17，Viser | 4–5 | 13 项损失均有限，步数 120，保存 model_5.pt，completed=6 |
| previous | 修订 13 的 headless/model_3.pt，seed 0，显式关闭优化器恢复 | 4–5 | 13 项损失均有限，策略优化器从头累计 40 步 |
| video | MLP 融合，seed 5，原生 video，长度 12、间隔 100 | 0–1 | 13 项损失均有限。用 imageio-ffmpeg 解码 videos/train/clip_0000.mp4，1920×1080 共 12 帧，首尾不同 |
| ov | OVPhysX，seed 3 | 0–1 | 13 项损失均有限，配置记录 OvPhysxManager |

- 五组均读取原生清单、保存配置、检查点及逐轮记录。TensorBoard 各有 71 个标量标签，Trust/students 步号与 JSONL 一致。包含四类地形等级、退出计数、吞吐和 CUDA 峰值。环境与地形记录了选定的 seed。默认调度和 MLP 配置通过解析测试。旧检查点来自 `/tmp/trust-viz-p09yQEP9/headless/model_3.pt`。
- 续训的回环地址返回 HTTP 200，本机客户端收到批量网格、连续位姿和曲线，服务退出后关闭。协议记录在 `resume.probe`。未测浏览器帧率。
- 用 resume 的 TCF 检查点完成 8 个沟壑回合的 held 采集，重读 100 张 55×85 深度图，全部有限。用 video 的 MLP 检查点开启 Viser，逐级楼梯回放识别出 MLP 并记录超时，未验证通关能力。
- 检查了本地算法对分布式与混合精度的显式拒绝。未启用多卡，也未向外部日志服务发送数据。

## E29 · 2026-12-31 · 默认规模原生训练

使用运行指南的 Viser 命令，仅将训练限制为 `--max_iterations 2`，指定独立临时实验目录与运行名。OMP 和 MKL 各 2 线程，未覆盖地形、环境数、种子、学习参数或调度。临时目录同 E28，见 `full.log`、`watch.log` 和 `nat/full/`。

- 两份原生 YAML 与检查点确认 Newton MJWarp、10×40、seed 0、4096 环境、24 步、TCF、3000/5000/7000 调度及 11×55 窗口。Viser 在本机启动并正常关闭。仿真启动阶段 158.18 s，两轮迭代 6.27 s、6.30 s。按进程组每 0.5 s 采样的 RSS 合计峰值 14431.25 MiB，包含 uv 与 Python，共享页可能重复计数。
- 退出码 0，JSONL 轮次 0 和 1 共 13 项损失有限。TensorBoard 读回 75 个标量标签。重读 `model_1.pt` 确认 iter=1、completed=2，遮挡分组长度 4096。只验证启动和更新，未跑完整 50000 轮。
- `tests/test_registration.py` 和 `tests/trustloco` 共 26 项通过，包含配置解析、种子继承及错误计数拒绝。两仓变更检查通过，rsl_rl 全仓通过。隔离副本运行 `pre-commit run --all-files` 时 r3la 的 Ruff 检查、格式化、YAML、文件结尾和拼写仍失败，排除格式化文件总数并排序后与变更前记录一致，未改任务外文件。

## Go2W 训练性能

**N1 已终止。** 下面保留性能专项的独立编号和历史判断。参见[终止决定](decisions.md#11-终止-n1)、[专项确认](requirements.md#go2w-训练性能)和[测量摘要](evidence/n1-evidence.json)。

### 性能 E1

2026-12-31 复算[历史 E22–E23](experiments.md#e23--2026-12-31--ppo-每轮耗时和-warp-可行性)的[原始数据](evidence/newton-profile.json)。RTX A5000，Newton MJWarp，4096 环境，10×40 地图，24 步，seed 0。旧入口第 3–7 轮的采样与学习墙钟之和均值 5.320 秒。分段 CUDA 事件均值如下，含等待，嵌套项不可相加。

| 分段 | 毫秒/轮 | 占整轮约 |
| --- | ---: | ---: |
| 物理步进 96 次 | 2404.00 | 45.2% |
| 深度观测 | 524.58 | 9.9% |
| 深度自编码器 | 911.93 | 17.1% |
| 时序蒸馏 | 700.47 | 13.2% |
| PPO 主更新 | 294.84 | 5.5% |

同次训练结束后另取 5 个零动作控制步，CUDA 活动合计 723.78 ms。三角形接触生成及写入归约器 434.20 ms，重叠查询 76.17 ms，深度射线 73.02 ms。该样本不能按比例代入正常训练。环境 nonzero 和自编码器 item 的主机等待分别约 2329、854 ms/轮，与 GPU 计算重叠。

当前 r3la 已迁移原生入口并重构地形，rsl_rl 从 7aad4cc 到 07c439b 的算法目录未变。以上结果用于定位热点，不能替代当前入口的对照基线。

### 性能 E2

2026-12-31 当前原生入口无可视化基线。r3la 19885f8，rsl_rl 07c439b，Isaac Lab 618b1d313，单卡 RTX A5000。未修改业务代码、训练配置文件或增加插桩。实验命令如下。

```sh
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
  .venv/bin/isaaclab train --task R3la-TrustLoco-Go2W --device cuda:0 --viz none \
  --max_iterations 20 --seed 0 --experiment_name /tmp/trustloco-profile-fDqZysuX --run_timestamp baseline
```

核对[环境配置](/tmp/trustloco-profile-fDqZysuX/baseline/params/env.yaml)和[算法配置](/tmp/trustloco-profile-fDqZysuX/baseline/params/agent.yaml)。Newton MJWarp、物理 CUDA Graph、4096 环境、10×40 地图、每轮 24 步、TCF、课程 3000/5000/7000、混合精度关闭。原生入口允许矩阵乘法和 cuDNN 使用 TF32，基准对照须保持该设置。

[原生日志](/tmp/trustloco-profile-fDqZysuX/native.log)给出采样与学习时间。[逐轮记录](/tmp/trustloco-profile-fDqZysuX/baseline/updates.jsonl)的 Training/control_steps_per_s 用于按 98304 除以吞吐还原相邻回调起点之间的墙钟间隔。按预定窗口排除索引 0–4，测量 5–19。此窗口包含常规日志开销，不含启动、首轮与末轮保存，也未跨过第 100 轮保存。仅覆盖教师阶段，外推仅用于估算与目标的差距。

运行正常退出，训练器报告 20 轮共 102.12 s，另有场景创建 10.58 s、仿真启动 143.42 s。20 条记录的 132 个损失值与全部统计均有限，已生成 model_19.pt。未测梯度等价性。[显存采样](/tmp/trustloco-profile-fDqZysuX/memory.csv)从初始化期间开始，约每 0.52 秒一次，共 442 条，进程最高观测值 13542 MiB，可能漏掉瞬时峰值。PyTorch 分配峰值为 6072568832 字节，口径小于进程显存。

| 索引 | 采样 s/轮 | 学习 s/轮 | 墙钟 s/轮 | 新帧数 | 蒸馏窗口数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 5–9 | 3.1404 | 1.8590 | 5.1133 | 24 | 3 |
| 10–14 | 3.0670 | 1.8762 | 4.9521 | 24 | 3 |
| 15–19 | 2.8670 | 1.8760 | 4.7521 | 24 | 3 |
| 5–19 | 3.0248 | 1.8704 | 4.9392 | 72 | 9 |

索引 6 的回调间隔比采样与学习合计多约 0.534 秒，未确定原因，未剔除。整个窗口平均差额约 0.044 秒/轮。只比较同样有 5 个新帧的轮次，有蒸馏与无蒸馏各 6 轮，学习均值 2.3605 与 1.2193 秒，相差 1.1412 秒，与 E1 的单窗口耗时接近。未控制接触状态，不能视为单变量实验。

实测 19903 个环境控制步/秒，对应短窗口外推 68.6 小时。目标至少 56889 步/秒。暂无用户所述超 72 小时长训的逐轮记录。当前短测各组采样时间已有变化，无法据此外推学生接管和遮挡阶段的实际耗时。

### 性能 E3

> 2026-12-31 已按修订 3 清理 E3 至 E8 的临时文件。下文仅保留历史命令和测量结论，N1 数据见[测量摘要](evidence/n1-evidence.json)。

2026-12-31 第一阶段。用户同意在修订 1 范围内重点分析 Newton 三角形碰撞和视觉网络，暂不实施修改。用临时诊断脚本在原生训练进程中包装调用，使用策略实际采样的动作。没有切换物理后端、关闭 CUDA Graph 或改动训练算法。对照 E2 的环境和算法 YAML，差异只有输出路径、实验目录和运行总轮数。软件版本及仓库提交同 E2，PyTorch 2.11.0+cu130，RTX A5000，矩阵与 cuDNN 的 TF32 许可和 cuDNN benchmark 均开启。

```sh
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 .venv/bin/python -B -u /tmp/tl-phase1-Swmbt4Oo/measure.py
```

训练日志 · 逐轮统计 · 环境参数 · 学习参数。临时文件随系统清理可能失效。

- 索引 0–4 预热。5–19 用 CUDA Event 记录调用区间，轮末同步，与 E2 相同的窗口覆盖 3 个完整视觉周期。事件包含跨流等待及队列空闲，按不重叠的父级分段报告。重复或嵌套区间不累加。
- 20–25 单独诊断。20、22、24 的第 6–10 个控制步追踪 GPU 内核。21、23、25 按每轮 9 个物理步读回真实碰撞快照。21、23 各跟踪首批新帧的全部 8 个 AE 微批及一个时序窗口的前 3 个优化器步。算子分析使用 PyTorch Profiler，按输入形状分组，GPU 核函数活动之和与墙钟口径不同。
- 快照包含模型形状、三角形对、归约器缓冲、导出接触、环境地形类型、等级与回合年龄。按碰撞发生时的状态统计。单轮 24 步无法代表长程步态或高难度通关。目前未找到本任务已训练至学生接管或遮挡阶段的可用本地检查点。

#### 分段结果

26 轮正常退出，生成 model_25.pt，171 个损失值和各轮统计均有限。复核脚本读取回调间隔，测量窗口 15 轮共 74.038 秒，均值 4.936 秒，E2 为 4.939 秒。PyTorch 分配峰值 6072568832 字节。GPU 进程采样从启动后段开始，约每秒一次，最高观测值 13216 MiB，不与 E2 的不同采样间隔做优化比较。

| 分段 | CUDA Event 均值 ms/轮 | 占回调间隔约 |
| --- | ---: | ---: |
| 物理步进 | 2096.35 | 42.5% |
| 深度观测 | 594.56 | 12.0% |
| 其余环境 | 199.22 | 4.0% |
| 动作采样 | 133.15 | 2.7% |
| AE 更新 | 893.17 | 18.1% |
| TCF 更新 | 692.80 | 14.0% |
| PPO 主更新 | 189.38 | 3.8% |
| 其余更新 | 98.83 | 2.0% |

来源为分段汇总脚本读取 time5.json 至 time19.json。其余环境和其余更新按父区间减子区间计算。上述区域以外的时间约 38 ms/轮。96 次物理步进的合计均值在三个连续 5 轮窗口分别为 2339、2064、1885 ms，存在明显变化。基于同窗口的 72 批新深度帧和 9 个完整时序窗口，AE 每批约 186 ms，TCF 每窗口约 1155 ms。

异常记录见 time19.json。索引 19 的标准输出与 TensorBoard 均报学习约 1.164 秒，事件记录更新 2.197 秒，回调间隔 5.062 秒，采样 2.851 秒。原因未确定。保留该轮，整轮取单调时钟回调间隔，各分项统一取 CUDA 事件。未把相差的时间归到任何优化项。

#### Newton 碰撞

第 20 轮索引、索引 22、索引 24每段各 5 个真实控制步，包含 20 个物理步与一次新深度观测。三段内核活动平均合计 521.90 ms，三角形接触生成与写入 240.50 ms，重叠查询 52.33 ms，缓冲归约 5.94 ms，导出 8.82 ms，深度射线 88.23 ms。前两项占环境追踪活动的 56.1%，不能当作整轮占比。单独加速归约和导出能影响的时间明显小于接触生成。

碰撞计数和按部位与地形汇总覆盖 27 个物理步。每步平均 126976 对地形与机器人形状进入网格查询，其中约 104449 对没有候选三角形。候选三角形对平均 335641，最大 352574，容量 2500000。归约缓冲平均 350129 条，允许一对多点，包含超出间隙的记录。最终全部接触平均 92506 点，其中地形接触 92190 点。未观测到归约缓冲溢出或哈希插入失败。

| 部位 | 每步候选对 | 候选占比 | 有间隙内记录的候选对/步 | 最终地形接触点/步 |
| --- | ---: | ---: | ---: | ---: |
| 轮子 | 263041 | 78.37% | 109326 | 86323 |
| 小腿及合并的固定件 | 63294 | 18.86% | 4619 | 3867 |
| 基座 | 8330 | 2.48% | 2176 | 1739 |
| 髋部 | 878 | 0.26% | 307 | 249 |
| 大腿 | 99 | 0.03% | 18 | 13 |

分析脚本按导入后的刚体末级名称分类。原始缓冲用从 1 开始的槽号，快照保存了从 0 到计数减 1 的区间。剔除保留槽 0，每个快照缺末条明细，合计 26 个候选无法匹配，候选总数与最终导出计数不受影响。用形状和指纹右移 4 位后的三角形编号关联，按各形状 0.01 m 间隙、零边距去重。9062307 对中 3144056 对有至少一个间隙内记录，5918225 对仅有超出间隙的记录。后者不能直接视为可删除工作。

平地、平台、沟壑、楼梯每环境每物理步平均候选对为 84.35、83.94、80.07、81.50。按分配的赛道分类，未确认已行至障碍。约 74% 的环境样本在等级 0。重置后第 0–4 个控制步的环境平均仅 4.92 对，第 5–24、25–99、100 及以上步依次为 85.83、93.63、96.31 对。不同重置频率会影响耗时对比，关联不等于因果。

#### 离线几何分析

离线分析在已保存的位姿和网格上计算圆柱轴、三角形法向及圆柱轴与三条边叉乘所得方向上的投影间距。任一单位方向的投影间距给出三维最短距离的下界。仅用 CPU 对快照统计，未往仿真器加入筛选逻辑。9056221 对可匹配的圆柱候选占主要工作量。

| 在 20 mm 间隙上额外留量 | 五方向判为分离的候选 | 比例 | 其中仍有不超过 25.50 mm 的缓冲记录 |
| --- | ---: | ---: | ---: |
| 1 mm | 4321369 | 47.72% | 231116 |
| 6 mm | 3599352 | 39.74% | 0 |
| 10 mm | 3070946 | 33.91% | 0 |

依据见间隙对照和归约对照。Newton 的非预测归约中，空间方向竞争条件使用深度小于 0.0001 乘以网格包围盒对角线。当前网格边长为 190、170、3.485 m，对应约 25.497 mm。它与最终写入的 20 mm 判据不同。额外 6 mm 时，仅用圆柱轴、仅用面法向的分离比例分别为 13.19%、19.12%。这里的余量只用于敏感性分析。即便没有观测到冲突，仍需验证体素竞争、浮点误差和归约顺序，不能据此声明接触等价或预期加速比。

#### 视觉网络

AE 记录一、记录二每次统计 4096 张图、8 个微批、1 次更新，平均 183.74 ms GPU 活动。TCF 记录一、记录二每次取 3 个优化器步、共 24 次时序前向，平均 99.44 ms GPU 活动。分组脚本按算子自身 GPU 时间统计，排除重复的底层内核行。各组之和已核对原始 GPU 活动。

| GPU 活动分组 | AE | TCF |
| --- | ---: | ---: |
| 卷积前向，含转置卷积 | 13.1% | 13.5% |
| 卷积反向 | 31.4% | 35.6% |
| ELU 前后向 | 18.5% | 10.7% |
| 池化前后向 | 17.6% | 11.1% |
| GRU 对应 cuDNN RNN | 无 | 4.8% |

AE 的 32→64 通道 3×3 卷积反向平均 31.70 ms/批。TCF 的 4→8 通道 3×3 卷积反向平均 27.94 ms/3 个优化器步。按 cuDNN 内核名汇总的 NCHW 与 NHWC 布局转换分别约为 14.82、6.47 ms，占各自活动约 8.1%、6.5%，已包含在算子时间中，不能额外相加。定位用的 TCF 只取每窗口前三步，未证明各步耗时完全相同。

### 性能 E4

2026-12-31 N1 生成阶段回放。使用 [E3](#性能-e3) 的 27 个真实快照，在同一 RTX A5000 上逐对重放相同候选列表、形状及姿态。Warp 1.20，原始 Newton 三角形生成内核，32,768 线程，块大小 32。每帧每路径预热两次，再交替 AB、BA 测量各十次，CUDA Graph 加 GPU 事件。从已生成的候选对开始，到归约缓冲写入完成为止，包含清零筛选计数、筛选和重新打包，排除两边共同的输入还原、后续全局归约及求解。以全部事件算术均值计算耗时降幅。

| 路径 | 对照 ms | 实验 ms | 平均降幅 | 按帧降幅范围 | 帧均降幅达到 20% |
| --- | ---: | ---: | ---: | ---: | ---: |
| 直接压紧 | 11.849 | 10.207 | 13.86% | 10.69% 至 17.42% | 0/27 |
| 按分离下界分两组 | 11.922 | 9.207 | 22.77% | 19.48% 至 28.12% | 26/27 |

两组均从 9,062,307 对保留 5,462,947 对，原始归约记录从 9,453,494 降至 5,854,134。检查计数器对应的有效索引 1 至 N，全程未触发归约缓冲溢出。按对端形状和指纹排序，两次回放各有 4,254,527 条有符号距离 ≤25.50 mm 的记录，键、位置、深度、编码法向全部精确一致。此项仅核对归约前近接触，远处记录确实发生变化，必须另查最终接触和力。回放脚本及筛选脚本为临时文件。

### 性能 E5

2026-12-31 原生训练短跑，使用 临时入口 和 同状态检查，所有运行文件在 /tmp/tl-n1-7HXEZQ7X。单卡 RTX A5000，4096 环境，10×40，seed 0，原有单精度及 TF32 设置，每轮 24 个控制步、96 次物理步进，每次含两次求解子步。每个新进程跑 23 轮。排除索引 0–4，计时 5–19，共 1,440 个步进。使用同步的轮末回调间隔交叉核对训练器吞吐率，用 CUDA 事件测量物理步进。进程显存以 nvidia-smi 约每 0.27 秒采样，另查 PyTorch 分配器的精确高水位。采样峰值不保证捕获瞬时峰值。不同进程同种子不保证每一帧的物理状态相同。

原生计时平均每轮 4.91829 秒，物理步进合计 2.09902 秒，进程采样峰值 12,674 MiB。训练结束后重载基线索引 21 更新前的模型、优化器、存储、时序、可见性、学习率、随机状态，重放一次完整训练更新，采集 117 组裁剪前梯度。原生日志。

#### 分组路径

分组训练日志、计时、显存和对照显存。模型配置文件相同，环境仅日志目录不同。计时窗口进程峰值均为 12,674 MiB，PyTorch 分配及保留峰值均为 6,072,568,832 和 6,457,131,008 字节。含启动及预热时的进程采样峰值则为原始 13,212、分组 13,214 MiB，均出现在索引 1。不能将 2 MiB 增量判为通过，原因未确定。

分组版平均每轮 4.65010 秒，降幅 5.45%，物理步进合计 1.81149 秒，降幅 13.70%。基线索引 7 期间短暂观察到其他 GPU 进程，最高 208 MiB。仅作敏感性检查，双方同时排除此轮后均值分别为 4.949 和 4.683 秒，降幅 5.38%。计时保留全部 15 轮。全程按短窗速度线性换算约 68.31 和 64.58 小时，未覆盖学生阶段、保存等开销。

梯度对比共 117 组，均有限。actor、critic、速度估计、历史编码的 80 组逐元素相等。AE 和融合网络的最大绝对误差分别为 1.39e-6 和 1.03e-6，相对 L2 分别为 8.49e-5 和 1.54e-6。采用同输入下的裁剪前梯度，不代表不同闭环轨迹的训练收敛等价。

### 性能 E6

2026-12-31 分组同状态回放。使用 E5 索引 20–22 各 9 个状态，逐次还原状态、控制量和 MJWarp 的持续求解缓冲。在两条独立 CUDA Graph 中运行碰撞和两个求解子步，不含传感器收尾。每状态各预热一次，交替测量各三次，均值 19.528 → 16.772 ms，降低 14.11%，27 帧降幅 11.14% 至 18.35%。计时后另做 A/A 和 A/B 核对，交替使用 AAB 或 BAA 顺序。接触条目按形状对、局部点、世界法向、由同一姿态重建的有符号间距匹配，比较求解器实际输出的接触力。检查均为有限值，未见归约溢出或哈希插入失败。

| 对比 | 基准行数 | 对照行数 | 原侧独有几何键 | 其中原侧非零受力行 | 消失的整对形状 | 共同几何键的线性力相对 L2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 原始与原始 | 2,458,687 | 2,458,549 | 49,425 | 2,513 | 0 | 11.65% |
| 原始与分组 | 2,458,687 | 2,458,820 | 55,469 | 2,176 | 0 | 10.81% |

两组均为 0/27 帧逐点完全相等。按帧统计几何键的集合差，共同键每个取一行，极少量重复行可能进入未匹配行数。原始与分组均没有整对形状新增，不能据此推断每个承力点相同。上述数值揭示原始路径本身的差异，尚不能证明 N1 在当前配置下等价。

为区分细小舍入和空间偏移，另按原始路径的 197,472 个非零受力地形点，在另一侧同一形状对内查找最近的地形侧点，允许多对一，忽略对端受力情况。A/A 有 229 个距离超过 0.01 mm，1 个超过 1 mm，最大 1.58 mm。A/B 分别为 230、6 个，最大 5.89 mm，超过 1 mm 的原侧力模长最大 199.44 N。这些是描述性统计，未将距离阈值当作验收标准。距离统计及脚本。

### 性能 E7

2026-12-31 补测直接筛选版，使用与 E5 同样的配置与计时窗口。直接筛选计时平均每轮 4.75111 秒，降低 3.40%，物理步进合计 1.90962 秒，降低 9.02%。进程显存窗口采样峰值 12,644 MiB，含启动与预热为 13,494 MiB。PyTorch 分配及保留峰值与基线一致。该版本生成阶段已在 E4 被淘汰，补测用于分析分组收益。不同进程间的差值含运行噪声和状态分布差异。

#### 固定顺序诊断

在 E7 计时结束后从索引 20–22 每轮选物理步 1、49、96。每个状态下各做两次原始和一次分组版。临时脚本对归约前的全部原始记录按形状、位置、深度、编码法向和指纹进行 CPU 排序，包含两侧数量不同的远处记录。全局归约后再对传入求解器的接触行排序。保留原生求解精度、原来的非确定性设置和两次求解子步。检查脚本含额外同步和复制，未将其耗时或显存计入 N1 性能收益。诊断脚本和原始统计。

9/9 帧、813,882 行的形状对、点、法向和有符号间距全部相等，含 66,525 个非零受力行。原始自对照线性力相对 L2 为 1.10e-5，最大单分量差 0.542 N。原始与分组为 8.83e-6 和 0.410 N。两侧在相同形状和输入姿态下使用相同的边距，间距一致也意味着穿透深度一致。结果支持并行排序导致默认配置下的选点差异这一解释，不能证明其他地形和所有姿态绝无误删。固定顺序没有作为训练加速方案测试。

#### 直接筛选对照及梯度复核

直接筛选同状态对照的 27 帧平均 19.249 → 17.628 ms，降低 8.42%。默认顺序下原始和直接筛选没有整对形状丢失，2,744 个原始非零受力行未精确匹配，原始自对照为 2,566 行，共同几何键接触线性力相对 L2 分别为 12.65% 和 11.94%。

直接筛选梯度四个非视觉模块完全一致，AE 和融合网络相对 L2 分别为 2.85e-5 和 1.36e-6。同进程再次加载并重放两次，各与该进程第一次更新比较，AE 相对 L2 为 2.07e-5、1.75e-5，融合网络为 1.46e-6、1.30e-6。视觉反向自身存在浮点波动，分组版 AE 的相对误差大于本次两次重复值。所有梯度有限，未观察到明显梯度异常，未约定独立数值容差，不对长期梯度等价作保证。

[持久化测量摘要](evidence/n1-evidence.json)含 E4 各快照、E5 及 E7 逐轮、E6 及 E7 同状态测量和固定顺序数据。base 为原始路径，plain 为直接筛选，opt 为分组，aa 为自对照，ab 为跨路径，ms 按原始、实验排列。

### 性能 E8

2026-12-31 两仓原工作目录 git diff --check 通过，既有受版本管理文件无变化。为避免钩子自动修复其他文件，在本地独立克隆上分别对原始 HEAD 和带议题记录的副本执行 pre-commit run --all-files。首次使用无 HEAD 的导出目录造成大文件误判，已换为保留 HEAD 的克隆重新核对。rsl_rl 全过，r3la 两次均有 Ruff 检查及格式、YAML、文件末尾、拼写五类失败。涉及既有 M20 注册代码、历史记录的 Python 元组标签及其他文件，无本议题文件。未改动范围外文件。

## 源码分析

以下记录来自源码阅读或公式推导，建议尚未实施。各节范围见[历史专项确认](requirements.md#历史专项确认)。

### 地形生成器

2026-12-31 已完成讲解所需的源码核对。r3la 基线为 19885f8。对照本地 Isaac Lab 的 TerrainGenerator、TerrainImporter 与 reset_root_state_uniform，追踪了四类地形、地块及边框拼接、命令、奖励、观测和课程对地图数据的使用。

默认地图的行列、采样间距和示例坐标由源码推导。以行 2、列 7 为例，地块起点角为 (41, 33, 0)，环境原点为 (42, 35, 0)，Go2W 重置根位置为 (42, 35, 0.5)，单位均为米。网格规模引用 [已有 E26 记录](experiments.md#e26--2026-12-31--子地形拆分前后的一致性)，本次无新增仿真、实验或性能结论。

仅新增本讲解的需求与状态记录，未修改代码和技术方案，未提交、推送。无待解决项，下一步为用户按需阅读源码。

### 基座姿态

2026-12-31 已完成六项源码与数学分析。核对[论文第 3 节](https://arxiv.org/pdf/2612.23745#page=3)、上游 [4577e8b 策略观测](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L962-L993)与姿态奖励，以及本地 r3la 19885f8、rsl_rl 07c439b 和 Isaac Lab Newton 投影实现。论文未给出选择倾角表示的明确动机或相应消融，工程解释为推断。

默认竖直重力、非奇异欧拉角范围下两种表示可互转。若替换为三维投影重力，推导单帧 56、11 帧 616、动作头输入 111、critic 836。需关注 frame_width、oracle 评估与模型权重。保留当前基线，未变更原需求。无训练、仿真或实机对比，性能影响未验证。

仅读取源码并新增本议题记录。无业务代码和技术方案改动，未提交、推送。分析已完成，无待办。

### 特权信息

2026-12-31 已完成七项源码分析。核对 r3la 19885f8 的 RandomizeDomain、Go2W 配置、filtered_contact 和 priv，rsl_rl 07c439b 的教师编码器、历史对齐目标和 critic，及[上游固定版本](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L995-L1003)。前 37 维为启动时的质量、质心、摩擦及相对 PD 增益标签，后 4 维是 FR、FL、RR、RL 的接触编码。轮刚度基值为零，四项采样不影响实际刚度。接触历史端点参见[已有双后端记录](experiments.md#e22--2026-12-31--横向通道延迟导出与双后端)。

特权因素组成和控制端点滤波与上游一致。摩擦采样与顺序约定需区分，未验证上游运行时实际轮序，未断言逐列等价。仅源码核对，未新增实验、未改业务代码和技术方案，未提交或推送。讲解完成，无待办。

### 高度扫描

2026-12-31 完成六项分析。r3la 19885f8 中 scan 的 0.30 m 是[上游 4577e8b 的扫描偏置](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L1008)。[论文第 5 页](https://arxiv.org/pdf/2612.23745#page=5) 给出 0.40 m 站立高度，上游另有 0.42 m 目标高度字段、0.50 m 重置位置。作者选值动机未见说明。按 URDF 和默认关节角推算理想平地轮底至基座约 0.408 m，未经实测。

已核对 16×11 采样、地图三点最小值、裁剪、Teacher 与 Critic 读取路径和 Isaac Lab 本地 height_scan。原生公式可对齐，采样方式不同。分离配置是建议，未变更方案。数值示例为公式推导，无新增训练或仿真实验。仅新增本议题记录，无业务代码或技术方案变更，未提交、未推送。分析完成，无待办。

## 文档归并核验

2026-12-31 · 对照两仓合并前的文件快照，核对 13 个目录的 41 份 Markdown 正文、修订历史和 8 个附件。两仓统一需求相同。性能专项沿用原编号并加章节前缀。相对链接按两个仓库同级检出核验，CUDA 分析引用按本地 dev 提交 `7729fec` 核对。历史实验的 `/tmp` 链接仅指向原主机上的临时材料。

两仓在隔离副本中以原 HEAD 为基准，使用同一份工作区源码分别检查归并前后的文档。文档专项及差异检查通过。全量 `pre-commit run --all-files` 中 rsl_rl 通过，r3la 仍有 Ruff 检查、Ruff 格式、YAML、文件结尾、拼写五类既有失败，未应用自动修改。原始检查日志保存在本机 `/tmp/merge-trust-docs.T7RCavYO/` 下各仓库的 `baseline-full.log` 与 `final-full.log`。

## README 核验

2026-12-31 · E30 · r3la 基线 `acc466e`，rsl_rl `9afecf8`，Isaac Lab `618b1d313`。本轮仅验证文档与现有接口。短训练、续训、Viser、录像与仿真回放沿用 E28 和 E29 的记录，未启动新训练、全量标定、512 回合评估或实机控制。

- 用本机缓存离线预演安装。普通同步会移除已有的 coverage 和 pytest-cov，加入 `--inexact` 后解析 458 个包，预演无变更。核对原生训练和三个 TrustLoco 脚本的 `--help`，13 个 Bash 示例通过 `bash -n`，检查了参数名、页内锚点和仓库内链接。
- 在 CPU 上运行 r3la 的 `tests/trustloco/test_protocol.py`（5 项）和 rsl_rl 的 TrustLoco PPO、TrustFusion、VisualTrust 测试（13 项），全部通过。
- 用 E28 的 `base/model_3.pt`（TCF）和 `video/model_1.pt`（MLP）分别执行 README 的提取示例。重新加载权重，核对原模型摘要。对每种网络以 4 路输入运行 11 个控制步，第 0、5、10 步更新深度，第 7 步后重置其中一路。动作、GRU 隐状态和保持的视觉特征与原算法 `get_policy()` 逐元素相等，动作有限。
- 用 5 张合成米制轴向深度图测试打包示例，将来源标为 `synthetic`。反序列化后核对预处理版本，结果与 `axial_depth` 对轴向输入取余弦系数 1 时逐元素一致。未使用实测遮挡帧。
- 在隔离副本中对照基线与修改后文件，避免自动修复影响工作树。本次四份 Markdown 的专项检查通过。`pre-commit run --all-files` 的 Ruff 检查、Ruff 格式、YAML、文件结尾和拼写仍失败。排序对比仅减少了 README 的一条拼写告警。其余问题超出本次文档范围，仍待处理。

临时核验材料位于本机 `/tmp/trust-readme.0r57FPna/`，包括 `sync-inexact.log`、各入口的 `*.help`、`doc_check.py`、`protocol.log`、`rl.log`、`compare.py`、`compare.log`、`package/`、`baseline.log`、`final-docs.log` 与 `final.log`。
