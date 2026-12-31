import torch

from isaaclab.utils.math import euler_xyz_from_quat


def base_collision(env, sensor_cfg):
    forces = env.scene[sensor_cfg.name].data.net_forces_w.torch
    return (forces[:, sensor_cfg.body_ids].norm(dim=-1) > 1).any(1)


def tilt(env):
    roll, pitch, _ = euler_xyz_from_quat(env.scene["robot"].data.root_quat_w.torch)
    return (roll.abs() > 1.5) | (pitch.abs() > 1.5)


def outside(env):
    terrain = env.scene.terrain
    grid = terrain.cfg.terrain_generator
    if not grid.progressive:
        return torch.zeros(env.num_envs, dtype=torch.bool, device=env.device)
    return (env.scene["robot"].data.root_pos_w.torch[:, 1] - terrain.env_origins[:, 1]).abs() >= grid.size[1] / 2


def success(env):
    reached = env.command_manager.get_term("course").advance()
    return reached & ~env.termination_manager.terminated


def timeout(env):
    return (env.episode_length_buf > env.max_episode_length) & ~env.termination_manager.terminated
