"""Only the policy group carries proprioceptive history."""

import torch

from isaaclab.utils.math import euler_xyz_from_quat


def course(env):
    return env.command_manager.get_term("course")


def drive(env):
    return env.action_manager.get_term("drive")


def base(env):
    c = course(env)
    roll, pitch, _ = euler_xyz_from_quat(c.data.root_quat_w.torch)
    flags = torch.zeros_like(c.command)
    return torch.cat((0.25 * c.data.root_ang_vel_b.torch, torch.stack((roll, pitch, c.error, c.speed), 1), flags), 1)


def joints(env):
    a = drive(env)
    return torch.cat(((a.position - a.q0).masked_fill(a.wheels, 0.0), 0.05 * a.velocity), 1)


def action(env):
    return drive(env).raw


def velocity(env):
    return 2 * course(env).data.root_lin_vel_b.torch


def priv(env):
    a, c = drive(env), course(env)
    return torch.cat((a.domain, a.kp - 1, a.kd - 1, c.contact[:, list(c.cfg.contact_order)].float() - 0.5), 1)


def scan(env):
    c = course(env)
    pos = c.data.root_pos_w.torch
    yaw = euler_xyz_from_quat(c.data.root_quat_w.torch)[2][:, None]
    x, y = (
        torch.cartesian_prod(torch.arange(-3, 13, device=env.device), torch.arange(-5, 6, device=env.device)).T * 0.15
    )
    xy = torch.stack((x * yaw.cos() - y * yaw.sin(), x * yaw.sin() + y * yaw.cos()), -1) + pos[:, None, :2]
    return (pos[:, 2:3] - 0.3 - c.terrain.scan(xy)).clamp(-1, 1)


def depth(env):
    return course(env).camera.read(env)


def frame_new(env):
    return torch.full((env.num_envs, 1), env.common_step_counter % 5 == 0, device=env.device)


def terrain_id(env):
    return course(env).kind[:, None]
