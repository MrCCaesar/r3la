# TrustLoco 运行指南

使用同级目录 r3la、rsl_rl、IsaacLab，命令工作目录为 r3la。两仓位于各自的 `codex/trustloco` 工作树。背景、假设和验收见[修订 7](technical-design.md)，本次运行边界见[实验记录](experiments.md)。使用 Isaac Lab 原生训练入口和本地 rsl_rl 的 TrustLocoPPO。

本体输入为旧到新 11×55，actor 输入 110，critic 输入 825。动作前 12 轴为 FL、FR、RL、RR 的 hip、thigh、calf，后 4 轴是同序轮速。旧版 11×57 检查点会被拒绝。新模型须独立采集与标定。

当前验证环境为 Isaac Lab 3.1.0 `618b1d313`、默认 Newton MJWarp、`use_newton_actuators=False`。显式 PD 执行路径有弃用提示。升级时核对执行器类型、增益标签、延迟和力矩读数。两端均导入单一地形网格。训练、采集和评估默认使用 Newton MJWarp，均可加 `--physics ovphysx`。同一标定库使用一致后端和地形版本。启动时检查 PhysX 日志，若有 `BV4 tree failed to build` 或 `Unable to create triangle mesh`，即使有模型输出也应弃用该次结果。若出现 `Patch buffer overflow`，同样不得将该次输出用于复现。

## 原生训练入口

在 r3la 根目录执行。任务已注册默认库 `rsl_rl`，无需指定算法库，也无需提供输出目录。默认使用 Newton MJWarp、4096 个环境、每轮 24 步、50000 轮、seed 0 和 TCF，单设备 FP32。

```sh
uv run --extra viser isaaclab train \
    --task R3la-TrustLoco-Go2W \
    --device cuda:0 --viz viser
```

终端打印服务地址后，在本机浏览器打开 [http://localhost:8080](http://localhost:8080)。Viser 默认只绑定 `127.0.0.1`，请先确保 8080 端口空闲。远程训练可用 SSH 本地端口转发。进程退出后服务关闭。省略 `--viz` 或指定 `--viz none` 可关闭可视化。

本机此前 4096 环境测试中，地址出现前约需 3 分钟。首个批量网格消息约 498 MiB，后续单次场景更新约 3.4 MiB，未测量浏览器帧率。`--max_visible_envs 16` 限制显示数量，`--num_envs` 控制仿真数量，两者均不缩小地形网格。

## 安装和小规模验证

```sh
uv sync --locked --extra ovphysx --extra importers --extra viser
.venv/bin/python -m pytest -q tests/test_registration.py tests/trustloco
(cd ../rsl_rl && ../r3la/.venv/bin/python -m pytest -q tests)
```

以下命令替代旧的短训练开关。四类地形各一列，地图仅一行，4 轮内覆盖学生接管和掩码阶段。需要可视化时加 `--viz viser`。只减少环境数会保留全图初始化成本。

```sh
uv run --extra viser isaaclab train --task R3la-TrustLoco-Go2W \
    --device cuda:0 --num_envs 4 --max_iterations 4 \
    --experiment_name trustloco_smoke --seed 17 \
    env.scene.terrain.terrain_generator.num_rows=1 \
    env.scene.terrain.terrain_generator.num_cols=4 \
    agent.algorithm.student_start=0 agent.algorithm.student_end=2 agent.algorithm.mask_start=3
```

产物位于 `logs/rsl_rl/trustloco_smoke/<时间戳>/`，含 `model_3.pt`。续跑短调度时保留上面的环境数、地图和课程覆盖，追加 `--checkpoint latest`，按需修改 `--max_iterations`。短调度检查点仅用于验证。OVPhysX 对照使用 `uv run --extra ovphysx isaaclab train` 并加 `--physics ovphysx`，使用 CPU 时本机仍需 CUDA 驱动分配固定页内存。

## 正式训练、日志和续训

```sh
# 无可视化 TCF 训练
uv run isaaclab train --task R3la-TrustLoco-Go2W --device cuda:0 --seed 0

# MLP 消融使用独立实验目录
uv run isaaclab train --task R3la-TrustLoco-Go2W --device cuda:0 \
    --experiment_name trustloco_mlp agent.algorithm.mlp_fusion=true

# 从默认实验目录最近的匹配检查点追加 100 轮
uv run isaaclab train --task R3la-TrustLoco-Go2W --device cuda:0 \
    --checkpoint latest --max_iterations 100 --run_name continued

# 原生录制，默认使用无窗口 Newton 捕获
uv run --extra video isaaclab train --task R3la-TrustLoco-Go2W --device cuda:0 \
    --video --video_length 200 --video_interval 2000 --run_name recording
```

默认输出路径为 `logs/rsl_rl/trustloco_go2w/<时间戳>[_运行名]/`。`--experiment_name` 设置实验目录，`--run_name` 增加运行名后缀。每次训练使用独立目录。可用 `uv run isaaclab train --task R3la-TrustLoco-Go2W --help` 查看本机入口参数。

| 产物 | 用途 |
|---|---|
| `run.json`、`params/env.yaml`、`params/agent.yaml` | 原生运行清单、环境和算法配置，替代旧 `config.json` |
| `events.out.tfevents.*`、`updates.jsonl` | TensorBoard 和逐轮数值。包含各项损失、KL、角色比例、视觉窗口、梯度、分地形课程、终止计数、吞吐及 CUDA 峰值 |
| `git/*.diff` | 本地仓库版本及差异，未跟踪源码应另行保留 |
| `model_<轮次>.pt`、`videos/train/` | 从 0 计数的检查点和可选录像 |

`--checkpoint` 可指定模型路径、运行目录或 `latest`。旧脚本没有原生清单，请为其指定具体文件路径。恢复时保持相同环境数、课程、地形与融合方式，MLP 需重复传入 `agent.algorithm.mlp_fusion=true`。默认恢复模型、优化器、学习率、已完成轮数、随机状态与遮挡分组。加 `--no-resume_optimizer_state` 会重置策略和辅助优化器。仿真从新回合开始，地形等级重新初始化，未消费的跨轮视觉尾段及在线状态清空。续训不承诺逐步重放。

当前 TrustLocoPPO 只支持单设备 FP32，不能使用分布式多卡。正式训练仍需单独验证长期稳定性。采集和评估保留专用入口与 `--num-envs` 参数，用 Viser 时将下方命令的 `.venv/bin/python` 替换为 `uv run --extra viser python` 并加 `--viz viser`。

## 分层采集与标定

以下为完整协议示例。每次采集启动独立进程，四类编号依次为平地、平台、沟壑、楼梯。每层至少结束 8 个回合，采样时只使用 10 Hz 新帧。输出目录下每份样本包含场景、种子、模型摘要、预处理版本和帧索引。

```sh
model=logs/rsl_rl/trustloco_go2w/实际运行目录/model_49999.pt
data=logs/trustloco/strata
seed=1000
for split in bank held
do
  for kind in 0 1 2 3
  do
    for level in 0 1 2 3 4 5 6 7 8 9
    do
      .venv/bin/python scripts/trustloco/collect.py "$model" "$data" \
        --kind "$kind" --level "$level" --split "$split" --seed "$seed" || exit 1
      seed=$((seed+1))
    done
  done
done
.venv/bin/python scripts/trustloco/calibrate.py "$model" "$data" blocked.pt vte.pt
```

`blocked.pt` 需由同一深度预处理生成。用 `torch.save` 保存字典，`frames` 为 FP32 的 [N,55,85] 全遮挡深度，`preprocess` 取 `rsl_rl.modules.visual_trust.PREPROCESS`，`source` 为 `real` 或 `synthetic`。合成数据只能用于替代标定。每个新模型需独立采集和标定。脚本按 40 个建库层和 40 个校准层校验数据，限定同一模型摘要。缺实机样本时可独立验证局部距离和分位数，完整 TrustLoco 评测需要有效的标定包。

## 固定场景评测

```sh
.venv/bin/python scripts/trustloco/evaluate.py "$model" logs/trustloco/gap \
  --kind 2 --seed 2000 --episodes 512 --method trust --calibration vte.pt
.venv/bin/python scripts/trustloco/evaluate.py "$model" logs/trustloco/gap-gd \
  --kind 2 --seed 2000 --episodes 512 --method gd
.venv/bin/python scripts/trustloco/evaluate.py "$model" logs/trustloco/gap-l3 \
  --kind 2 --seed 2000 --method trust --calibration vte.pt --noise combined --severity 3
```

逐次固定 kind 1、2、3 和未参与采集的种子。`oracle` 使用教师，`gd` 对所有地形全拒绝，`bypass` 跳过 VTE，`switch` 使用建库干净帧最大重建误差，`trust` 启用 VTE，`--filtered` 选用指数滤波。MLP 使用自己的模型及标定包。`--noise` 可选 clean、artifact、sky、gaussian 和 combined，退化强度取 1、2、3。赛道与退化参数是项目约定，不能当作未公开的论文参数。

`protocol.json` 记录场景、种子、模型和通过线。`episodes.jsonl` 每行记录一个结束回合，`path` 为重置前逐步世界坐标，`visual` 每行依次是相对控制步、拒绝块数、全局拒绝标志、视觉权重和本体权重。MLP 的权重字段为空，Oracle 无视觉轨迹。`summary.json` 给出终点归一化位移均值、样本标准差、成功次数和 Wilson 95% 区间。单次运行对应一个训练模型和场景，跨训练种子的汇总和外部基线须另行核对。
