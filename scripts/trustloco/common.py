"""TrustLoco training and deterministic replay utilities."""

import hashlib
from pathlib import Path

import torch

TASK = "R3la-TrustLoco-Go2W"


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def physics_arg(parser):
    parser.add_argument("--physics", choices=("newton_mjwarp", "ovphysx"), default="newton_mjwarp")


def make_runner(args, *, training=False, progressive=False):
    import gymnasium as gym
    from rsl_rl.runners import OnPolicyRunner

    from isaaclab.utils import class_to_dict

    from isaaclab_rl.rsl_rl import RslRlVecEnvWrapper

    from isaaclab_tasks.utils import load_cfg_from_registry, parse_env_cfg

    import r3la.tasks  # noqa: F401

    cfg = parse_env_cfg(TASK, num_envs=args.num_envs, device=args.device, overrides=[f"physics={args.physics}"])
    cfg.seed = args.seed
    grid = cfg.scene.terrain.terrain_generator
    grid.seed = args.seed
    params = class_to_dict(load_cfg_from_registry(TASK, "rsl_rl_cfg_entry_point"))
    params.update(seed=args.seed, device=args.device)
    if not training:
        grid.num_rows = grid.num_cols = 1
        grid.only_kind = args.kind
        grid.fixed_level = args.level
        grid.progressive = progressive
        cfg.curriculum.levels = None
        cfg.events.push = None
        if progressive:
            grid.size = (33.0, 4.0)
            cfg.episode_length_s = 2 * (grid.size[0] - 2)
    elif args.smoke:
        grid.num_rows = 1
        grid.num_cols = 4
        params["algorithm"].update(student_start=0, student_end=2, mask_start=3)
    state = torch.load(args.checkpoint, map_location=args.device, weights_only=True) if args.checkpoint else None
    params["algorithm"]["mlp_fusion"] = args.mlp_fusion if training else state["trustloco"].get("mlp_fusion", False)
    env = RslRlVecEnvWrapper(gym.make(TASK, cfg=cfg))
    runner = OnPolicyRunner(env, params, log_dir=str(args.output) if training else None, device=args.device)
    if state is not None:
        if training:
            runner.alg.load(state)
            runner.current_learning_iteration = state["iter"]
            if state["iter"] + 1 != runner.alg.k:
                raise ValueError("Inconsistent checkpoint counters")
        else:
            runner.alg.load(state, dict(actor=True, aux=True))
            runner.alg.eval_mode()
    return runner


def replay_args(parser):
    physics_arg(parser)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--num-envs", type=int, default=16)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--kind", type=int, choices=range(4), required=True)
    parser.add_argument("--level", type=int, choices=range(10), default=0)
