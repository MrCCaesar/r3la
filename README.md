# R3LA

## Description

R3LA is a repository for reproducing and evaluating reinforcement learning algorithms for robotic systems.

Different algorithms are maintained in separate branches to keep implementations isolated and easy to compare.

## TrustLoco · Go2-W 跑酷

本分支用 Isaac Lab 3.x 和 rsl_rl 6.1 PPO 复现 [TrustLoco 论文](https://arxiv.org/abs/2612.23745)的视觉与本体融合策略。任务名为 `R3la-TrustLoco-Go2W`，默认使用 Newton MJWarp。已验证短训练、续训、录像、分层采集及仿真回放。完整训练、全量标定和实机通关尚未验证。

[准备环境](#准备环境) · [训练与续训](#训练与续训) · [策略播放](#策略播放) · [视觉标定](#视觉标定) · [评估与消融](#评估与消融) · [实机部署](#实机部署) · [常见问题](#常见问题)

| 你的目标 | 所需文件 | 入口 |
| --- | --- | --- |
| 检查环境能否训练 | 无 | `isaaclab train`，先跑四轮短训练 |
| 看学生策略在楼梯上运动 | `model_*.pt` | `evaluate.py --method bypass --viz viser` |
| 看完整 TrustLoco 策略 | 同一检查点及配套的 `vte.pt` | `evaluate.py --method trust --calibration … --viz viser` |
| 在实机端集成 | 学生权重、标定包、传感器和控制适配层 | 目前支持离线 PyTorch 推理，实机控制端需另行实现 |

### 准备环境

以下示例使用 Linux、Bash、Python 3.12、[uv](https://docs.astral.sh/uv/) 和支持 CUDA 的 NVIDIA GPU。[pyproject.toml](pyproject.toml) 通过相对路径引用两个同级仓库。新建工作区时，在空的父目录执行以下命令。已有三个仓库时，核对版本后直接进入 `r3la`。

```bash
git clone https://github.com/isaac-sim/IsaacLab.git IsaacLab
git -C IsaacLab checkout 618b1d313a1f7a5d947d3a7a35d741d684247e06
git clone -b codex/trustloco https://github.com/MrCCaesar/rsl_rl.git rsl_rl
git clone -b codex/trustloco https://github.com/MrCCaesar/r3la.git r3la
cd r3la
```

本机验证版本为 Isaac Lab 3.1.0 和 [rsl_rl 6.1.0 的 TrustLoco 提交](https://github.com/MrCCaesar/rsl_rl/commit/9afecf8dbe58142c30c3bcf45a8e54e66acf53e2)。下文命令都从 r3la 根目录运行。安装时用 `--inexact` 保留已有的额外软件包，后续用 `--no-sync` 沿用同一虚拟环境。

```bash
uv sync --locked --inexact --python 3.12 --extra importers --extra ovphysx --extra viser --extra video
uv run --no-sync isaaclab train --task R3la-TrustLoco-Go2W --help
uv run --no-sync python -m pytest -q tests/trustloco/test_protocol.py
```

### 训练与续训

**先检查整条训练流程。** 下面用四个环境和 1×4 地图覆盖四类地形，提前触发学生接管与视觉掩码。预期生成 `logs/rsl_rl/trustloco_smoke/<运行目录>/model_3.pt`。短训练只验证流程，无法判断通关能力。

```bash
uv run --no-sync isaaclab train --task R3la-TrustLoco-Go2W \
  --device cuda:0 --num_envs 4 --max_iterations 4 --seed 17 \
  --experiment_name trustloco_smoke \
  env.scene.terrain.terrain_generator.num_rows=1 \
  env.scene.terrain.terrain_generator.num_cols=4 \
  agent.algorithm.student_start=0 agent.algorithm.student_end=2 agent.algorithm.mask_start=3
```

**正式训练。** [默认配置](src/r3la/tasks/trustloco/config/Unitree/Go2W/agents/rsl_rl_ppo_cfg.py)使用单设备 FP32、4096 个环境、每轮 24 步、50,000 轮和 TCF 注意力融合。第 3000 至 5000 轮逐步切换至学生，第 7000 轮开始训练视觉遮挡。下面三条命令分别启动独立训练，按需选一条。

```bash
# 无可视化
uv run --no-sync isaaclab train --task R3la-TrustLoco-Go2W --device cuda:0 --seed 0

# 在线查看，最多显示 16 个环境
uv run --no-sync isaaclab train --task R3la-TrustLoco-Go2W \
  --device cuda:0 --viz viser --max_visible_envs 16

# 录制训练视频，每 2000 步录制 200 步
uv run --no-sync isaaclab train --task R3la-TrustLoco-Go2W \
  --device cuda:0 --video --video_interval 2000 --video_length 200 --run_name recording
```

Viser 启动后打开终端显示的地址，默认是 [localhost:8080](http://localhost:8080)。远程运行时，可在本机用 `ssh -L 8080:127.0.0.1:8080 用户名@训练主机` 转发端口。录像写入运行目录的 `videos/train/`。

**查看日志和选择检查点。** 默认运行目录为 `logs/rsl_rl/trustloco_go2w/<时间戳>_ReproductionRun/`。用 `--experiment_name` 区分实验，用 `--run_name` 更改运行名后缀。每 100 轮保存一次，编号从 0 开始。检查 `updates.jsonl` 中的损失、课程等级和终止原因，保留 `run.json` 及 `params/` 中的配置。

```bash
# 在另一个终端启动 TensorBoard
uv run --no-sync tensorboard --logdir logs/rsl_rl
```

在后续操作使用的同一个终端中选择一个实际模型。采集、标定、评估和权重提取都使用这个文件。每次换模型或重新测试时，重新执行本段以创建独立输出目录。

```bash
find logs/rsl_rl -name 'model_*.pt' | sort -V
read -r -p '输入上面列出的检查点路径 ' MODEL
test -f "$MODEL" && echo "已选择 $MODEL"
mkdir -p logs/trustloco
OUT=$(mktemp -d logs/trustloco/session.XXXXXXXX)
echo "$OUT"
```

**续训。** 以下命令对默认正式训练检查点追加 100 轮，另存到新的运行目录。也可用 `--checkpoint latest` 让原生入口在指定实验下查找检查点。恢复非默认任务时重复原有的环境数、地图、融合和调度覆盖，包括短训练的 0/2/3 调度。

```bash
uv run --no-sync isaaclab train --task R3la-TrustLoco-Go2W \
  --device cuda:0 --checkpoint "$MODEL" --max_iterations 100 --run_name continued
```

默认恢复优化器与训练计数，仿真从新回合开始。需要重置优化器时加 `--no-resume_optimizer_state`。如需 OVPhysX 对照，在训练、采集和评估命令中均指定 `--physics ovphysx`。

### 策略播放

学生策略需要本体历史、深度、视觉掩码和循环状态。通用 `isaaclab play` 的单输入调用无法传齐这些参数。使用 [evaluate.py](scripts/trustloco/evaluate.py) 进行可视化回放。它会从检查点识别 TCF 或 MLP，结束后自动写入评估结果。

```bash
# 无需标定包，学生直接使用干净深度。播放两个楼梯回合
uv run --no-sync python scripts/trustloco/evaluate.py "$MODEL" "$OUT/play" \
  --device cuda:0 --num-envs 1 --kind 3 --seed 2000 --episodes 2 \
  --method bypass --viz viser
```

打开 Viser 查看。若已有匹配的标定包，将 `--method bypass` 换成 `--method trust --calibration "$OUT/vte.pt"`，同时换一个未创建的输出子目录。回放脚本没有 `--video` 参数，录制训练视频请用上一节的原生入口。

- 渐进赛道可选 `--kind 1` 高台、`2` 沟壑、`3` 楼梯。每条长 33 m，含十级由易到难的障碍，目标速度 1 m/s。
- 要看平地或固定等级，可用下一节的 `collect.py` 加 `--viz viser`，它同时保存采集数据。渐进评估不接受平地，也不会用 `--level` 锁定障碍难度。

### 视觉标定

`trust` 和 `switch` 需要与检查点匹配的视觉可信度估计器（VTE）标定包。只想验证回放时可跳过本节。正式标定应使用训练好的模型。

**1. 分层采集干净深度。** 每个地形及等级各运行一次建库采集（`bank`，400 帧）和独立校准采集（`held`，100 帧）。每层至少结束 8 个回合。以下循环共启动 80 个独立进程，种子为 1000–1079。采集时 `--kind 0` 表示平地，其他编号与回放相同。

```bash
(
  set -e
  seed=1000
  for split in bank held; do
    for kind in 0 1 2 3; do
      for level in {0..9}; do
        uv run --no-sync python scripts/trustloco/collect.py "$MODEL" "$OUT/strata" \
          --device cuda:0 --num-envs 16 --split "$split" \
          --kind "$kind" --level "$level" --seed "$seed"
        seed=$((seed + 1))
      done
    done
  done
)
```

**2. 准备全遮挡样本。** 另外采集相机完全遮挡时的深度，按[实机部署](#实机部署)中的预处理规则转换。仓库不附带实机样本。使用 `torch.save` 将下表字典写入 `$OUT/blocked.pt`。

| 字段 | 内容 |
| --- | --- |
| `frames` | 非空、有限的 FP32 张量，形状为 `[N, 55, 85]`，已经归一化 |
| `preprocess` | 与 `rsl_rl.modules.visual_trust.PREPROCESS` 一致，当前为 `axial-2m-crop2-bicubic-55x85-v1` |
| `source` | 实测填 `real`，合成填 `synthetic`。合成标定只用于替代实验 |

例如，将实测的全遮挡轴向深度保存为 `$OUT/blocked_m.npy`，形状为 `[N, 60, 106]`，单位为米。先按相机约定处理无效像素。下例对已经对齐内参的图像做裁剪、缩放和打包。

```bash
uv run --no-sync python - "$OUT/blocked_m.npy" "$OUT/blocked.pt" <<'PY'
import sys
import numpy as np
import torch
from rsl_rl.modules.visual_trust import PREPROCESS

x = torch.from_numpy(np.load(sys.argv[1], allow_pickle=False)).float()
assert x.ndim == 3 and len(x) > 0 and x.shape[1:] == (60, 106) and torch.isfinite(x).all()
x = torch.nn.functional.interpolate(x[:, None, :-2].clamp(0, 2), (55, 85),
                                    mode="bicubic", align_corners=False)
with open(sys.argv[2], "xb") as f:
    torch.save(dict(frames=x[:, 0] * 0.5 - 0.5, preprocess=PREPROCESS, source="real"), f)
PY
```

**3. 生成标定包。** [calibrate.py](scripts/trustloco/calibrate.py) 校验分层、种子、帧数、预处理版本和模型摘要。缺少任一层或遮挡样本时先补齐数据。更换模型后重新采集和标定。

```bash
uv run --no-sync python scripts/trustloco/calibrate.py \
  "$MODEL" "$OUT/strata" "$OUT/blocked.pt" "$OUT/vte.pt" --device cuda:0
```

### 评估与消融

保持模型、地形、测试种子和回合数一致，每次改变一个条件。测试种子必须与采集种子分离。下例在同一沟壑赛道比较干净输入与三级组合退化。

```bash
for noise in clean combined; do
  uv run --no-sync python scripts/trustloco/evaluate.py "$MODEL" "$OUT/gap-$noise" \
    --kind 2 --seed 2000 --episodes 512 --method trust \
    --calibration "$OUT/vte.pt" --noise "$noise" --severity 3
done
cat "$OUT/gap-clean/summary.json" "$OUT/gap-combined/summary.json"
```

| `--method` | 模式 | 需要标定包 |
| --- | --- | --- |
| `trust` | 启用局部和全局视觉门控，可加 `--filtered` 做时间滤波 | 是 |
| `switch` | 按重建误差进行整帧开关对照 | 是 |
| `bypass` | 跳过 VTE，保留全部视觉块 | 否 |
| `gd` | 拒绝全部视觉块，只依赖本体信息 | 否 |
| `oracle` | Teacher 使用特权地形扫描和环境参数，仅限仿真 | 否 |

`--noise` 还可选 `artifact`、`sky`、`gaussian`。退化强度 `--severity` 取 1、2、3。退化模型和赛道属于本仓测试协议。MLP 融合消融需要单独训练，在正式训练命令后加 `--experiment_name trustloco_mlp agent.algorithm.mlp_fusion=true`，然后选择其检查点独立标定。

- `protocol.json` 保存检查点摘要、场景参数、种子和通过线。
- `episodes.jsonl` 保存逐回合轨迹、终止原因和视觉状态。排查失败先看 `reason`、`path` 和 `visual`。
- `summary.json` 中 `success_pct` 统计以 `success` 终止的回合占比，`wilson95_pct` 为其 95% 区间。自起点至终点为 31 m，`mxd_pct` 使用**回合结束时**的前向位移除以 31 m，截到 0–100% 后取均值。途中最远距离另见逐回合的 `peak`。

### 实机部署

**当前边界**　仓库可以在仿真中加载学生策略，尚未提供 Go2-W 实机驱动、闭环控制程序或经过验证的实机模型。[Student](https://github.com/MrCCaesar/rsl_rl/blob/9afecf8dbe58142c30c3bcf45a8e54e66acf53e2/rsl_rl/models/trustloco.py#L90-L135) 显式拒绝通用 JIT/ONNX 导出。以下流程先在离线环境验证，不能直接将训练检查点交给电机控制器。

**1. 提取学生权重并做 CPU 自检。** 下例适用于本分支默认 Go2W 网络结构，读取上文选定的检查点，仅写出 PyTorch 权重、窗口定义、融合模式和原始模型摘要。目标端仍需相同版本的 rsl_rl 和网络定义。自检用零输入检查接口，不能据此判断策略可安全运行。

```bash
uv run --no-sync python - "$MODEL" "$OUT/student.pt" <<'PY'
import hashlib, sys, torch
from rsl_rl.models.trustloco import History, Student, encoder
from rsl_rl.modules.trust_fusion import TrustFusion

path, output = sys.argv[1:]
ckpt = torch.load(path, map_location="cpu", weights_only=True)
meta = ckpt["trustloco"]
assert meta["window"] == (11, 55, "oldest_first", "repeat_first")
mlp = meta.get("mlp_fusion", False)
modules = dict(history=History(55), estimator=encoder([55, 128, 64, 3]),
               fusion=TrustFusion(55, mlp))
student = Student(encoder([110, 512, 256, 128, 16]), modules, 55).eval()
weights = {"head." + k[4:]: v for k, v in ckpt["actor_state_dict"].items() if k.startswith("mlp.")}
weights.update({k: v for k, v in meta["aux"].items() if k.split(".")[0] in modules})
student.load_state_dict(weights, strict=True)
with torch.inference_mode():
    obs = torch.zeros(1, 605)
    action, state, _ = student(obs, torch.zeros(1, 55, 85), torch.ones(1, 25, dtype=torch.bool),
                               torch.zeros(1, dtype=torch.bool), True, student.initial_state(obs))
    assert action.shape == (1, 16) and torch.isfinite(action).all()
with open(path, "rb") as f:
    digest = hashlib.file_digest(f, "sha256").hexdigest()
with open(output, "xb") as f:
    torch.save(dict(student=student.state_dict(), checkpoint=digest,
                    mlp_fusion=mlp, window=meta["window"]), f)
print(output, digest)
PY
```

**2. 在目标端复建推理链。** 携带 `student.pt`、匹配的 `vte.pt` 和训练配置。按上例使用权重包内的 `mlp_fusion` 构建 `Student`，用 `student.load_state_dict(pack["student"])` 加载。将标定包与 `pack["checkpoint"]` 传给 `VisualTrust`。校验使用原始检查点的 SHA-256，重新计算 `student.pt` 的摘要会导致不匹配。参考 [evaluate.py](scripts/trustloco/evaluate.py) 的调用顺序，让模型、输入和状态位于同一设备。

**3. 对齐观测和时序。** 对照[观测配置](src/r3la/tasks/trustloco/trustloco_env_cfg.py)、[Go2W 配置](src/r3la/tasks/trustloco/config/Unitree/Go2W/parkour_env_cfg.py)和[深度预处理](src/r3la/tasks/trustloco/mdp/depth.py)逐项检查。

| 接口 | 目标端约定 |
| --- | --- |
| 本体，50 Hz | 单帧依次为基座角速度（3 维，乘 0.25）、横滚角与俯仰角（2 维，rad）、航向误差与目标前进速度（2 维，rad 和 m/s）、相对默认关节位置（16 维，四轮位置置零）、关节速度（16 维，乘 0.05）、上步原始动作（16 维）。各项先裁至 ±100 再缩放。航向误差为目标航向减当前航向并绕回 ±π，目标由实机端提供 |
| 历史 | 按时间从旧到新排列，含当前帧共 11×55，展平为 605 维。初始化时用首帧填充，不能额外拼接当前帧 |
| 深度，10 Hz | 对齐相机内外参。使用米制轴向深度 60×106，去掉底部两行，裁至 0–2 m，双三次插值至 55×85，`align_corners=False`，再乘 0.5 减 0.5。轴向深度无需重复投影。训练相机外参见[资产清单](docs/issues/trust-loco-reproduction/asset-inventory.md) |
| 循环状态 | 首次调用 `student.initial_state(obs)`。每五个控制步处理一次新深度，VTE 输出 25 个可见标志及整帧拒绝标志。每个控制步调用 `student(obs, depth, visible, rejected, frame_new, state)`，保留返回的新状态。无新帧时保持视觉特征。回合结束时重置学生状态和门控历史 |
| 动作，16 维 | 前 12 维按 FL、FR、RL、RR 各 hip、thigh、calf 排列，仿真位置目标为 `q0 + 0.25 × action` rad，每腿 `q0 = [0, 0.8, -1.5]`。末 4 维同序，轮速目标为 `10 × action` rad/s。仿真裁剪范围见 Go2W 配置，不能作为硬件安全限值 |

**4. 先离线再接硬件。** 用同一段带时间戳的传感器记录，逐步比对仿真回放端和目标端的预处理、视觉掩码、隐状态和动作。只读接入 IMU、关节与深度数据，核对电机编号、方向、单位、时间戳、丢帧和推理延迟。硬件接口可参考 [Unitree SDK2 的 Go2-W 示例](https://github.com/unitreerobotics/unitree_sdk2/blob/main/example/go2w/go2w_stand_example.cpp)。控制适配层还需落实硬件限位、超时保护、急停和控制权切换。完成这些验证前保持电机输出禁用。

### 常见问题

- **找不到任务或加载了其他 rsl_rl。** 核对同级目录、分支及虚拟环境。运行 `uv run --no-sync python -c "import rsl_rl; print(rsl_rl.__file__)"`，路径应指向同级 `rsl_rl` 源码。
- **参数无法识别。** 训练使用 `isaaclab train --num_envs`，采集与评估使用 `--num-envs`。旧的 `scripts/trustloco/train.py` 已移除。当前不支持分布式或混合精度。
- **小批量启动仍慢。** 减少环境数不会缩小默认 10×40 地图。先用四轮示例同时缩小行列。Viser 首次传输完整网格需要时间。
- **检查点、标定包或路径报错。** 旧 11×57 窗口无法直接加载。检查模型摘要和采集种子。评估要求输出子目录尚不存在，采集和标定也不会覆盖已有文件。

更多细节见[运行指南](docs/issues/trust-loco-reproduction/runbook.md)、[复现方案](docs/issues/trust-loco-reproduction/technical-design.md)和[实验记录](docs/issues/trust-loco-reproduction/experiments.md)。

## Repository Structure

A typical project structure is:

```text
r3-la/
├── config/         # Isaac Sim Extension config
├── docs/           # Documentation and design notes
├── scripts/        # Training, evaluation, and utility scripts
├── src/            # Source code
    ├── r3la/
        ├── tasks/  # Motion task definition
├── tests/           # Unit and integration tests
└── benchmarks/      # Performance and algorithm benchmarks
```

## Dependencies

For the original Isaac Lab 3.0.0 EA setup, see [IsaacLab Installation](https://isaac-sim.github.io/IsaacLab/v3.0.0-EA/source/setup/installation/index.html#installation-method-uv)

Adding custom learning library with [Adding your own learning library](https://isaac-sim.github.io/IsaacLab/v3.0.0-EA/source/how-to/add_own_library.html)


## Branch Organization

Each branch contains the implementation of a specific reinforcement learning algorithm or experiment.

Please switch to the corresponding branch before building, training, or evaluating an algorithm.
