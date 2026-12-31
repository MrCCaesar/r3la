"""TrustLoco collection and deterministic replay utilities."""

import hashlib
from contextlib import closing, contextmanager
from pathlib import Path

import torch

TASK = "R3la-TrustLoco-Go2W"


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def replay_args(parser):
    from isaaclab.app import add_launcher_args

    add_launcher_args(parser)
    parser.set_defaults(device="cuda:0")
    parser.add_argument("--physics", choices=("newton_mjwarp", "ovphysx"), default="newton_mjwarp")
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--num-envs", type=int, default=16)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--kind", type=int, choices=range(4), required=True)
    parser.add_argument("--level", type=int, choices=range(10), default=0)


@contextmanager
def make_runner(args, *, progressive=False):
    import gymnasium as gym
    from rsl_rl.runners import OnPolicyRunner

    from isaaclab.app import launch_simulation
    from isaaclab.utils import class_to_dict

    from isaaclab_rl.rsl_rl import RslRlVecEnvWrapper

    from isaaclab_tasks.utils import load_cfg_from_registry, parse_env_cfg

    import r3la.tasks  # noqa: F401

    overrides = [f"physics={args.physics}"]
    if args.visualizer:
        overrides.append("visualizer=" + ",".join(args.visualizer))
    cfg = parse_env_cfg(TASK, num_envs=args.num_envs, device=args.device, overrides=overrides)
    cfg.seed = args.seed
    grid = cfg.scene.terrain.terrain_generator
    grid.seed = args.seed
    params = class_to_dict(load_cfg_from_registry(TASK, "rsl_rl_cfg_entry_point"))
    params.update(seed=args.seed, device=args.device)
    grid.num_rows = grid.num_cols = 1
    grid.only_kind = args.kind
    grid.fixed_level = args.level
    grid.progressive = progressive
    cfg.curriculum.levels = None
    cfg.events.push = None
    if progressive:
        grid.size = (33.0, 4.0)
        cfg.episode_length_s = 2 * (grid.size[0] - 2)
    state = torch.load(args.checkpoint, map_location=args.device, weights_only=True)
    params["algorithm"]["mlp_fusion"] = state["trustloco"].get("mlp_fusion", False)
    if args.visualizer and "viser" in args.visualizer:
        x = grid.border_width + 4
        y = grid.border_width + grid.size[1] / 2
        cfg.sim.visualizer_cfgs.eye = (x - 7, y - 7, 6)
        cfg.sim.visualizer_cfgs.lookat = (x, y, 0)
    with launch_simulation(cfg, args), closing(RslRlVecEnvWrapper(gym.make(TASK, cfg=cfg))) as env:
        runner = OnPolicyRunner(env, params, device=args.device)
        runner.alg.load(state, dict(actor=True, aux=True))
        runner.alg.eval_mode()
        yield runner
