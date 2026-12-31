"""All terms are unweighted rates. RewardManager applies the control dt."""

import torch

from isaaclab.envs import mdp
from isaaclab.managers import ManagerTermBase

from ..terrains import FLAT, GAP, PLATFORM, STAIRS
from .observations import filtered_contact


def target(env):
    c = env.command_manager.get_term("course")
    v = env.scene["robot"].data.root_lin_vel_w.torch[:, :2]
    projection = (v * c.direction).sum(1)
    return torch.where(c.speed > 1e-3, torch.minimum(projection, c.speed) / (c.speed + 1e-5), 1 / (1 + v.norm(dim=1)))


def heading(env):
    return (-env.command_manager.get_term("course").yaw_error.abs()).exp()


def vertical(env):
    return mdp.lin_vel_z_l2(env) * torch.where(env.scene.terrain.kind == FLAT, 1.0, 0.5)


def orientation(env):
    return mdp.flat_orientation_l2(env) * (env.scene.terrain.kind == FLAT)


class JointAcceleration(ManagerTermBase):
    """Difference between control steps, not the final physics substep."""

    def __init__(self, cfg, env):
        super().__init__(cfg, env)
        self.previous = mdp.joint_vel(env, cfg.params["asset_cfg"]).clone()

    def reset(self, env_ids=None):
        self.previous[env_ids] = mdp.joint_vel(self._env, self.cfg.params["asset_cfg"])[env_ids]

    def __call__(self, env, asset_cfg):
        velocity = mdp.joint_vel(env, asset_cfg)
        acceleration = (velocity - self.previous) / env.step_dt
        self.previous.copy_(velocity)
        return acceleration.square().sum(1)


def collision(env, sensor_cfg):
    forces = env.scene[sensor_cfg.name].data.net_forces_w.torch
    return (forces[:, sensor_cfg.body_ids].norm(dim=-1) > 0.1).float().sum(1)


def action_change(env):
    return (env.action_manager.action - env.action_manager.prev_action).norm(dim=1)


class TorqueChange(ManagerTermBase):
    def __init__(self, cfg, env):
        super().__init__(cfg, env)
        self.previous = torch.zeros_like(env.scene["robot"].actuators.applied_effort.torch)

    def reset(self, env_ids=None):
        self.previous[env_ids] = 0

    def __call__(self, env):
        effort = env.scene["robot"].actuators.applied_effort.torch
        change = (effort - self.previous).square().sum(1)
        self.previous.copy_(effort)
        return change


def torque_limits(env):
    actuators = env.scene["robot"].actuators
    limits = actuators["drive"].actuator_effort_limit
    return (actuators.applied_effort.torch.abs() - 0.98 * limits).clamp_min(0).sum(1)


def stumble(env, sensor_cfg):
    f = env.scene[sensor_cfg.name].data.net_forces_w.torch[:, sensor_cfg.body_ids]
    kind = env.scene.terrain.kind
    return (f[:, :, :2].norm(dim=-1) > 4 * f[:, :, 2].abs()).any(1).float() * (kind != PLATFORM) * (kind != GAP)


def edge(env, asset_cfg, sensor_cfg):
    t = env.scene.terrain
    pos = env.scene[asset_cfg.name].data.body_pos_w.torch[:, asset_cfg.body_ids, :2]
    i, j = t.indices(pos + 0.5 * t.scale)
    count = (t.edge[i, j] & filtered_contact(env, sensor_cfg)).float().sum(1)
    return count * (t.terrain_levels > 3) * (t.kind != PLATFORM) * (t.kind != STAIRS)
