# R3LA

## Description

R3LA is a repository for reproducing and evaluating reinforcement learning algorithms for robotic systems.

Different algorithms are maintained in separate branches to keep implementations isolated and easy to compare.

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

## M20 training with Isaac Lab 3.0 and 3.1

Use Python 3.12 and uv. Place `IsaacLab`, `r3la` and optionally `rsl_rl` in the same parent directory.
The M20 asset must be available at `src/r3la/assets/data/robots/deeprobotics/M20/M20.usd` with its referenced files.

```bash
cd r3la
python3 scripts/sync_rsl_rl.py
.venv/bin/python -c 'import rsl_rl; print(rsl_rl.__file__)'
```

The script syncs into the r3la environment. It uses the Isaac Lab lockfile for 3.0 and the r3la lockfile for 3.1.
It installs a valid sibling `../rsl_rl` checkout in editable mode, keeping its current branch. If absent, it fetches
the `dev` branch of [MrCCaesar/rsl_rl](https://github.com/MrCCaesar/rsl_rl/tree/dev).
Until [PR 2](https://github.com/MrCCaesar/rsl_rl/pull/2) merges, use a local checkout of `codex/se-models` for SE.
Use the script again to resync. Plain `uv sync` or `uv run` can replace the editable package with the locked revision.
Use `.venv/bin/python` or `uv run --no-sync` for training.

| Agent | Flat | Rough | Actor and critic |
| --- | --- | --- | --- |
| `ppo_se_mlp` | yes | yes | SE-MLP |
| `ppo_se_gru` | yes | no | SE-GRU |
| `sac_se_mlp` | yes | yes | ResidualSEMLP and twin Q critics |

The default agents and symmetry augmentation variants remain available. SE agents use left-right reflection
with no additional augmentation or mirror loss. Both networks read the original 53 policy features. The separate
critic observation has 56 features on Flat and 243 on Rough, including the flattened 11 by 17 height scan on Rough.

### Isaac Lab 3.0

Pass the full entry point for PPO. For the recurrent model replace `ppo_se_mlp` with `ppo_se_gru`.
The 3.0 runner factory lacks SAC, so the M20 launcher creates an OffPolicyRunner and enables terminal observations.

```bash
.venv/bin/python ../IsaacLab/scripts/reinforcement_learning/train.py --rl_library rsl_rl \
  --task Isaac-Velocity-Flat-DeepRobotics-M20-v0 --agent rsl_rl_ppo_se_mlp_cfg_entry_point
.venv/bin/python scripts/train_m20_sac.py --task Isaac-Velocity-Rough-DeepRobotics-M20-v0 \
  --agent sac_se_mlp --num_envs 1024
```

### Isaac Lab 3.1

The unified entry point accepts the short agent names in the table for both algorithms.

```bash
.venv/bin/python ../IsaacLab/scripts/reinforcement_learning/train.py --rl_library rsl_rl \
  --task Isaac-Velocity-Flat-DeepRobotics-M20-v0 --agent ppo_se_gru
```

For a short GPU check, append `--num_envs 8 --max_iterations 1 --device cuda:0`, replacing any previous environment count.
For SAC, also append `agent.algorithm.replay_buffer_capacity=256 agent.algorithm.batch_size=32`
and `agent.algorithm.num_warmup_transitions=8 agent.algorithm.num_updates=2` to exercise an update on a small rollout.

## Branch Organization

Each branch contains the implementation of a specific reinforcement learning algorithm or experiment.

Please switch to the corresponding branch before building, training, or evaluating an algorithm.
