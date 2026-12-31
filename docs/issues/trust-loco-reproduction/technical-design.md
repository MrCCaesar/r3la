# TrustLoco 在 Isaac Lab 3.x 的复现方案

2026-12-31 · 修订 7 · Isaac Lab 原生训练 · [已确认范围](requirements.md) · [源码核对与检查记录](experiments.md) · [设计取舍](decisions.md)

**Go2-W 从头训练，单帧 55 维，11 帧共 605 维，critic 825 维。** 在同一轮 PPO 中同时训练共享策略、教师编码器和学生分支。 采用 Isaac Lab 的 `ManagerBasedRLEnv`，环境只提供一组本体时序观测，训练器从中拆出当前帧和历史窗口。训练时用已知掩码教会策略如何处理缺失深度。部署前另用干净轨迹建立视觉记忆库，再用遮挡数据标定全局拒绝阈值。只完成 PPO 训练还不能验证抗视觉退化能力。

配套文档位于同级工作树的 [rsl_rl 算法专项方案](../../../../rsl_rl/docs/issues/trust-loco-reproduction/technical-design.md)。跨仓链接以两个仓库同级检出为前提。工作树已实现修订 7，旧提交 `47e0dfc` 的短训练见 [E07](experiments.md)。修订 3 执行器和训练验证见 [E09–E10](experiments.md)，尚未完成论文规模的正式实验。

**修订 7。** 从 `isaaclab train --task R3la-TrustLoco-Go2W` 直接进入本地 TrustLocoPPO。默认物理、网络和课程保持不变。功能对照见 §4，启动与续训命令见[运行指南](runbook.md)。

**修订 6。** 将地形生成从 MDP 拆至任务级 `terrains/`。训练、采集和评估复用原生仿真启动器，可显式选择 Viser。默认无可视化，策略、观测、物理及地形几何不变。见 §2.2、§4 和[运行指南](runbook.md)。

**修订 5。** 默认 Newton MJWarp，保留 OVPhysX。训练地图恢复横向通道，以 0.075 m 为目标表面步长，沿断点建立垂直面。保留显式 DelayedPD。算法接口不变。见 §2.2、§2.5–2.7、§4.1 及[实验记录](experiments.md)。

## 1. 复现对象和边界

依据 [论文 v1 第 3 节、图 2](https://arxiv.org/pdf/2612.23745#page=3) 和 [上游快启](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/README.md#quick-start)。固定源码版本 `4577e8b`。表中以实际入口覆盖后的参数为准，避免误用基类默认值。

| 机制 | 原版证据 | 本项目的实现位置 |
|---|---|---|
| 单阶段训练与不对称价值网络，式 1–3 | [入口](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/config.py#L8-L25) 开启 Warp、CTS 和全环境深度，[训练入口](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/simulation.py#L33-L73) 调用自带的旧版 runner | r3la 注册任务并封装观测。rsl_rl 使用 OnPolicyRunner、PPO、标量 critic 和统一高斯 actor |
| VTE 局部与全局判别，式 4–5 | [采集](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/collection.py)、[校准](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/calibration.py)、[推理](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/vte.py) | r3la 按地形和难度分组采集干净深度帧，评测时生成退化输入。rsl_rl 管理 AE、同位置最近邻和阈值校验 |
| TCF 可信融合，式 6–7 | [实际选用的 TrustMHA](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/rsl_rl/modules/depth_backbone.py#L534-L740) | rsl_rl 在视觉帧更新注意力和 GRU，本体编码器按控制步运行 |
| SC-TS，式 8 | [角色调度](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/rsl_rl/algorithms/parkour_cts.py#L303-L331)、[更新](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/rsl_rl/algorithms/parkour_cts.py#L1422-L1599) | 同一批环境始终训练学生。角色只决定本次动作使用哪对潜变量。教师目标停止梯度 |
| 实验 | [论文第 4 节，表 1–2、图 3–6](https://arxiv.org/pdf/2612.23745#page=5) 与 [公开命令](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/__main__.py#L14-L51) | 上游提供 train、collect、calibrate。独立赛道、退化注入和指标汇总需补建，不能把 collect 当成论文评测 |

按论文定义，目标为最大化地形与退化分布下的期望折扣回报 $\mathbb E_{\mathcal T,\mathcal G}[\sum_t\gamma^t r_t]$。训练和推理都只有一套动作头。教师从几何和动力学真值提取表示，学生靠深度和本体历史逼近这两种表示。视觉失效时屏蔽视觉键，保留本体键和同一个控制器。仿真器无需可微。

### 1.1 基线和依赖

- r3la 本地 `master@57251b0`。沿用 [任务发现入口](../../../src/r3la/tasks/__init__.py)、[注册约定](../../../src/r3la/tasks/velocity/config/Unitree/__init__.py) 和 [注册测试](../../../tests/test_registration.py)。现有 Unitree 任务是 Go2，M20 的动作数量相同也不能代替 Go2-W 的惯量、轮子和相机。保留现有 velocity 任务与独立蒸馏工作流。
- rsl_rl 本地 `main@ed23648`。以 `rsl-rl-lib 6.1.0` 为目标。不能把作者仓库中的同名包放入 Python 搜索路径。详见 [本地 API 核对](../../../../rsl_rl/docs/issues/trust-loco-reproduction/experiments.md)。
- [项目配置](../../../pyproject.toml) 使用 Python 3.12 和相邻的 `../IsaacLab`。本机检查的是 `/home/sevnce-mr/IsaacLab`，VERSION 为 3.1.0，提交 `618b1d3`。工作树父目录已映射该检出。独立环境排除 `rsl-rl-lib-extras`，使用同级 `../rsl_rl` 的可编辑安装。依赖与启动方式见[运行指南](runbook.md)。
- 当前默认 `physics=newton_mjwarp`。参照本机 [速度任务公共配置](/home/sevnce-mr/IsaacLab/source/isaaclab_tasks/isaaclab_tasks/core/velocity/velocity_env_cfg.py#L379) 和 [Go2 注册](/home/sevnce-mr/IsaacLab/source/isaaclab_tasks/isaaclab_tasks/core/velocity/config/go2/__init__.py#L15) 组合管理器项。原版单类调用顺序需要显式对齐，当前没有必须自写 step 的功能。OVPhysX 上的子步和接触核对见 [E09](experiments.md)。需要 OVPhysX 对照时显式选择 `physics=ovphysx`。

### 1.2 两仓数据流

```mermaid
flowchart LR
  A[Go2-W 与地形] --> B[本体状态和历史 50 Hz]
  A --> C[特权扫描和环境因子]
  A --> D[轴向深度 10 Hz]
  C --> E[教师编码]
  D --> F[训练掩码或推理 VTE]
  B --> G[历史编码与 TCF]
  F --> G
  E -.停止梯度的监督.-> G
  E --> H{按环境选角色}
  G --> H
  H --> I[共享 actor 50 Hz]
  B --> I
  I --> A
  B --> J[训练用 critic]
  C --> J
  D --> K[独立训练 AE]
```

r3la 返回可由 RslRlVecEnvWrapper 包装为 TensorDict 的观测组。**只提供历史**针对本体输入，`policy` 是唯一的本体观测键。深度、特权观测和课程元数据仍按各自节拍单独提供。下表省略批量轴 N，实数用 FP32。

| 键 | 形状与顺序 | 可见性 |
|---|---|---|
| `policy` | 605。11 帧 × 55，旧到新展平。每帧字段按 §1.4 排列 | 训练器从最后一帧取当前量，前 10 帧给 Hist，前 10 帧中的末 5 帧给 TCF。轮关节位置误差恒零 |
| `scan` | 176。航向对齐的 16×11 高程差 | 教师、critic、蒸馏目标 |
| `velocity` | 3。机体系真实线速度 ×2 | 仅 critic 和速度估计监督 |
| `priv` | 41。质量增量及质心偏移 4、摩擦 1、两组增益相对变化 16+16、滤波接触减 0.5 的 4 维 | 教师上下文和 critic |
| `depth`、`frame_new` | 55×85 和布尔标志 [1]。非新帧保留最近值，标志决定是否消费 | 学生及独立 AE，不进标准 PPO 存储 |
| `terrain_id` | 整数 [1]，供训练掩码识别 gap 和按类统计 | 不进入网络或部署接口 |

### 1.3 时间顺序与 critic 输入

采用 [ObservationGroupCfg](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/managers/manager_term_cfg.py#L313-L341) 的组级配置。默认 `history_order="term"` 会将同一项的历史排在一起，显式指定 `"time"` 后，多项 A、B、C 展平为 `A₀B₀C₀ A₁B₁C₁ …`。同组各项均输出 [N,D]，标量也保留末轴。

```python
history_length = 11
history_order = "time"
history_newest_first = False
flatten_history_dim = True
concatenate_terms = True
concatenate_dim = -1
```

按 [上游观测](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L958-L1022)，当前帧先与旧历史拼接，之后才写入历史。为对齐这一时序，取包含当前帧的 11 帧。rsl_rl 将 `policy` 整形为 [N,11,55]，当前为 `frames[:, -1]`，历史为 `frames[:, :-1]`。已有最后一帧，无需环境重复输出或维护第二个历史缓存。TrustLocoPPO 在调用基础 PPO 前切片，末步价值计算和部署沿用同一取法。

| 口径 | 本体窗口 | critic 拼接顺序 |
|---|---|---|
| 上游及已提交的修订 2，仅作来源对照 | 11×57。上游有两个地形标志，本地填零 | 57 + 176 + 3 + 41 + 570 = 847 |
| 修订 3–5，训练输入 | 11×55。Hist 取 t−10…t−1，TCF 取 t−5…t−1 | 当前 55 + 扫描 176 + 线速度 3 + 环境 41 + 旧历史 550 = **825** |

[论文式 3](https://arxiv.org/pdf/2612.23745#page=3) 给出符号结构，未规定总宽度。上游 847 可由 [环境配置](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w_config.py#L14-L30)、[runner 传参](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/rsl_rl/runners/on_policy_runner.py#L63-L69) 和 [critic 首层](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/rsl_rl/modules/actor_critic.py#L263-L274) 直接核对。删除每帧两个常量共减少 22 维，旧历史仍有完整十帧。共享 actor 输入为 55+32+3+20=110 维。式 2 未单列线速度估计，源码另以当前本体估计三轴实际速度。指令只表示目标速度，无法代替打滑等情况下的实际运动。两种角色均用估计值，真值只给 critic 和监督。不启用在线归一化。

**重置与泄露检查。** 本机管理器会用首个样本回填整段历史。上游将历史清零，在输出后以 `episode_length_buf <= 1` 决定是否重复写入当帧。主实验暂用管理器回填，单独报告回合起始差异，不能宣称重置逐帧等价。若要严格回放源码，需按回合步号校正起始窗口，不能只改历史长度。上游本体第 8、9 个量是非平地和平地的真值指示，修订 2 将二者置零。修订 3 的 [PolicyCfg](../../../src/r3la/tasks/trustloco/trustloco_env_cfg.py) 直接删除两列，不保留开关或补零分支。独立的 `terrain_id`、视觉可信位、`frame_new` 和 41 维特权量均保留。航向误差不暴露隐藏障碍坐标。训练、回放和部署使用同一字段顺序及首帧填充规则。

### 1.4 原生观测项与列顺序

下表按 Python 左闭右开区间标列。采用 [Isaac Lab 观测项](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/envs/mdp/observations.py) 和 [ObservationManager](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/managers/observation_manager.py#L425-L465)。本体各项与速度标签先裁到 ±100，再乘表中系数。深度、扫描和特权量仍按各自定义处理。

| 单帧列 | 内容 | 项与缩放 |
|---|---|---|
| 0:3 | 机体系角速度 | `mdp.base_ang_vel` ×0.25 |
| 3:5 | roll、pitch | 保留四元数转欧拉角的两列，沿用原角度约定 |
| 5:7 | 航向误差、前向指令 | `mdp.generated_commands(command_name="course")`。`Course.command` 输出先误差后速度，与策略顺序一致 |
| 7:23 | 关节相对默认位置 | `mdp.joint_pos_rel`，按 §2.1 的顺序用 12 个 1、4 个 0 作为 scale。轮角是周期累计量，保持原有屏蔽 |
| 23:39 | 关节速度 | `mdp.joint_vel` ×0.05 |
| 39:55 | 产生当前状态的上一动作 | `mdp.last_action` 读取全量 `action_manager.action`。不用再早一步的 `prev_action`，也不读取延迟后的目标 |
| 独立 velocity | 机体系实际线速度 | `mdp.base_lin_vel` ×2，仅用于监督和估值 |

例如关节速度输入 120 时，新值为 5，旧值为 6。接受这种边界差异，不调整裁剪阈值补偿。观测裁剪只影响策略输入，PPO 保存采样原值及其对数概率。

## 2. Go2-W 仿真与控制

### 2.1 资产和时钟

使用 [含相机组件的 Go2-W URDF](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/resources/robots/go2w_30_unitree/urdf/go2w.urdf)，记录转换器、源文件摘要、固定关节合并策略、轮惯量及碰撞体。按 [上游声明](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/NOTICE.md) 保留模型来源与对应许可。作者新增代码的 [许可](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/LICENSE) 标明 CC BY-NC 4.0。计划按算法和接口独立实现，引用或移入任何代码及资产前分别核对来源和适用条件。

**修订 3 控制基线。** 用两个原生动作项写不同目标，再由同一个显式延迟 PD 执行器组计算 16 轴力矩。这样保留腿轮共用的随机延迟。若划成两组执行器，它们会各自采样，腿轮之间会引入额外的相对时延。Go2-W 的顺序由机器人配置提供，动作项与 [SceneEntityCfg](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/managers/scene_entity_cfg.py#L194-L203) 均显式设置 `preserve_order=True`，不依赖 URDF 导入顺序。

| 动作列 | 关节与顺序 | [原生动作项](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/envs/mdp/actions/joint_actions.py#L169-L213) | 目标和限幅 |
|---|---|---|---|
| 0:12 | FL、FR、RL、RR，每腿 hip、thigh、calf | `JointPositionActionCfg`，scale 0.25，使用默认位置偏置 | 每轴 `q0 + 0.25a`，裁至 `[q0−5, q0+5]` rad |
| 12:16 | FL、FR、RL、RR 的 foot | `JointVelocityActionCfg`，scale 10，零偏置 | `10a`，裁至 ±200 rad/s |

[原生动作处理](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/envs/mdp/actions/joint_actions.py#L169-L177) 先缩放加偏置再限幅。按关节名配置上述目标区间，等价于原动作裁至 ±20 后映射。wrapper 不额外限幅。关节观测、增益标签和部署驱动共用该顺序，训练器无需置换。四足接触另按足名解析后做 `[1,0,3,2]` 置换。动作重排不改变控制自由度，但新旧模型不能互换，训练结果仍需实测。

[配置](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w_config.py#L101-L156) 和 [力矩实现](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L1306-L1346) 给出物理步 5 ms，每动作 4 个子步。腿初值为 (0, 0.8, −1.5) rad，轮初值零。在本机 3.1 版本，设置 `sim.use_newton_actuators=False` 保证 Isaac Lab 直接执行显式模型并提供增益和力矩张量。这条执行路径已有弃用提示，升级前需复测。Go2-W 任务覆盖资产默认的零增益隐式组，改用 [DelayedPDActuatorCfg](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/actuators/actuator_pd_cfg.py#L83-L92)。按关节名配置腿刚度/阻尼 40/1、轮 0/0.5，轮 armature 0.001。腿速度目标和全轴前馈力矩保持零，轮位置因零刚度不参与。下式中 a 为经限幅与延迟后对应的动作，执行器按 [URDF 力矩上限](asset-inventory.md) 饱和。显式模型的 `actuator_effort_limit` 和求解器 `joint_effort_limit` 分开核验，不叠加隐式驱动。

$$
\tau_{\rm leg}=40 k_p(q_0+0.25a-q)-k_d\dot q,\qquad
\tau_{\rm wheel}=0.5 k_d(10a-\dot q).
$$

- [域随机化](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/base/legged_robot_config.py#L298-L318) 包括摩擦 0.125–1.5、附加质量 0–3 kg、质心各轴 ±0.05 m、两组增益系数 0.8–1.2，当前任务每 12 s 按原生推扰事件叠加 ±0.5 m/s 范围的水平速度增量。初始基座高 0.5 m 加地形原点，初始关节位置乘 0.75–1.25，关节速度清零。保持机体参数与特权标签一致。[入口](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/config.py#L15-L19) 关闭 action_delay，但 [子步延迟](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L155-L212) 仍开启，每环境每控制步随机前 0–4 个子步使用上一裁剪动作。**修订 3–5 保留原生延迟基线。** [执行器重置](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/actuators/actuator_pd.py#L50-L83) 为每行均匀抽取 0–4 个物理步（0–20 ms），回合内固定，下一次仅重抽重置行。[DelayBuffer](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/utils/buffers/delay_buffer.py) 在历史不足时使用最早可用目标，首条指令可立即生效。取消旧的逐控制步抽样和初始零动作等待。
- 采用 [原版深度几何](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/utils/warp_depth.py#L20-L69)。在碰撞地形的同一三角网上用 Warp 投射，局部相机 (0.31, 0, 0.09) m，位置在半径 2 mm 球内扰动，俯角 8°–12°，水平视场 87°。每 5 个控制步生成一次 106×60 深度，取射程乘光轴余弦，未命中填远端。按 [预处理](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L493-L513) 去底部两行、裁至 0–2 m、双三次插值至宽 85 高 55，正深度除以 2 再减 0.5。双三次可轻微越界，−1 专用于拒绝区。用正对墙的中心和边缘像素排查射程误当轴向深度。
- [扫描](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L2609-L2649) 横纵步长 0.15 m，x 从 −0.45 到 1.80 m，y 从 −0.75 到 0.75 m。查高度网格当前、右邻及上邻三点最小值，输出 `clip(base_z − 0.3 − height, −1, 1)`。critic 每控制步读当前几何，教师地形潜变量与深度同步刷新。

### 2.2 地形、指令与重置

依据 [地形生成](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/utils/terrain.py#L472-L529)、[环境配置](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w_config.py#L250-L345) 及 [课程更新](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L1651-L1703)。训练地图为 10 行 × 40 列，单块 18×4 m，边界 5 m，障碍定位间距 0.05 m，高程量化 0.005 m。初始等级 0–5，难度 $d=i/9$。沿用本仓纵向轮廓和航点顺序，恢复官方横向几何。随机纵向间距及采样序列与官方版本仍有差异。

[地图配置](../../../src/r3la/tasks/trustloco/terrains/terrain_generator_cfg.py) 使用 `TerrainGeneratorCfg.sub_terrains`。四个[子地形配置](../../../src/r3la/tasks/trustloco/terrains/mesh_terrains_cfg.py) 继承 `SubTerrainBaseCfg`，通过 `function` 延迟解析[生成函数](../../../src/r3la/tasks/trustloco/terrains/mesh_terrains.py)。每个函数返回单块网格列表和局部原点。块内航点、横向偏移和边缘掩码随网格传递。修改障碍尺寸时只需定位对应子配置，整图尺寸、分辨率、粗糙度和回放模式由地图配置统一下发。

[地图生成器](../../../src/r3la/tasks/trustloco/terrains/terrain_generator.py) 保留行优先的随机流、固定十列循环和 0–3 类型编号。四列短训练每类一列，单列采集和回放由 `only_kind` 指定。生成器将局部原点与航点平移到世界坐标，按顶点偏移拼接面索引，最终只向 [ParkourImporter](../../../src/r3la/tasks/trustloco/terrains/terrain_importer.py) 提交一个网格。原生随机课程分配会改变障碍与航点的对应顺序，因此继续由任务生成器编排课程。

四类函数分别构造二维标称高程，[公共几何函数](../../../src/r3la/tasks/trustloco/terrains/mesh_utils.py) 沿 x 和 y 的所有断点切分。各段按长度除以 0.075 m 取整且至少一格。由 0.075 m 粗噪声经 5 cm 参考场插值至实际顶点，幅值从 0.02–0.06 m 抽取，外缘顶点归零。相同位置和高程共用角点，不同高程用同一噪声并以垂直面相连。每块仅生成表层与有高差的立面，平面边框补齐外围。全图一次导入，碰撞与相机使用相同的顶点和面。扫描表通过从上方射线采样构建，保留三邻点取低规则。边缘标记取无噪声的双向断点两侧，避免把粗糙起伏当作障碍。

训练高台半宽 0.7–0.9 m。窄桥半宽 0.5–0.7 m，侧坑与横沟使用同一沟底。楼梯半宽 1.1–1.4 m，各梯段横移 ±0.10 m 以内，航点取同一偏移，中间平台居中。宽度和偏移按 5 cm 格取整。渐进评测保留十个障碍与居中航点，不引入横向随机转向。

| 类型和占比 | 训练几何与指令 |
|---|---|
| 平地 10% | 每 2 s 重采样，航向在 ±1.2 rad，靠近边界禁止向外。进度用从起点到终点的最大前向距离占比 |
| 平台 30% | 高度 $0.03+0.77d$ m，前向指令另采 0–0.8 m/s，低于 0.3 时置零，边缘保护区下限 0.5 m/s |
| 沟壑 40% | 间隙 $0.10+0.80d$ m，深 0.5–1 m，前向速度至少 0.5 m/s。训练掩码对 gap 保持全可见 |
| 楼梯 20% | 每组 3 级，级高 $0.04+0.16d$ m，踏面 0.26–0.34 m，组间距 0–1 m |

[指令实现](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L1218-L1304) 在默认关闭指令课程时取 max_ranges，普通前向速度 0–1 m/s，≤0.2 置零。非平地每 6 s 重采样，航向指向当前航点，误差每 5 步刷新。到点半径 0.2 m，按上游累计命中时间大于 0.1 s 推进，最后一点命中即完成。非平地距起点的平面位移超过指令速度乘 20 s 的 80% 则升级，低于 40% 则降级。平地最大进度 ≥90% 升级，<40% 降级。超出顶级后随机重选，底部限零。

[终止](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L812-L846) 分开记录基座接触力超过 1 N、绝对 roll 或 pitch 超过 1.5 rad、世界高度低于 −0.25 m、时间到、赛道成功。训练沿用原版将成功与时限归入截断，失败归入终止，同时发生优先失败。原版时长判断为步数严格大于 20 s 对应的 1000 步，边界测 999/1000/1001。`is_finite_horizon=False` 让 wrapper 给出 `time_outs`，回报沿用 PPO 的当前价值补偿。评测在重置前单独保存成功、越界和位移，超时未完成算失败。

### 2.3 Command 拆分与管理器执行顺序

依据本机 [环境步进](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/envs/manager_based_rl_env.py#L209-L274) 与 [按行重置](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/envs/manager_based_rl_env.py#L370-L408)。每一步按以下顺序组织，优先保留框架默认循环。

**[Course](../../../src/r3la/tasks/trustloco/mdp/commands.py) 保留指令与航点状态。** 仅靠通用速度命令配置无法表达按航点导航、平台边缘最低速度保护和渐进赛道。只将与生成指令直接相关的状态留在 Course，其他数据由产生它的模块持有。

| 职责 | 归属与接口 | 时序和约束 |
|---|---|---|
| `kind`、航点表、边缘和高度查询 | `terrains/terrain_importer.py` 的 ParkourImporter 提供按当前行列查询的函数。目标向量由 Course 根据当前航点索引计算 | 地形升级后按新行列读取。观测与奖励直接读场景，不缓存旧地形编号 |
| `requested/speed/flat_yaw/error`、方向、重采样、边界回转和平台限速 | `commands.py` 保留平地和航点两种指令逻辑，输出 `[error, speed]` | 保留 2 s、6 s、每 5 步更新误差和评测固定速度。奖励用实时航向误差，策略用采样保持值 |
| `goal/hits`、到点、过线 | Course 保留航点索引及累计命中，提供本步推进方法。由 `terminations.py` 的成功项在物理后调用，返回本步是否完成 | 按 `common_step_counter` 缓存本步结果，重复读取不重复加 hits。最后一点、普通点和渐进过线分别处理。重置行清空旧结果，不重新推进全批 |
| 失败、成功截断、超时 | `terminations.py` 组合基座接触、倾斜、高度、越界和赛道完成，复用 `mdp.root_height_below_minimum` 判断高度 | 失败优先。成功和超时屏蔽失败行，最终状态从 TerminationManager 读，移除重复的 `end_success` |
| 最大进度与升降级 | `curriculum.py` 在重置前用旧原点、当前位置和本步指令决定升降级。最大进度由每步更新的记录项持有 | 不能只采回合末位置。训练时记录前进后退的峰值，课程消费后按行归零，禁用课程不影响成功判定 |
| `forces/feet/base/penalized/foot_links/contact` | 场景 ContactSensor 提供总力，按 Go2-W 配置分别解析传感器和刚体索引。奖励、终止、priv 复用无状态接触查询 | 碰撞取当前总力。滤波接触在两个控制步端点分别比较 2 N 再取或，细节见下文 |
| 相机及外参 | `depth.py` 将 DepthCamera 包为有状态的观测项，在该项的 `reset(env_ids)` 更新外参和清缓存。相机配置由 Go2-W 注入 | 与 `frame_new` 共用全局步号。保留 Warp 投射、轴向深度与裁剪插值。独立的扫描、地形编号直接查询 terrain |
| `end_pos/exit_counts` 和轨迹 | `recorders.py` 中的 [RecorderTerm](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/managers/recorder_manager.py#L358-L402) 在 `record_post_step` 复制位置和聚合终止项。train 读取并清本轮计数，evaluate 读取本步快照和终止原因 | 训练保留峰值和计数，评测保留重置前坐标，避免读到下一回合起点。日志不依赖启用课程，逐项计数可同时命中 |

**每步的执行顺序**

1. ActionManager 处理动作，四个物理子步更新执行器和接触。终止判断在最后一个子步之后执行。若把航点推进放到 `_update_command()`，终止和奖励会漏掉当步过线。成功项推进一次，随后奖励读推进后的目标与尚未重采样的速度。
2. 奖励后、自动重置前记录位置、最大进度、退出项。使用 `DatasetExportMode.EXPORT_NONE`，记录项仅维护所需张量并返回 `(None, None)`，沿用脚本的轨迹输出。初始化时跳过零长度回合。课程读取峰值后，记录项的 reset 只清峰值，保留末位置至下一步、保留计数至训练回调。框架默认的 [Episode_Termination 均值](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/managers/termination_manager.py#L129-L150) 不能直接替代每轮次数。
3. 课程先更新原点，场景和 reset 事件复位选中行，随后各管理器清理本行历史与状态。命令管理器生成下一步指令，执行 interval 推扰，最后仅由 `compute(update_history=True)` 追加历史。深度每五步刷新，非新帧重置行保持空值，GRU 和保持值按 done 清理。初次维度探测不得消耗正式首帧。
4. [接触传感器](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/sensors/contact_sensor/base_contact_sensor.py#L66-L77) 有历史时会刷新到期样本。[OVPhysX 历史](/home/sevnce-mr/IsaacLab/source/isaaclab_ov/isaaclab_ov/sensors/contact_sensor/kernels.py#L302-L308) 的索引 0 为最新。历史长度设为 `decimation + 1`，在每 5 ms 实际采样一次时读 `net_forces_w_history` 的 0 和 4。不能用相邻子步或窗口最大值替代。已在 CPU OVPhysX 环境核对两个端点。若后端合并子步，需复查这一假设。不得依赖成功项的副作用。

**移除 HybridDrive 后的状态归属**

- [启动事件](../../../src/r3la/tasks/trustloco/mdp/events.py) 持有质量、质心、摩擦和增益标签，按动作顺序输出 5+16+16 维，priv 再拼四足接触。初始化形状探测早于 startup，先分配缓冲，启动时一次写入，普通回合重置保留。原生 [randomize_actuator_gains](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/envs/mdp/events.py#L664-L743) 支持显式 PD，但轮刚度基值为零，无法从结果反推采样因子。事件统一抽取并保存两组 16 维系数，再写入同一执行器的增益，避免二次随机化和除零，轮刚度始终为零。
- 腿轮加速度及力矩变化由有状态奖励项保持上一个控制步末值，按行重置，首次速度取重置后状态，首次力矩基准为零。已核对 `actuators.applied_effort` 与限幅后输出，力矩平方项复用 `mdp.joint_torques_l2`。0.98 软力矩越限仍按额定值计算。奖励继续按 20 ms 差分，动作变化读取 ActionManager 的两次原始输入。
- 这次拆分沿用当前平地和普通航点完成规则。上游与现实现的平地成功条件、边界裕量、命中计时顺序以及动作变化是否先裁剪，仍是独立差异，不能由本次动作和观测调整推定已对齐。

### 2.4 奖励对齐

对应 [权重](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w_config.py#L369-L404)、[逐项定义](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L2673-L2803) 和 [时间缩放](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L1897-L1909)。以世界平面速度 $v$、指向目标的归一化向量 $e$、前向指令 $c$ 计算跟踪项。$c>10^{-3}$ 时取 $\min(e^\top v,c)/(c+10^{-5})$，否则取 $1/(1+\|v\|_2)$。航向奖励为 $\exp(-|\mathrm{wrap}(\psi^*-\psi)|)$。[RewardManager](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/managers/reward_manager.py#L138-L154) 将加权和乘 0.02 **一次**，单项只返回未乘 dt 的值，保留负奖励。

| 项目 | 权重和特殊处理 |
|---|---|
| 目标、航向、失败终止 | 2、1、−1。截断不扣终止项 |
| 竖直线速度、水平角速度、姿态 | −1、−0.05、−1。非平地竖直项减半，三类障碍免姿态项 |
| 腿加速度、轮加速度、腿速度 | −2.5e−7、−2.5e−7、−1e−5，按轴平方和 |
| 碰撞、动作变化、力矩变化、力矩 | −5、−0.01、−1e−7、−2e−4。大腿和小腿接触力超过 0.1 N 计数，动作变化取 L2，力矩两项用平方和 |
| 力矩、速度、位置越限 | −0.7、−0.7、−3，软限系数 0.98，速度单轴超额上限 1 |
| 髋偏移、腿姿偏差 | −0.31、−0.04，轮位置不计入腿姿 |
| 绊倒、踩边 | −1、−0.5。水平力大于竖向绝对值 4 倍视为绊倒，平台、沟壑免此项。踩边只计等级 >3 且非平台、非楼梯，足接触用本步或上步超过 2 N |

### 2.5 物理后端与接触参数

[PhysicsCfg](../../../src/r3la/tasks/trustloco/trustloco_env_cfg.py) 和[统一入口](../../../scripts/trustloco/common.py) 默认使用 Newton MJWarp。训练、采集和评估均可传 `--physics ovphysx`，后端不可用时报告错误。任务 ID 不变。

以 [Isaac Lab Velocity 预设](/home/sevnce-mr/IsaacLab/source/isaaclab_tasks/isaaclab_tasks/core/velocity/velocity_env_cfg.py#L58) 为起点。Newton 负责非凸碰撞，MJWarp 负责求解，`use_mujoco_contacts=False`，`implicitfast`、pyramidal、impratio 1、njmax 1000、nconmax 300、max_triangle_pairs 2500000。5 ms 外层物理步内积分两次，显式执行器每 5 ms 更新一次，策略仍为 50 Hz。两个积分子步共享该次控制量。不能把 PhysX 的迭代数、补丁容量或材质合成模式照搬到 Newton。多物理 URDF 复用同一源，核对 17 刚体、16 轴、四个圆柱轮、轴方向、惯量和自碰撞过滤。

| 边界 | 处理与核对 |
|---|---|
| 刚体选择 | [Go2-W 配置](../../../src/r3la/tasks/trustloco/config/Unitree/Go2W/parkour_env_cfg.py#L19) 兼容扁平和嵌套路径。Newton 的标签从 Robot/Geometry/base 逐级展开，统一用 `{ENV_REGEX_NS}/Robot/.*` 匹配。两端按名称核对唯一基座、八个 thigh/calf 和四轮，不按后端编号绑定。保留 5 帧总力历史，检查索引 0、4 及局部重置。 |
| 摩擦与标签 | [域事件](../../../src/r3la/tasks/trustloco/mdp/events.py#L27) 每环境只抽一个 μ∈[0.125,1.5]。OVPhysX 保留乘法与地面 1。Newton 通过 [形状绑定](/home/sevnce-mr/IsaacLab/source/isaaclab_newton/isaaclab_newton/envs/mdp/events.py#L62) 广播到机器人全部形状，通知 `SHAPE_PROPERTIES`。原生逐形状采样无法直接保留单标签语义。 |
| 地面材料 | 本机 Newton 的 [接触核](../../../.venv/lib/python3.12/site-packages/newton/_src/solvers/mujoco/kernels.py#L151) 在同优先级下取较大值。Newton 地面取 0.05，低于采样下限。只改地面材质。启动后核对求解器中地面和机器人各形状的摩擦参数。 |

| 奖励与终止 | 初始保留基座 1 N、腿碰撞 0.1 N、轮接触 2 N。比较静止支撑、侧滑、落地、台阶和跌倒时各轴力、接触占空比、stumble、edge、误终止和穿透。质量、质心、增益与标签对齐，核对控制步差分及重置时序。 |

### 2.6 关节速度与执行器选择

**保留同一组 DelayedPD 作为对照和迁移起点。原生 DCMotor 不能提供速度硬约束。** [Isaac Lab 3.1 指南](/home/sevnce-mr/IsaacLab/docs/source/how-to/prepare_asset_for_newton.rst#L118) 指出 MJWarp 不执行 `joint_velocity_limit`。`actuator_velocity_limit` 在 DCMotor 中为空载速度，也会影响软限速视图。当前 0.98 软惩罚只影响奖励。不得通过修改软限值掩盖实际超速。

按[本机实现](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/actuators/actuator_pd.py#L447)和[四象限裁剪核](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/actuators/actuator_kernels.py#L158)，设堵转力矩为 S，执行器力矩上限为 E，空载速度为 V。三者均折算到关节侧。先以当前实测速率计算裁剪包络，再作用于 §2.1 的 PD 请求。

$$
u=\operatorname{clip}(\dot q,-V(1+E/S),V(1+E/S)),\quad
\tau=\operatorname{clip}\left(\tau_{PD},\max[-E,S(-1-u/V)],\min[E,S(1-u/V)]\right).
$$

当转速达到 +V，正向驱动力矩上限变为零。超过 +V 时产生制动，反向对称。核内裁剪的 u 只用于算力矩。若一步开始时速度较低，该步仍可施加较大力矩。积分、碰撞和关节耦合都可能使下一状态越界。

[实测 E12](experiments.md#e12--2026-12-31--主动与被动超速) 中，使用 URDF 限值代作电机参数，目标 60 rad/s 时 PD 与 DCMotor 首步都达 54.60 rad/s，第 24 步分别为 60.00 和 29.87 rad/s。目标已限至 30.1 时两者首步仍达 34.68 rad/s。零指令下，对悬空轮施加单步 20 N·m 外力矩仍达到 44.93 rad/s。此结果只证明硬限速缺失。URDF 的 effort 和 velocity 不足以确定堵转、空载、额定、减速比和热降额。

| 方案 | 主动驱动 | 外力与接触 | 取舍 |
|---|---|---|---|
| 轮目标限幅，腿保留位置 PD | 先将轮目标限制到 ±30.1 rad/s，避免持续请求过高转速。腿的速度目标本来为零，不能通过裁剪速度目标限制位置误差驱动 | 无硬约束 | 作为 Newton 对照试验。§2.1 的 ±200 仅是原基线。两端对比时保持目标映射相同，单列映射变化。 |
| 限制每步驱动力矩 | 在已延迟指令生成 PD 后，依据当步实测速率和等效惯量预测下一速度，将请求投影到满足预测范围与力矩上限的交集 | 未建模的接触冲量及耦合仍可越界 | 需要更严格主动限速时的候选。不可用 armature 替代等效惯量。遇到空集记录不可行并在力矩范围内制动，不越过电机力矩上限。 |
| 带共享延迟的 DCMotor | 抑制持续超速，同时改变正常速度段的驱动力矩 | 能制动，无法保证每步速度 | 有电机曲线后作物理模型消融。腿轮分别配置，不用猜测参数替代论文基线。 |
| 求解器硬约束 | 同时限制驱动和外力导致的速度变化 | 需在约束求解阶段处理 | 若必须逐积分步复现硬限位，当前 MJWarp 路径不放行，保留 OVPhysX。直接覆写积分后速度会改变能量及接触一致性，不列为默认方案。 |

**延迟与反馈。** [两种原生配置](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/actuators/actuator_pd_cfg.py#L67) 独立，直接换成 DCMotorCfg 会失去延迟。若启用电机试验，保持单组 16 轴，位置、速度、前馈共用同一个按行采样的 0–4 步延迟，只延迟目标，速度反馈和力矩包络使用当步状态。按关节名指定参数，腿部位置环、轮子速度环保留独立增益和 ±20% 标签。按行清空历史，首次样本回填。[固定两步延迟试验](/tmp/trust-r4-MuclSG/dclag.log) 中腿轮同时在第三步响应，轮阻尼从 0.4 增至 0.6 时首个生效步的轮速从 27.74 增至 41.61 rad/s。仅验证了临时组合，正式方案不依赖私有延迟类。记录 computed_effort、applied_effort 和限幅率，力矩奖励按实际下发值，额定力矩惩罚与瞬时包络饱和分开。若引入不同电机额定速度，需单独审查速度惩罚基准是否随 soft_joint_vel_limits 改变。

**本次决定。** 允许瞬时超速。保留原目标映射和 DelayedPD，继续用关节速度惩罚约束持续超速。超速诊断按实际采样周期报告，不能由控制步末值推断积分子步硬限速。未引入电机包络或额外的轮速裁剪。

### 2.7 默认地图内存与碰撞几何

**修订 3 的稠密网格基线。** [ParkourMap 与导入器](../../../src/r3la/tasks/trustloco/terrains/terrain_generator.py) 原先生成 3800×3400 的 int16 高度场，约 24.6 MiB。加上陡坡顶点校正后，完整网格含 1292 万个顶点与 25825602 个三角形。按本机 Trimesh 顶点与索引各 64 位估算，仅两组数组约 887 MiB。场景导入还会产生 USD 碰撞数据、分块临时数组、全图 Warp 射线网格和特权数据。最后 Newton 构建形状与加速结构，MJWarp 初始化还会在主机端向 MuJoCo 注册顶点和面、编译模型、复制 BVH 并创建仿真数据。选择 Newton 碰撞管线仍会经过这些步骤。分成 10 块能绕开 OVPhysX 单网格构建限制，所有块仍同时驻留。

[E11–E13](experiments.md#e13--2026-12-31--按阶段隔离主机内存) 区分了两种影响。相同 2×4 地图从 4 增至 4096 环境，进程峰值从 2877 增至 4270 MiB。同为 4 环境，地图从 2×4 增至 5×10，峰值升至 6499 MiB，其中 5×10 的 MuJoCo 编译前后 RSS 增加 3169 MiB。相同 5×10 换成 Heightfield 后该阶段增量约 1.6 MiB。证据指向大型碰撞网格编译，不能确定 E11 触发全局 OOM 的具体分配点。减少并行数、调低 PPO 批量或调整 GPU 接触容量都不直接消除全图编译成本。

**两条已跑通的诊断路径及原始基准。** [E14](experiments.md#e14--2026-12-31--默认地图与几何对照) 使用相同 4096 环境、24 步、正式调度 2 轮，前两条临时路径均能更新。以下只评估可运行性，不作为优化收益或收敛证据。

| 路径 | 保留项 | 局限及用途 |
|---|---|---|
| 10×40 Heightfield | 全部 400 块、课程、分辨率、航点、原始 Warp 相机和扫描 | 适合全规模接入检查。陡边被重新采样，不能直接用于论文跨沟和台阶通过率对照。 |
| 10×10 原始三角网格 | 10 级难度、每列原始精度、碰撞与视觉同源、四类地形列数 1/3/4/2 | 适合物理行为和限速验证。仅 100 块，随机数消费顺序变化，不能当作原图等价子集。 |
| 10×40 原始三角网格 | 原有复现基准 | OVPhysX 短测已通过。Newton 全量 Mesh 在当前主机上曾 OOM，保留为高内存机器的等价对照。 |

**当前选型。** 采用 §2.2 的单网格。历史高度场在陡边会产生偏差，旧版按行导入无法消除 Newton 汇总后的编译成本。分辨率筛选用的 E18–E20 只覆盖原纵向赛道。恢复侧壁后的主机峰值、显存采样、验证和计时单独记录在 [E22–E23](experiments.md)。相同三角形不代表碰撞引擎与相机共用一份加速结构。

## 3. 训练、标定与评测

1. **策略训练。** [默认运行规模](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/__main__.py#L20-L38) 为 seed 0、4096 环境、50000 轮，每轮每环境 24 个控制步。0–2999 轮由教师驱动，3000–5000 轮使用学生输入生成动作的环境比例线性从 0 增至 1，第 5000 轮起冻结扫描编码器，7000 轮起启用局部和全遮挡课程。学生始终覆盖所有环境，AE 用掩码前深度独立训练。保存实际分组比例、迭代号、地形难度、各项损失和模型摘要。
2. **按地形和难度分层采集干净深度。** 每个“地形 × 难度”组合为一层，例如沟壑第 7 级。均衡采样让少见地形也有干净样本，减少建库时对常见地形的偏向。 使用同一检查点的确定性学生，保留深度相机，关闭遮挡、深度噪声和本体观测噪声。4 类地形 × 10 等级 × 建库/校准两份，共 80 个独立种子任务。每任务默认 16 环境、最多 2000 步，至少结束 8 个回合，用蓄水池分别抽 400/100 张新帧，共 16000/4000 张。按 [采集规则](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/collection.py#L10-L23) 隔离种子，记录源检查点、分层和帧号，缺层或重复种子拒收。 每份输出为深度帧样本和元数据。建库与校准使用独立轨迹，不需要把整条动作轨迹送进 PPO。r3la 控制地图和采集，rsl_rl 消费样本并完成标定。
3. **标定。** 冻结 AE，从建库集选带位置标签的 5000 个向量，在独立校准集拟合 25 个局部阈值。全局两阈值需由同相机预处理、同 AE 的真实全遮挡帧计算。公开 [校准命令](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/__main__.py#L44-L50) 允许外部传值，[VTE 加载](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/vte.py#L93-L113) 要求提供两值。缺数据时可做局部判别与合成遮挡对照，结果须标为替代标定，不能据此宣称完成原论文全局标定。
4. **固定评估。** 锁定模型、标定包、地图生成参数和随机种子。每回合记录场景、起终点、退出原因、用时、拒绝块数、分配给视觉和本体的注意力权重和逐步位置。按训练种子分组输出均值、离散度、成功计数和置信区间。测试轨迹不得参与标定。以下未公开细节均为本项目建议，结果需注明差异。

### 3.1 表 1 的渐进障碍

每类赛道连续放置 10 个同类型、难度递增的障碍，前向指令固定 1 m/s，评测时关闭训练用的平台限速和指令重采样，每种方法每类 512 回合。沟宽最高 0.90 m、平台最高 0.80 m、楼梯级高最高 0.20 m。独立于 18 m 训练块，按赛道长度设置统一时限，公开实际障碍序列与通过线。建议以训练难度函数取 10 个等距难度级，时限取标称通过时间的两倍，先固定再评测。

论文定义 MXD 为归一化前向位移，未详述取样时刻和裁剪。建议主报 $100\operatorname{mean}[\operatorname{clip}((x_{\rm end}-x_0)/(x_{\rm finish}-x_0),0,1)]$，另存最大位移作敏感性分析。Success 为按序通过全部障碍并越过终点且未失败的回合占比。用重置前末位姿，报告 MXD 的回合标准差和成功率的 95% Wilson 区间。

| 论文参考，MXD / Success，% | 沟壑 | 平台 | 楼梯 |
|---|---|---|---|
| TrustLoco | 99.8 / 98.9 | 99.7 / 99.4 | 99.5 / 92.4 |
| Oracle，教师真值潜变量 | 99.8 / 99.6 | 99.9 / 99.8 | 99.9 / 99.9 |
| GD，同一策略强制全遮挡 | 12.4 / 0.0 | 99.4 / 99.3 | 98.4 / 98.0 |

还需并列 CTS（始终一半教师、一半学生）、Extreme Parkour（分阶段蒸馏）和 DreamWaQ（本体基线）。外部对照需记录来源、机器人、训练预算和输入权限，统一地图及终止条件。未取得可比策略的格子标为未测，把文献值单列。重点检查沟壑依赖预瞄、平台仍可依靠本体通过的差异，不预设楼梯全遮挡必然变差。

### 3.2 表 2 的退化与消融

对 [图 3 及表 2](https://arxiv.org/pdf/2612.23745#page=6) 的 Artifact、Sky、Gaussian、Combined 各设 L1/L2/L3。原文未给出完整强度参数、赛道混合和每格样本数。建议沿用三条固定赛道及各 512 回合，分赛道报告并等权汇总。下列数值是可执行的近似协议，需预先冻结并发布样图，不能作为作者参数引用。

| 退化 | 拟议的 L1 / L2 / L3 设置，作用于米制深度 |
|---|---|
| Artifact | 用连片矩形覆盖 5% / 15% / 30% 像素，替换为近端或远端常量，等概率选端点 |
| Sky | 顶部 10% / 25% / 40% 行填最远距离 |
| Gaussian | 独立零均值高斯噪声，标准差 0.02 / 0.05 / 0.10 m |
| Combined | 依序叠加前三项，再对相邻差 >0.2 m 的轮廓做 1 / 2 / 3 px 远端扩张，加标准差 0.5 / 1 / 1.5 px 的高斯模糊 |

在裁剪缩放后、归一化和 VTE 前注入，每帧由场景种子和帧号决定，最终裁回有效测距。统一比较完整方法、绕过 VTE（原退化图全信任）、去掉 TCF（训练等输入的 MLP 融合替代模型）、0/1 Switch（干净训练帧最大重建误差作为整帧阈值）、Extreme Parkour、RENet、KiVi、REAL。保持可共用的权重一致，结构变化的模型重新训练。记录各格 MXD 与 Success 以及与完整模型的配对差。论文 Combined L3 的完整、无 VTE、无 TCF、整帧开关成功率分别为 66.5%、43.8%、59.4%、29.0%。检查严重退化下的完成率差异，均值位移接近不能代替成功判据。

### 3.3 图 4–6 的实机实验设计

记录 Go2-W、Jetson Orin NX、相机外参和推理延迟。图 4 的平台为 0.20、0.45、0.60、0.70、0.80 m，沟宽为 0.50、0.60、0.70、0.80、0.90 m，每条件 20 次独立试验。比较干净、局部遮挡及论文列出的全遮挡条件，保留 MLP、Robot Parkour Learning、Extreme Parkour 对照，未报告的组合不补造。图 5 对齐原始深度、遮罩、拒绝数、视觉与本体注意力以及动作时间戳，区分枝叶、反射、近距失效和完全遮挡。图 6 对照约 500 m、12 分钟异质路面、0.65 m 岩石和中途干预次数。此处只定义记录方式，仿真结果不能替代实机证据。

## 4. 文件边界和实施顺序

下列为迁移后的目标结构，沿用任务 ID `R3la-TrustLoco-Go2W`。沿用 [官方 Go2 的任务层级](/home/sevnce-mr/IsaacLab/source/isaaclab_tasks/isaaclab_tasks/core/velocity/config/go2/rough_env_cfg.py#L39) 和 [agent 配置](/home/sevnce-mr/IsaacLab/source/isaaclab_tasks/isaaclab_tasks/core/velocity/config/go2/agents/rsl_rl_ppo_cfg.py#L12)，按两仓约定增设厂商层。rsl_rl 不导入 Isaac Lab。

```text
src/r3la/tasks/trustloco/
├── __init__.py
├── trustloco_env_cfg.py
├── runner.py
├── mdp/
│   ├── __init__.py
│   ├── __init__.pyi
│   ├── recorders.py
│   ├── commands.py
│   ├── observations.py
│   ├── rewards.py
│   ├── terminations.py
│   ├── events.py
│   ├── curriculum.py
│   └── depth.py
├── terrains/
│   ├── __init__.py
│   ├── __init__.pyi
│   ├── terrain_generator_cfg.py
│   ├── terrain_generator.py
│   ├── mesh_terrains_cfg.py
│   ├── mesh_terrains.py
│   ├── mesh_utils.py
│   └── terrain_importer.py
└── config/
    └── Unitree/
        └── Go2W/
            ├── __init__.py
            ├── parkour_env_cfg.py
            └── agents/
                ├── __init__.py
                └── rsl_rl_ppo_cfg.py
```

| 层级 | 拟变更文件与职责 |
|---|---|
| 任务通用 | `trustloco_env_cfg.py` 定义 ManagerBasedRLEnvCfg、场景、管理器组、课程及回放默认值，机器人和关节选择由子类提供。`mdp/` 实现可复用的控制、航点、深度和奖励项。通用层不硬编码 Go2-W 的关节名、动作数或单帧宽度 |
| 地形 | `terrains/` 定义四类障碍、整图拼接和导入查询。指令、课程、奖励从此处读取稳定编号，深度与扫描共用碰撞表面 |
| Go2-W 特定 | `config/Unitree/Go2W/parkour_env_cfg.py` 绑定机器人、初始姿态、关节顺序、轮映射、接触名称、控制增益、相机外参、传感器和奖励覆盖。`__init__.py` 注册 `isaaclab.envs:ManagerBasedRLEnv`，指定环境与 agent 入口及 default_agent。父包按现有任务发现机制保留初始化文件 |
| Go2-W 训练 | `config/Unitree/Go2W/agents/rsl_rl_ppo_cfg.py` 指定 `frame_width=55`、obs_groups、历史切片约定、网络尺寸、PPO 与课程参数。启动时断言环境形状和算法配置一致 |
| 资产与依赖 | `src/r3la/assets/assets/robots/go2w.py` 定义可独立复用的模型资产及转换参数，生成文件留本地缓存。`pyproject.toml` 和 `uv.lock` 隔离训练依赖 |
| 数据与评测 | `scripts/trustloco/collect.py`、`calibrate.py`、`evaluate.py` 负责分层采集、调用算法库标定和固定赛道消融评估 |
| 测试 | `tests/test_registration.py`、`tests/trustloco/` 覆盖任务发现、历史顺序、子步延迟、终止与奖励同帧、重置、传感器及赛道指标。算法测试归 rsl_rl |

**修订 3 的实施基线**

1. 先移出 Course 的相机、地形查询、接触与记录职责。在 `TrustLocoEnvCfg` 统一装配记录项，`runner.py` 与 `evaluate.py` 改读 RecorderManager 和场景。固定轨迹检查末点同帧、失败优先、前进后退峰值、禁用课程、局部重置、新帧边界和反复读取。分别注入只在历史索引 0、1、4 出现的接触，只有 0 和 4 触发滤波。
2. 将域参数和控制步差分移到事件与奖励项，再替换 `actions.drive`，移除无调用的 `mdp/actions.py`。验证 16 轴单轴脉冲、默认姿态、超限目标、增益标签、限幅力矩及首步。分别固定延迟 0…4，在历史充分后施加阶跃，确认每控制步实际更新四次、腿轮同延迟、重置只影响指定行。不能沿用逐控制步随机化的旧断言。
3. 同步切换策略列顺序、原生观测项与两仓宽度。用带编号的字段验证误差和速度未互换、轮角屏蔽、上一动作、超界裁剪及 11 帧顺序。对照算法方案 §7，重跑独立学生、短调度、同规格续训、采集与评测。旧检查点不迁移，新模型重新采集与标定。

| 阶段 | 建议放行条件与留存证据 |
|---|---|
| 0 · 依赖和资产 | 从新环境验证实际导入路径和任务发现，导出关节、质量、惯量、碰撞与相机外参清单，检查 16 轴一一对应 |
| 1 · 环境 | 固定种子小批量 reset 和随机动作，核验 11 帧顺序、部分重置、最后航点当步成功、重采样边界和奖励 dt。逐子步回放腿轮力矩，逐奖励项与原公式对照。验证平墙深度、悬崖扫描、异步重置、无 NaN。先在平地检查闭环前进，再上四类地形 |
| 2 · 算法接入 | 算法专项的固定张量、梯度归属、角色边界、掩码和断点测试通过。用短调度跑完三个阶段，逐步验证 24 步与 5 步节拍错位，检查点回放只提供部署输入 |
| 3 · 正式训练与标定 | 恢复原调度和规模。记录每类地形等级、重置原因、掩码实际比例、蒸馏误差、KL、吞吐和峰值显存。检查 80 份采集、模型摘要、独立校准种子与全局阈值出处 |
| 4 · 实验 | 交付表 1、表 2 逐回合数据和汇总，标出未测基线、替代标定及参数差异。按图 4–6 单列实机证据状态。每阶段检查 diff 并在两仓运行 `pre-commit run --all-files` |

**如何判定复现结果。** 建议把机制正确、协议覆盖、定量结果分开验收。机制按上述不变量逐项判定。协议缺格和未取得的实机标定明确列为未完成。定量复现先报告每个方法相对论文的百分点偏差和区间，预先约定可接受偏差、种子数量和近似协议后再判达标。不得把作者的成功率或本稿建议直接设成用户批准的阈值。

**资源和风险。** 4096×24 个样本的 825 维 FP32 价值输入约 309.4 MiB，仅计组成该输入的字段。若为每个控制步另存完整深度，单独增加约 1.71 GiB。8 帧视觉窗口的原图约 584.4 MiB，尚不含 CNN 激活、仿真及优化器。以视觉时刻为单位组织有序样本，先用小批验证可行性。物理差异优先排查接触、轮子方向和子步时延，视觉差异先核对光轴和历史边界。此处为容量估算，未开展优化。若后续进入优化，须先明确主指标和阈值，同机同配置、输入、精度、预热和测量窗口比较耗时、峰值显存和梯度正确性。

### 原生训练入口与功能对照

训练直接使用 [Isaac Lab 的 RSL-RL 后端](/home/sevnce-mr/IsaacLab/source/isaaclab_rl/isaaclab_rl/entrypoints/backends/train_rsl_rl.py)。[注册项](../../../src/r3la/tasks/trustloco/config/Unitree/Go2W/__init__.py) 指定默认库 `rsl_rl`，[agent 配置](../../../src/r3la/tasks/trustloco/config/Unitree/Go2W/agents/rsl_rl_ppo_cfg.py) 选择任务 Runner、TrustLocoPPO 和 TrustLocoActor。原生 [Runner 工厂](/home/sevnce-mr/IsaacLab/source/isaaclab_rl/isaaclab_rl/entrypoints/backends/runner_rsl_rl.py) 可直接解析类路径，因此删除了独立训练脚本。

| 能力 | 入口及行为 |
|---|---|
| 参数与配置 | 由 `isaaclab train` 解析 `--task`、`--device`、`--num_envs`、`--max_iterations` 和 `--seed`。地图与课程以 `env.*` 和 `agent.*` 覆盖。MLP 消融使用 `agent.algorithm.mlp_fusion=true` |
| 时钟和课程 | 关闭 Runner 默认的随机初始回合长度，保留完整首回合。默认 24 步，教师到学生的调度边界为 3000 和 5000，掩码从 7000 开始。短训练使用 1×4 地图及 0、2、3 三个边界 |
| 地形与物理 | 默认 Newton MJWarp，`--physics ovphysx` 切换对照。显式地图种子优先，否则沿用 Isaac Lab TerrainGenerator 的 NumPy 全局状态取种方式，记录实际种子 |
| 可视化与视频 | `MultiBackendVisualizerCfg` 默认无后端，`--viz viser` 选本机回环地址。原生 `--video` 支持录制长度、间隔和来源，未指定可捕获的可视化后端时默认使用无窗口 Newton。策略深度仍来自网格射线 |
| 日志 | 原生清单、环境和算法 YAML 替代旧配置 JSON。默认 TensorBoard，其他日志后端沿用原生依赖与鉴权。本地 Git 快照覆盖 r3la、rsl_rl 和 Isaac Lab。保留逐轮 `updates.jsonl` |
| 检查点 | 继承 OnPolicyRunner 的训练和保存逻辑。使用 `--checkpoint` 选择文件、目录或最近匹配运行。默认恢复优化器，可用 `--no-resume_optimizer_state` 只重置优化器。续训从保存轮次加一开始，检查 `iter + 1 == trustloco.completed` |
| 多 GPU | 原生入口能解析 `--distributed`，现有 TrustLocoPPO 明确拒绝分布式和混合精度。独立辅助网络与优化器尚未实现多卡同步，当前只支持单设备 FP32 |
| 采集和评估 | [公共回放代码](../../../scripts/trustloco/common.py) 只创建单列场景并加载 actor 与辅助网络。由检查点识别 TCF 或 MLP，继续使用独立的采集、标定和逐级评估协议 |

[TrustLocoRunner](../../../src/r3la/tasks/trustloco/runner.py) 通过 `iteration_callbacks` 在原生日志写入前补充课程等级、退出计数、控制吞吐和 CUDA 峰值，同时将损失和统计写入 JSONL。它还校验本地包提供者及续训计数。原生 `--external_callback` 用于入口注册阶段，无法接收逐轮损失。该适配不接管采样、更新、保存或仿真生命周期。原生训练设置 Torch 后端标志，重跑时不保证与旧脚本逐位相同。

### 4.1 迁移实现与验证

- [任务 MDP](../../../src/r3la/tasks/trustloco/mdp/__init__.pyi) 用 `lazy_export()` 加载本地项，未命中的名称回退到 `isaaclab.envs.mdp`。通用配置和机器人配置统一引用任务 mdp。保留用户的嵌套观测组。
- 两端分进程做四环境重置、动作、轮地接触、摩擦及观测检查。默认后端按 10×40、4096 环境、24 步至少执行两轮，检查内存、损失及视觉窗口。覆盖范围与限制见[实验记录](experiments.md)。
- Profiling 区分求解器初始化、采样、PPO、历史与速度监督、AE 及 TCF。按是否凑齐 8 帧分组，不能用单轮代表平均训练成本。只分析 Warp、内核融合与 CUDA Graph 可行性。未更改计算路径或算法。
- 论文规模训练、标定、真实滑移与通过率对照仍需独立验证。后续性能优化须单独约定指标与阈值。

### 4.2 性能判断

本机 5 轮计时平均 5.32 s，其中物理步进 2.40 s，深度约 0.52 s，视觉自编码器和时序融合更新合计约 1.61 s。物理已经使用 Warp 和图回放。普通观测、命令、奖励及终止只占全轮约 1.1%。进一步判断应先区分三角形碰撞归约、相机射线和视觉前反向。分项、同步重叠和限制见 [E23](experiments.md)。
