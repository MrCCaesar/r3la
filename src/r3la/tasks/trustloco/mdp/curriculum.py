import torch

from ..terrains import FLAT


def levels(env, env_ids):
    t = env.scene.terrain
    stats = env.recorder_manager.get_term("course")
    active = env.episode_length_buf[env_ids] > 0
    dist = (stats.end_pos[env_ids, :2] - t.env_origins[env_ids, :2]).norm(dim=1)
    expected = env.command_manager.get_term("course").speed[env_ids] * env.cfg.episode_length_s
    flat = t.kind[env_ids] == FLAT
    up = torch.where(flat, stats.progress[env_ids] >= 0.9, dist > 0.8 * expected)
    down = torch.where(flat, stats.progress[env_ids] < 0.4, dist < 0.4 * expected)
    t.update_env_origins(env_ids, active & up, active & down)
    return t.terrain_levels.float().mean()
