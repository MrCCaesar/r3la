"""TrustLoco metrics and checkpoint consistency for Isaac Lab's RSL-RL entrypoint."""

import importlib.metadata
import json
import time
from pathlib import Path

import torch
from rsl_rl.runners import OnPolicyRunner


class TrustLocoRunner(OnPolicyRunner):
    def __init__(self, env, train_cfg, log_dir=None, device="cpu"):
        providers = set(importlib.metadata.packages_distributions().get("rsl_rl", []))
        if providers != {"rsl-rl-lib"}:
            raise RuntimeError(f"Unexpected rsl_rl providers: {providers}")
        super().__init__(env, train_cfg, log_dir, device)
        if log_dir is not None:
            self.add_git_repo_to_log(__file__)
            self.iteration_callbacks.append(self._report)
            self._previous = time.perf_counter()

    def load(self, path, load_cfg=None, strict=True, map_location=None):
        infos = super().load(path, load_cfg=load_cfg, strict=strict, map_location=map_location)
        if self.current_learning_iteration is not None and self.current_learning_iteration + 1 != self.alg.k:
            raise ValueError("Inconsistent checkpoint counters")
        return infos

    def _report(self, _runner, iteration, losses, stats):
        now = time.perf_counter()
        env = self.env.unwrapped
        stats["Training/control_steps_per_s"] = env.num_envs * self.cfg["num_steps_per_env"] / (now - self._previous)
        self._previous = now
        counts = env.recorder_manager.get_term("course").exit_counts
        for name, count in zip(env.termination_manager.active_terms, counts.tolist(), strict=True):
            stats[f"Exit/{name}"] = count
        counts.zero_()
        terrain = env.scene.terrain
        kinds = terrain.kind
        for kind in range(4):
            levels = terrain.terrain_levels[kinds == kind]
            if levels.numel():
                stats[f"Course/level_{kind}"] = levels.float().mean().item()
        if torch.device(self.device).type == "cuda":
            stats["Memory/peak_bytes"] = torch.cuda.max_memory_allocated(self.device)
        with (Path(self.logger.log_dir) / "updates.jsonl").open("a") as stream:
            print(json.dumps(dict(iteration=iteration, losses=losses, stats=stats), allow_nan=False), file=stream)
