# M20 奖励无量纲化实施方案（待实现）

## 目标与尺度

参考 AnyTO [规格](https://github.com/fan-ziqi/anymotion/blob/5c5a24ddf89998cc13be3d249146c6f9efbb98b3/anyto/unified/spec.py) 和 [编译器](https://github.com/fan-ziqi/anymotion/blob/5c5a24ddf89998cc13be3d249146c6f9efbb98b3/anyto/unified/compiler.py#L138-L140)。采用其名义高度、质量、重力构造特征尺度的做法。M20 保留原有求和方式、奖励符号和相对偏好。AnyTO 的轨迹优化权重与 RL 奖励没有逐项对应关系。

建议固定 L=0.58 m（资产默认根高度，需核实落地后名义站姿），m=34.49144 kg（USD 刚体质量之和），g=9.81 m/s²（实施时核对场景）。停用的高度目标 0.40 m 不作为尺度。固定参考值可避免随机负载或瞬时蹲伏改变奖励。测试时从资产复核常数，训练时无需逐步查询。

| 量 | 尺度 | 参考值 |
|---|---|---:|
| 时间 | T=√(L/g) | 0.243153 s |
| 线速度 | V=L/T | 2.385330 m/s |
| 角速度 | Ω=1/T | 4.112638 rad/s |
| 角加速度 | A=1/T² | 16.913793 rad/s² |
| 力 | F=mg | 338.361026 N |
| 力矩 | M=FL | 196.249395 N·m |

第一版采用等价换算。对输出尺度 S，令 r*=r/S，w*=w·S，因此新权重与新奖励的乘积与原贡献相等。平方项用尺度平方。保留 RewardManager 的 step_dt、课程、折扣和历史窗口，目标是每项无量纲，外层仍按原秒数积分。若要改变奖励偏好，另做消融，避免把调参与单位转换混在一起。

## 22 个启用项

下表为基础权重，计算用全精度。带量纲的八项均按实际返回值确定幂次。

| 奖励 | S | 原权重 | 建议权重 |
|---|---|---:|---:|
| lin_vel_z_l2 | V² | -2 | -11.3796 |
| ang_vel_xy_l2 | Ω² | -0.02 | -0.338276 |
| joint_torques_l2 | M² | -2.5e-5 | -0.962846 |
| joint_acc_l2 | A² | -2e-7 | -5.72153e-5 |
| joint_acc_wheel_l2 | A² | -1e-7 | -2.86076e-5 |
| contact_forces | F | -1.5e-4 | -0.0507542 |
| feet_air_time_ang_z_M20 | T | 50 | 12.15765 |
| feet_slide_ang_z_cmd | V | -2 | -4.77066 |

其余 14 项输出尺度为 1。以下权重按名称顺序对应。

| 奖励 | 保留权重 | 内部处理 |
|---|---|---|
| track_lin_vel_xy_exp, track_ang_vel_z_exp | 5, 3 | 误差与标准差 √0.5 同除 V 或 Ω，指数保持不变 |
| flat_orientation_l2, bad_orientation_penalty | -50, -1000 | 单位重力投影、布尔量 |
| stand_still, hipx_joint_pos_penalty, hipy_joint_pos_penalty, knee_joint_pos_penalty | -1, -3, -1.5, -0.75 | 弧度无量纲，速度与地形阈值成对转换 |
| joint_mirror, action_rate_l2, action_smooth_l2 | -0.03, -0.01, -0.025 | 关节角与策略动作差分，未除以时间 |
| undesired_contacts | -1 | 计数，力阈值同步除 F |
| rotation_gait_status, rotation_gait_symmetry | 2, 15 | 高度差与目标同除 L，转向门控分轴换算，占空比与步数保持 |

## 33 个零权重项

配置保留零权重，不新增传感器或计算。按下表支持将来在 M20 开启，逐项验证其内部参数。

| S | 奖励 |
|---|---|
| Ω² | ang_vel_z_l2_lateral_cmd, joint_vel_l2, joint_vel_wheel_l2 |
| Ω | joint_vel_limits, wheel_vel_penalty |
| M², M, MΩ（依次） | joint_torques_wheel_l2, applied_torque_limits, joint_power |
| g | body_lin_acc_l2（当前 Isaac Lab 为范数求和） |
| L² | base_height_l2, feet_height, feet_height_body |
| V², V（依次） | foot_impact_velocity, feet_slide |
| T | feet_air_time, feet_air_time_lin_xy, feet_air_time_x_neg, feet_air_time_ang_z_lite3 |
| T² | feet_air_time_variance |
| 1 | is_terminated, joint_deviation_l1, joint_pos_limits, stand_still_without_cmd, joint_pos_penalty, action_mirror, action_sync, feet_contact, feet_contact_without_cmd, feet_stumble, upward |
| 1 | feet_gait, phase_foot_trajectory_exp, feet_distance_y_exp |

## 实施顺序

1. 先在 src/r3la/tasks/velocity 下对 velocity_env_cfg.py 和 config/DeepRobotics/M20/rough_env_cfg.py 建立测试快照，覆盖裁剪零权重前的 55 项。核实运行时函数、阈值、课程基准、Flat 继承和实际站高。保存固定输入和旧贡献。
2. 在 M20 配置旁集中定义常数和逐项尺度。仅对 M20 绑定，Rough 设置完参数后、禁用零权重和课程缓存前完成一次换算，Flat 继承一次。避免改动 Isaac Lab、其他机器人和训练器。纯齐次项直接缩放现有返回值。已有无量纲比值可保留等价简式。对有状态奖励保留 ManagerTermBase 生命周期与 reset。
3. 对复杂项在运算前配对转换。接触力用 max(峰值/F−100/F,0)，腾空用 (时间−0.2)/T，滑移用相对平面速度范数/V。保留法向力与合力来源、触地历史、坐标系和比较符。高度阈值如 0.06/L。混合命令范数先将各轴除以对应阈值再与 1 比较，如 (vx/V)/(0.1/V) 和 (yaw/Ω)/(0.1/Ω)，保留原门控边界。单纯对三轴分别除 V、Ω 再沿用 0.1 会改变样本选择。
4. 核查停用项中的限幅、平滑宽度和异量纲加法。关节速度截断上限同步除 Ω，时间方差截断除 T，feet_gait 的时间平方分母除 T²。轨迹指数中位置除 L、速度除 V、velocity_weight 乘 V²/L²、std 除 L。足高 tanh 的速度系数乘 V。只转换实际参与运算的参数。
5. 逐项回放及两环境冒烟，按 [验证计划](experiments.md) 验收。保留原始权重快照作测试基线，避免运行时维护两套目标。复查重复缩放、额外张量和配置序列化。

## 实施取舍

直接在每个有量纲函数的输出端除以特征尺度，权重在配置阶段乘同一尺度。由此保留 SI 阈值、限幅与传感器历史，避免浮点数在门控附近改变分支。例如 max(F实−100,0)/F 和 max(F实/F−100/F,0) 等价。指数中的误差与标准差同尺度相除已抵消。混合指令门控沿用原阈值的数值约定，相当于线速度和角速度各自按同数值的 m/s 与 rad/s 阈值标准化后与单位球比较。这保留原边界，不引入新的轴向偏好。角度、动作、计数和已无量纲的函数直接复用。无需修改共享 MDP 和 Isaac Lab。

24 个有量纲函数覆盖 27 项，三个轮关节项复用腿部对应的函数。按函数绑定并保留签名、模块路径，课程在初始化时读到新权重。重复执行时，已换算函数不会再次匹配原函数。

## 三个新种子的比较口径

使用 7、123、2026 在两版各训练 2000 轮。GPU 与其他任务共享，按迭代数衡量样本效率。种子 123 先运行无量纲版，另两组原版先运行。除种子、日志名和奖励实现外，沿用上轮参数。原始种子 42 只作参考。

根据上一轮两个末段平均回报均超过 70，提前选定 70 为共同门槛。首次达标轮数取 100 轮后向移动均值连续 50 轮 ≥70 的首轮（从 1 开始），不满足则标记未达到。另看前 500 轮均值。最终奖励取末 100 轮均值，稳定性分别报告这 100 个点的总体标准差、三个最终奖励的样本标准差。训练日志的滑动统计有重叠，推断的样本单位为配对种子。
