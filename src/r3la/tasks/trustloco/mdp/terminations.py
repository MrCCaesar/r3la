import torch

from isaaclab.utils.math import euler_xyz_from_quat

from .observations import course


def base_collision(env):
    c = course(env)
    return (c.forces[:, c.base].norm(dim=-1) > 1).any(1)


def tilt(env):
    roll, pitch, _ = euler_xyz_from_quat(course(env).data.root_quat_w.torch)
    return (roll.abs() > 1.5) | (pitch.abs() > 1.5)


def fall(env):
    return course(env).data.root_pos_w.torch[:, 2] < -0.25


def outside(env):
    c = course(env)
    if not c.progressive:
        return torch.zeros_like(c.success)
    return (c.data.root_pos_w.torch[:, 1] - c.terrain.env_origins[:, 1]).abs() >= c.terrain.cfg.terrain_generator.size[
        1
    ] / 2


def failure(env):
    return base_collision(env) | tilt(env) | fall(env) | outside(env)


def success(env):
    c = course(env)
    c.advance()
    return c.success & ~failure(env)


def timeout(env):
    return (env.episode_length_buf > env.max_episode_length) & ~failure(env)
