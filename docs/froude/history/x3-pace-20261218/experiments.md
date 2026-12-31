# X3mini 两项目只读核对

2026-12-18。r3la 采用 X3mini 基础配置（原路径 `../../../src/r3la/assets/assets/robots/sevnce.py`）及 Flat 适配（原路径 `../../../src/r3la/tasks/velocity/config/Sevnce/x3mini.py`）。PACE 采用基础配置（原路径 `/home/sevnce-mr/pace-sim2real/src/pace_sim2real/assets/assets/robots/sevnce.py`）、X3mini 辨识任务（原路径 `/home/sevnce-mr/pace-sim2real/src/pace_sim2real/tasks/pace/config/x3mini/env_cfg.py`）和物理预设（原路径 `/home/sevnce-mr/pace-sim2real/src/pace_sim2real/tasks/pace/pace_sim2real_env_cfg.py`）。[实验口径](decisions.md)

## 资产和执行器

对两个 assets/data/robots/sevnce/x3mini 目录逐文件计算 SHA-256，相对路径与摘要完全一致，各 56 个文件。解析两个 sevnce.py 中 SEVNCE_X3MINI_CFG 的 Python 语法树，spawn 和 actuators 两项完全相同，差异在 init_state。

- 两边使用同一份 USD 模型，整机质量 121.65634 kg，每轮 0.7 kg，外圆柱半径 0.1005 m。轮关节均沿局部 +Y 轴旋转。USD 主惯量按主轴四元数投影至轮轴，得到质心处 0.00344374014 kg·m²，加平行轴项 2.11×10⁻⁸，得到每轮 J = 0.00344376124 kg·m²。URDF 的 iyy 和 MJCF 的 fullinertia 第二项均为 0.00344374。
- MJCF 标定模型（原路径 `/home/sevnce-mr/pace-sim2real/src/pace_sim2real/assets/data/robots/sevnce/x3mini/mjcf/x3mini_calibration.xml`）第 230、286、342、398 行附近均写 armature=0.1、damping=4.5、frictionloss=0.05。两项目的基础配置都从 USD 加载，未使用这些 MJCF 设置。USD 轮关节的原始 drive damping 字段为 0.25，基础轮驱动另有显式配置的 Kd。
- 腿关节依次为 LF、RF、LH、RH，每腿 HAA、HFE、KFE，末尾四轮同序。PACE 记录及 r3la 策略顺序相同。r3la 为适配 M20 反转动作及相应观测的符号，轮动作 +1 转为约 −4.622 rad/s，腿动作为相对站姿偏移。PACE 按绝对腿角、绝对轮速输入，不做该符号变换。

| 项目 | r3la 基础配置 | PACE 基础配置 | PACE 辨识任务当前工作树 |
|---|---|---|---|
| 根高度 | 0.61793 m | 0.29 m | 1.0 m，固定基座 |
| 腿初始角 | 左右 HAA −0.10/+0.10，前后 HFE +0.60/−0.60，KFE −1.10/+1.10 | HAA 0，前后 HFE +1.46/−1.46，KFE −2.51/+2.51 | 拟合用参考初帧和偏置，初始轮速来自记录 |
| 驱动 | 腿 IdealPD，轮隐式 | 同左 | 16 关节 PaceDCMotor，支持延迟和编码器偏置 |
| 腿 Kp / Kd | 1200 / 10 | 同左 | HAA 450 / 30，HFE、KFE 250 / 10 |
| 轮 Kp / Kd | 0 / 20 | 同左 | 0 / 4，HEAD 为 0 / 2 |
| 电机力矩上限 HAA/HFE/KFE/轮 (N·m) | 171/171/255/30 | 同左 | 同左，另有饱和力矩 200/200/300/45 |
| 电机速度参数 (rad/s) | 5.1/5.1/6.8/25.5 | 同左 | 6/6/8/30 |
| 关节力矩及速度字段 | 180/180/260/30 N·m，6/6/8/30 rad/s | 同左 | 替换执行器后未单独指定这两项 |
| 关节摩擦和 armature | 均显式为 0 | 同左 | 按拟合向量逐关节写入，另拟合黏性阻尼 |
| 物理与动作周期 | X3mini Flat 回放 5.161 / 20.644 ms | 基础资产不指定 | 2 / 2 ms，默认 Newton MJWarp 两个子步，也可选 PhysX |

r3la [F 组](../../research/x3mini-wheel-stability/experiments.md)只在实验配置改为腿 300.6255 / 7.7575、轮显式 0 / 2.32725，原始 F 的 armature 仍为 0。匹配惯量是另选的实验分支（原路径 `../../../scripts/check_wheel_stability.py`），未修改默认资产。

## 运行时辨识结果

PACE 任务设置 armature 搜索范围 [0.00001, 1.5] kg·m²。拟合时由 cma_es.py（原路径 `/home/sevnce-mr/pace-sim2real/src/pace_sim2real/optim/cma_es.py`） 第 451 行附近写入。回放通过 fit_replay.py（原路径 `/home/sevnce-mr/pace-sim2real/src/pace_sim2real/utils/fit_replay.py`） 的参数名映射和 trajectory_simulation.py（原路径 `/home/sevnce-mr/pace-sim2real/src/pace_sim2real/utils/trajectory_simulation.py`） 第 211 行附近写入。拟合参数 damping 写入关节黏性摩擦，独立于 PD 的 Kd。

从 best_results（原路径 `/home/sevnce-mr/pace-sim2real/logs/pace-sim2real/Isaac-Pace-Sevnce-X3mini-v0/best_results`） 下的 best_result_001.pt、002、003 读取。每份 SHA-256 均与对应机器的 isaacsim_4096_*_largerbound_range_0.3 原始 best_result.pt 相同。以 torch.load 的 weights_only=True、CPU 模式读取，按 parameter_names 和 params 配对，按 wheel_order 选择 armature:LF_WHEEL 等字段。三份均为 PhysxCfg，dt 为 2 ms。以下惯量均为 kg·m²。

| 机器 | LF | RF | LH | RH | 延迟 |
|---|---:|---:|---:|---:|---:|
| 001 | 0.015768 | 0.015835 | 0.021428 | 0.021401 | 4 ms |
| 002 | 0.010794 | 0.010213 | 0.017581 | 0.018608 | 6 ms |
| 003 | 0.015635 | 0.014494 | 0.023355 | 0.022706 | 4 ms |
| 分轮中位数 | 0.015635 | 0.014494 | 0.021428 | 0.021401 | — |

12 个 A 的整体中位数为 0.016708，范围 0.010213～0.023355。加 J 后总惯量中位数为 0.020151，范围 0.013656～0.026799。轮黏性阻尼约 0.000011～0.070072，静摩擦 0.402～0.850 N·m，动摩擦按各自比率计算为 0.355～0.727 N·m。三份结果的腿 armature 也非零，HAA 约 0.764～0.946，HFE 约 0.232～0.469，KFE 约 0.373～0.459。

同一台 002 的另一条原幅值 motor_test_0.1_4_pd_250_10 记录，核对三个 config.pt 的期望与实测腿角、轮速四个张量均完全一致。该组与上表的 range_0.3 分开比较。

| 运行目录 | LF | RF | LH | RH | 延迟 |
|---|---:|---:|---:|---:|---:|
| newton_4096_002 | 0.016663 | 0.015972 | 0.020263 | 0.023150 | 4 ms |
| isaacsim_2048_002 | 0.017772 | 0.017043 | 0.021378 | 0.023775 | 4 ms |
| isaacsim_2048_002_largerbound | 0.022145 | 0.021685 | 0.025394 | 0.026340 | 2 ms |

拟合结果受辨识条件影响。后端、候选数量、边界或延迟等存在差异，不能将全部差异归因于某一因素。未选用正在进行的批次作为稳定标定值。

## 对 F 组的含义

按上次显式轮单自由度近似 α = Kd·h/(J+A)，保留 F 组 Kd=2.32725、h=5.16091 ms，代入三机 12 个 A 时，α 约 0.448～0.879。该计算仅用于估算，未在本次加载 PACE 参数回放。此前两项同时匹配得到的 J=0.011422、A=0.009737、总和 0.021160 来自 M20 的 mL² 缩放。总量接近 PACE 归档中位数，分项相差明显。迁移辨识值应以实际 USD 的 J 为基准，避免叠加虚拟放大的 J。

PACE 已有惯量数据，用户提供的 0.01 无需作为缺失值代入。若指 A，原轮总量约 0.013444，α≈0.893。若指 J+A，则对应 A≈0.006556，α≈1.201。若指轮体 J，不能直接写入 armature。以上均为条件估算，未改变任何配置。
