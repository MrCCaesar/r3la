"""Run the registered task with the local RSL-RL on-policy runner."""

import argparse
import importlib.metadata
import json
import subprocess
import sys
import time
from pathlib import Path

import rsl_rl
import torch
from common import make_runner, physics_arg

import r3la


def main():
    parser = argparse.ArgumentParser()
    physics_arg(parser)
    parser.add_argument("output", type=Path)
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--num-envs", type=int, default=4096)
    parser.add_argument("--iterations", type=int, default=50000)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--mlp-fusion", action="store_true", help="Train a separate MLP fusion ablation")
    args = parser.parse_args()
    if args.smoke:
        args.num_envs = 4
        args.iterations = 4
    args.output.mkdir(parents=True, exist_ok=False)
    providers = set(importlib.metadata.packages_distributions().get("rsl_rl", []))
    if providers != {"rsl-rl-lib"}:
        raise RuntimeError(f"Unexpected rsl_rl providers: {providers}")
    print(sys.executable, importlib.metadata.version("rsl-rl-lib"))
    for module in (r3la, rsl_rl):
        directory = Path(module.__file__).parent
        print(
            module.__file__,
            subprocess.check_output(["git", "-C", str(directory), "rev-parse", "HEAD"], text=True).strip(),
        )
    runner = make_runner(args, training=True)
    try:
        (args.output / "config.json").write_text(
            json.dumps(dict(args=vars(args), runner=runner.cfg), default=str, indent=2)
        )

        previous = time.perf_counter()

        def report(runner, k, losses, stats):
            nonlocal previous
            now = time.perf_counter()
            env = runner.env.unwrapped
            stats["Training/control_steps_per_s"] = env.num_envs * runner.cfg["num_steps_per_env"] / (now - previous)
            previous = now
            counts = env.recorder_manager.get_term("course").exit_counts
            for name, count in zip(env.termination_manager.active_terms, counts.tolist(), strict=True):
                stats[f"Exit/{name}"] = count
            counts.zero_()
            t = env.scene.terrain
            for kind in range(4):
                levels = t.terrain_levels[t.kinds[t.terrain_types] == kind]
                if levels.numel():
                    stats[f"Course/level_{kind}"] = levels.float().mean().item()
            if torch.device(args.device).type == "cuda":
                stats["Memory/peak_bytes"] = torch.cuda.max_memory_allocated(args.device)
            with (args.output / "updates.jsonl").open("a") as stream:
                print(json.dumps(dict(iteration=k, losses=losses, stats=stats), allow_nan=False), file=stream)

        runner.iteration_callbacks.append(report)
        runner.learn(args.iterations)
    finally:
        runner.env.close()


if __name__ == "__main__":
    main()
