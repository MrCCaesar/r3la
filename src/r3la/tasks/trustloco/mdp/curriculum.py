import torch

from .observations import course
from .terrain import FLAT


def levels(env, env_ids):
    c = course(env)
    t = c.terrain
    for i, name in enumerate(env.termination_manager.active_terms):
        c.exit_counts[i] += env.termination_manager.get_term(name)[env_ids].sum()
    active = env.episode_length_buf[env_ids] > 0
    dist = (c.end_pos[env_ids, :2] - t.env_origins[env_ids, :2]).norm(dim=1)
    expected = c.speed[env_ids] * env.cfg.episode_length_s
    flat = c.kind[env_ids] == FLAT
    up = torch.where(flat, c.progress[env_ids] >= 0.9, dist > 0.8 * expected)
    down = torch.where(flat, c.progress[env_ids] < 0.4, dist < 0.4 * expected)
    t.update_env_origins(env_ids, active & up, active & down)
    return t.terrain_levels.float().mean()
