# TrustLoco 在 Isaac Lab 3.x 的复现方案

2026-12-31 · 修订 2 评审稿 · [已确认范围](requirements.md) · [源码核对与检查记录](experiments.md) · [设计取舍](decisions.md)

**建议从 Go2-W 单一任务开始，在同一轮 PPO 中同时训练共享策略、教师编码器和学生分支。** 采用 Isaac Lab 的 `ManagerBasedRLEnv`，环境只提供一组本体时序观测，训练器从中拆出当前帧和历史窗口。训练时用已知掩码教会策略如何处理缺失深度。部署前另用干净轨迹建立视觉记忆库，再用遮挡数据标定全局拒绝阈值。只完成 PPO 训练还不能验证抗视觉退化能力。

配套文档位于同级工作树的 [rsl_rl 算法专项方案](../../../../rsl_rl/docs/issues/trustloco/technical-design.md)。跨仓链接以两个仓库同级检出为前提。已用 CPU 验证时序拼接与切片，见[实验记录 E04](experiments.md)。未运行仿真、训练或实机试验。论文数值是对照数据，后续验收建议尚待评审。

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
- rsl_rl 本地 `main@ed23648`。以 `rsl-rl-lib 6.1.0` 为目标。不能把作者仓库中的同名包放入 Python 搜索路径。详见 [本地 API 核对](../../../../rsl_rl/docs/issues/trustloco/experiments.md)。
- [项目配置](../../../pyproject.toml) 使用 Python 3.12 和相邻的 `../IsaacLab`。本机检查的是 `/home/sevnce-mr/IsaacLab`，VERSION 为 3.1.0，提交 `618b1d3`。工作树父目录目前没有该相邻目录。实施时先在工作树父目录映射到经核对的 Isaac Lab 检出，保持相对路径可用，单独创建环境，不修改 Isaac Lab。
- [锁文件](../../../uv.lock#L5389) 和本机 Isaac Lab 根 pyproject 都依赖 `rsl-rl-lib-extras==6.1.0.0`。建议在 r3la 专用 uv 环境排除该发行包，显式依赖本地可编辑的 `../rsl_rl`，重锁并检查解析结果。启动前打印解释器、两个包的 `__file__`、版本和提交，断言只装一个提供 `rsl_rl` 的发行包，验证 `resolve_callable`、wrapper、模型与任务自动发现。若 extras 专属入口导致导入失败，先定位依赖链，必要时用独立训练入口直接构造标准 runner 并延迟可选导入。禁止悄悄回退到 dev 分支或让两个包互相覆盖。
- 首选 `physics=ovphysx`。参照本机 [速度任务公共配置](/home/sevnce-mr/IsaacLab/source/isaaclab_tasks/isaaclab_tasks/core/velocity/velocity_env_cfg.py#L379) 和 [Go2 注册](/home/sevnce-mr/IsaacLab/source/isaaclab_tasks/isaaclab_tasks/core/velocity/config/go2/__init__.py#L15) 组合管理器项。原版单类调用顺序需要显式对齐，当前没有必须自写 step 的功能。后端可用性、接触及子步一致性待实测。Newton 只作单独验证的备选。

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
| `policy` | 627。11 帧 × 57，旧到新展平。每帧含机体系角速度 ×0.25 的 3 维、roll/pitch 2 维、航向误差 1 维、前向指令 1 维、预留 2 维、关节偏差 16 维、关节速度 ×0.05 的 16 维、上一原始动作 16 维 | 训练器从最后一帧取当前量，前 10 帧给 Hist，前 10 帧中的末 5 帧给 TCF。轮关节位置误差恒零 |
| `scan` | 176。航向对齐的 16×11 高程差 | 教师、critic、蒸馏目标 |
| `velocity` | 3。机体系真实线速度 ×2 | 仅 critic 和速度估计监督 |
| `priv` | 41。质量增量及质心偏移 4、摩擦 1、两组增益相对变化 16+16、滤波接触减 0.5 的 4 维 | 教师上下文和 critic |
| `depth`、`frame_new` | 55×85 和布尔标志 [1]。非新帧保留最近值，标志决定是否消费 | 学生及独立 AE，不进标准 PPO 存储 |
| `terrain_id` | 整数 [1]，仅训练掩码课程识别 gap | 不进入网络或部署接口 |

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

按 [上游观测](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L958-L1022)，当前帧先与旧历史拼接，之后才写入历史。为对齐这一时序，建议以 11 帧为主实验。rsl_rl 将 `policy` 整形为 [N,11,57]，当前为 `frames[:, -1]`，历史为 `frames[:, :-1]`。已有最后一帧，无需环境重复输出或维护第二个历史缓存。切片在调用 PPO 前完成，末步价值计算和部署沿用同一取法。

| 输入约定 | 当前 / Hist / TCF | critic 组装 |
|---|---|---|
| 主实验，对齐源码时间窗 | t / t−10…t−1 / t−5…t−1 | 当前 57 + 扫描 176 + 真实线速度 3 + 环境参数 41 + 旧历史 570 = **847** |
| 对照，按论文历史定义并去重 | t / t−9…t / t−4…t | 整段本体 570 + 扫描 176 + 真实线速度 3 + 环境参数 41 = **790** |

[论文式 3](https://arxiv.org/pdf/2612.23745#page=3) 给出符号结构，未规定总宽度。790 是本项目保留源码特权字段并去重的建议。847 可由 [环境配置](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w_config.py#L14-L30)、[runner 传参](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/rsl_rl/runners/on_policy_runner.py#L63-L69) 和 [critic 首层](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/rsl_rl/modules/actor_critic.py#L263-L274) 直接核对。两条路径均保留 actor 的 57+32+3+20=112 维输入。式 2 未单列线速度估计，源码另以当前本体估计三轴实际速度。指令只表示目标速度，无法代替打滑等情况下的实际运动。两种角色均用估计值，真值只给 critic 和监督。各组沿用原尺度，低维实数裁至 ±100，不再在线归一化。

**重置与泄露检查。** 本机管理器会用首个样本回填整段历史。上游将历史清零，在输出后以 `episode_length_buf <= 1` 决定是否重复写入当帧。主实验暂用管理器回填，单独报告回合起始差异，不能宣称重置逐帧等价。若要严格回放源码，需按回合步号校正起始窗口，不能只改历史长度。上游本体第 8、9 个量是地形真值标志，主实验从训练起置零，另作开启标志的仿真对照。航向误差由可提供的目标航向与机体航向计算，不暴露隐藏障碍坐标。窗口、标志和填充策略写入配置，训练与评估使用相同设置。

## 2. Go2-W 仿真与控制

### 2.1 资产和时钟

使用 [含相机组件的 Go2-W URDF](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/resources/robots/go2w_30_unitree/urdf/go2w.urdf)，记录转换器、源文件摘要、固定关节合并策略、轮惯量及碰撞体。按 [上游声明](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/NOTICE.md) 保留模型来源与对应许可。作者新增代码的 [许可](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/LICENSE) 标明 CC BY-NC 4.0。计划按算法和接口独立实现，引用或移入任何代码及资产前分别核对来源和适用条件。

- 按 FL、FR、RL、RR 各自 hip、thigh、calf、foot 建立 16 个关节名到仿真索引的双向映射，用单轴脉冲验证正方向与轮转向。原版 16 维动作不重排，接触特征另按原足端顺序做 `[1,0,3,2]` 置换。须先核对导入后的足端名。姿态按 XYZW，使用 Isaac Lab 支持的索引写接口，避免对 ProxyArray 切片赋值。
- [配置](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w_config.py#L101-L156) 和 [力矩实现](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L1306-L1346) 给出物理步 5 ms，每动作 4 个子步。腿初值为 (0, 0.8, −1.5) rad，轮初值零。`ActionTerm.process_actions` 留存原始动作后裁至 ±20，wrapper 不重复裁剪。`ActionTerm.apply_actions` 每子步重算下式并按 URDF 限幅，关闭重复的隐式驱动。轮附加 armature 为 0.001。

$$
\tau_{\rm leg}=40 k_p(q_0+0.25a-q)-k_d\dot q,\qquad
\tau_{\rm wheel}=0.5 k_d(10a-\dot q).
$$

- [域随机化](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/base/legged_robot_config.py#L298-L318) 包括摩擦 0.125–1.5、附加质量 0–3 kg、质心各轴 ±0.05 m、两组增益系数 0.8–1.2，每 12 s 扰动水平速度至 ±0.5 m/s 范围。初始基座高 0.5 m 加地形原点，初始关节位置乘 0.75–1.25，关节速度清零。保持机体参数与特权标签一致。[入口](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/trustloco/config.py#L15-L19) 关闭 action_delay，但 [子步延迟](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L155-L212) 仍开启，每环境每控制步随机前 0–4 个子步使用上一裁剪动作。
- 采用 [原版深度几何](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/utils/warp_depth.py#L20-L69)。在碰撞地形的同一三角网上用 Warp 投射，局部相机 (0.31, 0, 0.09) m，位置在半径 2 mm 球内扰动，俯角 8°–12°，水平视场 87°。每 5 个控制步生成一次 106×60 深度，取射程乘光轴余弦，未命中填远端。按 [预处理](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L493-L513) 去底部两行、裁至 0–2 m、双三次插值至宽 85 高 55，正深度除以 2 再减 0.5。双三次可轻微越界，−1 专用于拒绝区。用正对墙的中心和边缘像素排查射程误当轴向深度。
- [扫描](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L2609-L2649) 横纵步长 0.15 m，x 从 −0.45 到 1.80 m，y 从 −0.75 到 0.75 m。查高度网格当前、右邻及上邻三点最小值，输出 `clip(base_z − 0.3 − height, −1, 1)`。critic 每控制步读当前几何，教师地形潜变量与深度同步刷新。

### 2.2 地形、指令与重置

依据 [地形生成](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/utils/terrain.py#L472-L529)、[环境配置](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w_config.py#L250-L345) 及 [课程更新](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L1651-L1703)。训练地图为 10 行 × 40 列，单块 18×4 m，边界 5 m，水平/垂直分辨率 0.05/0.005 m，叠加原版粗糙度。列按类型分层分配，初始等级 0–5，难度 $d=i/9$。每块输出碰撞网格、采样高度、边缘掩码、起点、航点及有效数量。

| 类型和占比 | 训练几何与指令 |
|---|---|
| 平地 10% | 每 2 s 重采样，航向在 ±1.2 rad，靠近边界禁止向外。进度用从起点到终点的最大前向距离占比 |
| 平台 30% | 高度 $0.03+0.77d$ m，前向指令另采 0–0.8 m/s，低于 0.3 时置零，边缘保护区下限 0.5 m/s |
| 沟壑 40% | 间隙 $0.10+0.80d$ m，深 0.5–1 m，前向速度至少 0.5 m/s。训练掩码对 gap 保持全可见 |
| 楼梯 20% | 每组 3 级，级高 $0.04+0.16d$ m，踏面 0.26–0.34 m，组间距 0–1 m |

[指令实现](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L1218-L1304) 在默认关闭指令课程时取 max_ranges，普通前向速度 0–1 m/s，≤0.2 置零。非平地每 6 s 重采样，航向指向当前航点，误差每 5 步刷新。到点半径 0.2 m，按上游累计命中时间大于 0.1 s 推进，最后一点命中即完成。非平地距起点的平面位移超过指令速度乘 20 s 的 80% 则升级，低于 40% 则降级。平地最大进度 ≥90% 升级，<40% 降级。超出顶级后随机重选，底部限零。

[终止](https://github.com/ShengqianChen/TrustLoco/blob/4577e8b0b90489a41b6d6d53b88e67a1334ce349/legged_gym/envs/go2w/go2w.py#L812-L846) 分开记录基座接触力超过 1 N、绝对 roll 或 pitch 超过 1.5 rad、世界高度低于 −0.25 m、时间到、赛道成功。训练沿用原版将成功与时限归入截断，失败归入终止，同时发生优先失败。原版时长判断为步数严格大于 20 s 对应的 1000 步，边界测 999/1000/1001。`is_finite_horizon=False` 让 wrapper 给出 `time_outs`，回报沿用 PPO 的当前价值补偿。评测在重置前单独保存成功、越界和位移，超时未完成算失败。

### 2.3 管理器执行顺序

依据本机 [环境步进](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/envs/manager_based_rl_env.py#L209-L274) 与 [按行重置](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/envs/manager_based_rl_env.py#L370-L408)。每一步按以下顺序组织，优先保留框架默认循环。

1. **动作与物理。** [ActionTerm](/home/sevnce-mr/IsaacLab/source/isaaclab/isaaclab/managers/action_manager.py#L32-L51) 每控制步保存新旧动作并抽取一次延迟，每物理子步按本步子步序号选择动作并重算力矩。首次验证禁用该项的图捕获，记录实际执行次数，检查后端接管 decimation 时仍有四次有效控制。接触传感器绑定真实足端、基座和受罚部位。
2. **终止与奖励。** 航点状态由自定义 CommandTerm 持有。成功终止项读取物理步后的位姿，调用按 `common_step_counter` 去重的进度更新，计算到点、计时、当前目标和最大进度。奖励与课程复用同一结果，碰撞和超时等独立判据不依赖各项内部顺序。这样避免等到命令管理器更新才发现越线。奖励以本步执行时的速度指令为准，与上游在奖励前重采样的边界差异需专测。
3. **重置。** 重置前保留结果、位置和退出原因。课程项读取旧回合进度并更新地形原点，reset 事件按索引写入机器人状态和相机偏移。各管理器仅清空结束行，重建该行航点、动作、接触、航向与历史。startup 事件负责机体和摩擦随机化，interval 事件负责推扰。禁止在 reset 中额外推进全批物理。
4. **命令、传感器与观测。** 命令项为下一控制步重采样及更新航向，不再次累计进度。深度项和新帧标志共用一个视觉时钟，首次全局重置生成首帧，其后每 5 步刷新，重复读取保持不变。局部重置清除旧深度，若未到新帧，算法清空该行潜变量并累计 done 到下次 GRU。历史只由管理器 `compute(update_history=True)` 追加，普通读取不改变历史。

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

下列均为后续拟变更，任务 ID 暂定 `R3la-TrustLoco-Go2W`。沿用 [官方 Go2 的任务层级](/home/sevnce-mr/IsaacLab/source/isaaclab_tasks/isaaclab_tasks/core/velocity/config/go2/rough_env_cfg.py#L39) 和 [agent 配置](/home/sevnce-mr/IsaacLab/source/isaaclab_tasks/isaaclab_tasks/core/velocity/config/go2/agents/rsl_rl_ppo_cfg.py#L12)，按两仓约定增设厂商层。rsl_rl 不导入 Isaac Lab。

```text
src/r3la/tasks/trustloco/
├── __init__.py
├── trustloco_env_cfg.py
├── mdp/
│   ├── __init__.py
│   ├── actions.py
│   ├── commands.py
│   ├── observations.py
│   ├── rewards.py
│   ├── terminations.py
│   ├── events.py
│   ├── curriculum.py
│   ├── terrain.py
│   └── depth.py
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
| 任务通用 | `trustloco_env_cfg.py` 定义 ManagerBasedRLEnvCfg、场景、管理器组、课程及回放默认值，机器人和关节选择由子类提供。`mdp/` 实现可复用的控制、航点、地形、深度和奖励项。通用层不硬编码 Go2-W 的关节名、动作数或 57 维宽度 |
| Go2-W 特定 | `config/Unitree/Go2W/parkour_env_cfg.py` 绑定机器人、初始姿态、关节顺序、轮映射、接触名称、控制增益、相机外参、传感器和奖励覆盖。`__init__.py` 注册 `isaaclab.envs:ManagerBasedRLEnv`，指定环境与 agent 入口及 default_agent。父包按现有任务发现机制保留初始化文件 |
| Go2-W 训练 | `config/Unitree/Go2W/agents/rsl_rl_ppo_cfg.py` 定义 obs_groups、历史切片约定、网络尺寸、PPO 与课程参数。启动时断言环境形状和算法配置一致 |
| 资产与依赖 | `src/r3la/assets/assets/robots/go2w.py` 定义可独立复用的模型资产及转换参数，生成文件留本地缓存。`pyproject.toml` 和 `uv.lock` 隔离训练依赖 |
| 数据与评测 | `scripts/trustloco/collect.py`、`calibrate.py`、`evaluate.py` 负责分层采集、调用算法库标定和固定赛道消融评估 |
| 测试 | `tests/test_registration.py`、`tests/trustloco/` 覆盖任务发现、历史顺序、子步延迟、终止与奖励同帧、重置、传感器及赛道指标。算法测试归 rsl_rl |

| 阶段 | 建议放行条件与留存证据 |
|---|---|
| 0 · 依赖和资产 | 从新环境验证实际导入路径和任务发现，导出关节、质量、惯量、碰撞与相机外参清单，检查 16 轴一一对应 |
| 1 · 环境 | 固定种子小批量 reset 和随机动作，核验 11 帧顺序、部分重置、最后航点当步成功、重采样边界和奖励 dt。逐子步回放腿轮力矩，逐奖励项与原公式对照。验证平墙深度、悬崖扫描、异步重置、无 NaN。先在平地检查闭环前进，再上四类地形 |
| 2 · 算法接入 | 算法专项的固定张量、梯度归属、角色边界、掩码和断点测试通过。用短调度跑完三个阶段，逐步验证 24 步与 5 步节拍错位，检查点回放只提供部署输入 |
| 3 · 正式训练与标定 | 恢复原调度和规模。记录每类地形等级、重置原因、掩码实际比例、蒸馏误差、KL、吞吐和峰值显存。检查 80 份采集、模型摘要、独立校准种子与全局阈值出处 |
| 4 · 实验 | 交付表 1、表 2 逐回合数据和汇总，标出未测基线、替代标定及参数差异。按图 4–6 单列实机证据状态。每阶段检查 diff 并在两仓运行 `pre-commit run --all-files` |

**如何判定复现结果。** 建议把机制正确、协议覆盖、定量结果分开验收。机制按上述不变量逐项判定。协议缺格和未取得的实机标定明确列为未完成。定量复现先报告每个方法相对论文的百分点偏差和区间，预先约定可接受偏差、种子数量和近似协议后再判达标。不得把作者的成功率或本稿建议直接设成用户批准的阈值。

**资源和风险。** 4096×24 个 FP32 的 847 维状态约 317.6 MiB。若为每个控制步另存完整深度，单独增加约 1.71 GiB。8 帧视觉窗口的原图约 584.4 MiB，尚不含 CNN 激活、仿真及优化器。以视觉时刻为单位组织有序样本，先用小批验证可行性。物理差异优先排查接触、轮子方向和子步时延，视觉差异先核对光轴和历史边界。此处为容量估算，未开展优化。若后续进入优化，须先明确主指标和阈值，同机同配置、输入、精度、预热和测量窗口比较耗时、峰值显存和梯度正确性。
