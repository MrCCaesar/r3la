"""Transition statistics sampled before automatic reset."""

import torch

from isaaclab.managers import RecorderTerm


class CourseRecorder(RecorderTerm):
    def __init__(self, cfg, env):
        super().__init__(cfg, env)
        self.progress = torch.zeros(env.num_envs, device=env.device)
        self.end_pos = torch.zeros(env.num_envs, 3, device=env.device)
        num_terms = sum(term is not None for term in vars(env.cfg.terminations).values())
        self.exit_counts = torch.zeros(num_terms, device=env.device, dtype=torch.long)

    def record_post_step(self):
        env = self._env
        terrain = env.scene.terrain
        self.end_pos.copy_(env.scene["robot"].data.root_pos_w.torch)
        distance = self.end_pos[:, 0] - terrain.env_origins[:, 0]
        torch.maximum(self.progress, distance / (terrain.cfg.terrain_generator.size[0] - 2), out=self.progress)
        manager = env.termination_manager
        for i, name in enumerate(manager.active_terms):
            self.exit_counts[i] += manager.get_term(name).sum()
        return None, None

    def reset(self, env_ids=None):
        self.progress[env_ids] = 0
