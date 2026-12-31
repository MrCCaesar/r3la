# TrustLoco 运行指南

使用同级目录 r3la、rsl_rl、IsaacLab，命令工作目录为 r3la。两仓位于各自的 `codex/trustloco` 工作树。背景、假设和验收见[修订 5](technical-design.md)，本次运行边界见[实验记录](experiments.md)。训练脚本使用标准 OnPolicyRunner 和专用 PPO 子类，不依赖上游的同名 Python 包。

本体输入为旧到新 11×55，actor 输入 110，critic 输入 825。动作前 12 轴为 FL、FR、RL、RR 的 hip、thigh、calf，后 4 轴是同序轮速。旧版 11×57 检查点会被拒绝。新模型须独立采集与标定。

当前验证环境为 Isaac Lab 3.1.0 `618b1d313`、默认 Newton MJWarp、`use_newton_actuators=False`。显式 PD 执行路径有弃用提示。升级时核对执行器类型、增益标签、延迟和力矩读数。两端均导入单一地形网格。训练、采集和评估默认使用 Newton MJWarp，均可加 `--physics ovphysx`。同一标定库使用一致后端和地形版本。启动时检查 PhysX 日志，若有 `BV4 tree failed to build` 或 `Unable to create triangle mesh`，即使有模型输出也应弃用该次结果。若出现 `Patch buffer overflow`，同样不得将该次输出用于复现。

## 安装和小规模验证

```sh
uv sync --locked --extra ovphysx --extra importers
.venv/bin/python -m pytest -q tests
(cd ../rsl_rl && ../r3la/.venv/bin/python -m pytest -q tests)
OMP_NUM_THREADS=2 .venv/bin/python scripts/trustloco/train.py /tmp/trustloco-smoke --device cuda:0 --smoke
OMP_NUM_THREADS=2 .venv/bin/python scripts/trustloco/train.py /tmp/trustloco-ov --device cpu --physics ovphysx --smoke
```

使用独立的空输出路径。OVPhysX 在 CPU 运行时本机仍需要可用的 CUDA 驱动以分配固定页内存。`--smoke` 使用四类地形各一列、一级难度、4 环境、每轮 24 步、4 轮。课程边界仅在本次运行改为 0、2、3，产物 `model_3.pt` 可验证采集和回放。正式训练不使用此检查点。配置保存在 `config.json`，逐轮损失、KL、各地形角色比例、视觉可用率、窗口余量、梯度范数和重置统计在 `updates.jsonl`。

## 正式训练与续训

```sh
.venv/bin/python scripts/trustloco/train.py logs/trustloco/main --device cuda:0 --seed 0
.venv/bin/python scripts/trustloco/train.py logs/trustloco/mlp --device cuda:0 --seed 0 --mlp-fusion
```

两条命令分别训练 TCF 和 MLP 消融。默认规模 4096 × 24 × 50000，单设备 FP32。默认 4096 环境在 A5000 上完成过 2 轮更新，长课程的显存余量未验证。按实验需要设置 `--num-envs` 和 `--iterations`，记录偏离主配置的参数。续训使用新目录、同规模、同课程及相同融合方式，指定 `--checkpoint`，`--iterations` 是额外轮数。保留权重、优化器、已完成轮数、随机数和遮挡分组。仿真从新回合开始，地形等级重新初始化，未消费的跨轮视觉尾段及在线状态清空。无法保证逐步重放中断前现场。

## 分层采集与标定

以下为完整协议示例。每次采集启动独立进程，四类编号依次为平地、平台、沟壑、楼梯。每层至少结束 8 个回合，采样时只使用 10 Hz 新帧。输出目录下每份样本包含场景、种子、模型摘要、预处理版本和帧索引。

```sh
model=logs/trustloco/main/model_49999.pt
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
