"""Run the M20 SAC agents with Isaac Lab 3.0, which lacks an off-policy runner factory."""

import argparse
from datetime import datetime
from importlib import import_module
from pathlib import Path

import gymnasium as gym
import warp as wp

wp.config.enable_backward = False


def main():
    from rsl_rl.runners import OffPolicyRunner

    from isaaclab.app import add_launcher_args, launch_simulation
    from isaaclab.utils import to_dict

    from isaaclab_rl.entrypoints.common import dump_train_configs
    from isaaclab_rl.rsl_rl import RslRlVecEnvWrapper, check_rsl_rl_version, handle_deprecated_rsl_rl_cfg

    from isaaclab_tasks.utils import resolve_task_config

    import_module("r3la.tasks")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--task", required=True, choices=[f"Isaac-Velocity-{t}-DeepRobotics-M20-v0" for t in ("Flat", "Rough")]
    )
    parser.add_argument("--agent", choices=["sac", "sac_se_mlp", "sac_with_symmetry"], default="sac_se_mlp")
    parser.add_argument("--num_envs", type=int)
    parser.add_argument("--max_iterations", type=int)
    parser.add_argument("--checkpoint")
    add_launcher_args(parser)
    args, overrides = parser.parse_known_args()
    env_cfg, cfg = resolve_task_config(args.task, f"rsl_rl_{args.agent}_cfg_entry_point", overrides=overrides)
    cfg = handle_deprecated_rsl_rl_cfg(cfg, check_rsl_rl_version())
    env_cfg.compute_final_obs = cfg.compute_final_obs
    env_cfg.seed = cfg.seed
    if args.num_envs is not None:
        env_cfg.scene.num_envs = args.num_envs
    if args.max_iterations is not None:
        cfg.max_iterations = args.max_iterations
    log_dir = Path("logs/rsl_rl") / cfg.experiment_name / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    env_cfg.log_dir = str(log_dir.resolve())
    with launch_simulation(env_cfg, args):
        if args.device:
            env_cfg.sim.device = cfg.device = args.device
        env = gym.make(args.task, cfg=env_cfg)
        try:
            wrapped = RslRlVecEnvWrapper(env, clip_actions=cfg.clip_actions)
            runner = OffPolicyRunner(wrapped, to_dict(cfg), log_dir=env_cfg.log_dir, device=cfg.device)
            if args.checkpoint:
                runner.load(args.checkpoint, map_location=cfg.device)
            dump_train_configs(env_cfg.log_dir, env_cfg, cfg)
            runner.learn(cfg.max_iterations, init_at_random_ep_len=cfg.init_at_random_ep_len)
        finally:
            env.close()


if __name__ == "__main__":
    main()
