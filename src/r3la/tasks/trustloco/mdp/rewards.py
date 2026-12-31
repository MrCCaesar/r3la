"""All terms are unweighted rates. RewardManager applies the control dt."""

import torch

from .observations import course, drive
from .terrain import FLAT, GAP, PLATFORM, STAIRS


def target(env):
    c = course(env)
    v = c.data.root_lin_vel_w.torch[:, :2]
    projection = (v * c.direction).sum(1)
    return torch.where(c.speed > 1e-3, torch.minimum(projection, c.speed) / (c.speed + 1e-5), 1 / (1 + v.norm(dim=1)))


def heading(env):
    return (-course(env).yaw_error.abs()).exp()


def failed(env):
    return env.termination_manager.terminated.float()


def vertical(env):
    c = course(env)
    return c.data.root_lin_vel_b.torch[:, 2].square() * torch.where(c.kind == FLAT, 1.0, 0.5)


def angular(env):
    return course(env).data.root_ang_vel_b.torch[:, :2].square().sum(1)


def orientation(env):
    c = course(env)
    return c.data.projected_gravity_b.torch[:, :2].square().sum(1) * (c.kind == FLAT)


def leg_acceleration(env):
    a = drive(env)
    return ((a.velocity - a.last_velocity)[:, ~a.wheels] / env.step_dt).square().sum(1)


def wheel_acceleration(env):
    a = drive(env)
    return ((a.velocity - a.last_velocity)[:, a.wheels] / env.step_dt).square().sum(1)


def leg_velocity(env):
    a = drive(env)
    return a.velocity[:, ~a.wheels].square().sum(1)


def collision(env):
    c = course(env)
    return (c.forces[:, c.penalized].norm(dim=-1) > 0.1).float().sum(1)


def action_change(env):
    return (env.action_manager.action - env.action_manager.prev_action).norm(dim=1)


def torque_change(env):
    a = drive(env)
    return (a.effort - a.last_effort).square().sum(1)


def torques(env):
    return drive(env).effort.square().sum(1)


def torque_limits(env):
    a = drive(env)
    return (a.effort.abs() - 0.98 * a.limits).clamp_min(0).sum(1)


def velocity_limits(env):
    a = drive(env)
    return (a.velocity.abs() - 0.98 * a.data.joint_vel_limits.torch[:, a.ids]).clamp(0, 1).sum(1)


def position_limits(env):
    a = drive(env)
    low, high = a.data.soft_joint_pos_limits.torch[:, a.ids].unbind(-1)
    return ((low - a.position).clamp_min(0) + (a.position - high).clamp_min(0)).sum(1)


def hips(env):
    a = drive(env)
    return (a.position - a.q0)[:, a.hips].square().sum(1)


def posture(env):
    a = drive(env)
    return (a.position - a.q0)[:, ~a.wheels].square().sum(1)


def stumble(env):
    c = course(env)
    f = c.forces[:, c.feet]
    return (f[:, :, :2].norm(dim=-1) > 4 * f[:, :, 2].abs()).any(1).float() * (c.kind != PLATFORM) * (c.kind != GAP)


def edge(env):
    c = course(env)
    t = c.terrain
    i, j = t.indices(c.data.body_pos_w.torch[:, c.foot_links, :2] + 0.5 * t.scale)
    return (
        (t.edge[i, j] & c.contact).float().sum(1) * (t.terrain_levels > 3) * (c.kind != PLATFORM) * (c.kind != STAIRS)
    )
