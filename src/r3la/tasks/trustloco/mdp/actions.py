"""Explicit substep position and wheel velocity controller."""

from dataclasses import MISSING

import torch

from isaaclab.managers import ActionTerm, ActionTermCfg
from isaaclab.utils import configclass


def torque(a, q, dq, q0, wheels, kp, kd, limits, gains):
    stiffness, damping, wheel_damping, leg_scale, wheel_scale = gains
    legs = stiffness * kp * (q0 + leg_scale * a - q) - damping * kd * dq
    drive = wheel_damping * kd * (wheel_scale * a - dq)
    return torch.where(wheels, drive, legs).clamp(-limits, limits)


class HybridDrive(ActionTerm):
    is_graphable = False

    def __init__(self, cfg, env):
        super().__init__(cfg, env)
        self.ids, names = self._asset.find_joints(list(cfg.joints), preserve_order=True)
        if tuple(names) != tuple(cfg.joints) or len(self.ids) != self._asset.num_joints:
            raise ValueError(f"Unexpected drive order {names}")
        self.inverse = torch.argsort(torch.tensor(self.ids, device=self.device))
        self.wheels = torch.tensor([name in cfg.wheels for name in names], device=self.device)
        self.hips = torch.tensor([name in cfg.hips for name in names], device=self.device)
        self.data = self._asset.data
        self.q0 = self.data.default_joint_pos.torch[:, self.ids]
        self.limits = self.data.joint_effort_limits.torch[:, self.ids]
        self.raw = torch.zeros_like(self.q0)
        self.target = torch.zeros_like(self.q0)
        self.previous = torch.zeros_like(self.q0)
        self.effort = torch.zeros_like(self.q0)
        self.last_effort = torch.zeros_like(self.q0)
        self.last_velocity = torch.zeros_like(self.q0)
        self.delay = torch.zeros_like(self.q0[:, :1], dtype=torch.long)
        self.kp = torch.empty_like(self.q0).uniform_(0.8, 1.2)
        self.kd = torch.empty_like(self.q0).uniform_(0.8, 1.2)
        self.domain = torch.zeros(env.num_envs, 5, device=self.device)
        self.substep = 0

    @property
    def action_dim(self):
        return len(self.ids)

    @property
    def raw_actions(self):
        return self.raw

    @property
    def processed_actions(self):
        return self.target

    @property
    def velocity(self):
        return self.data.joint_vel.torch[:, self.ids]

    @property
    def position(self):
        return self.data.joint_pos.torch[:, self.ids]

    def reset(self, env_ids=None):
        for buf in (self.previous, self.target, self.raw, self.effort, self.last_effort, self.last_velocity):
            buf[env_ids] = 0

    def process_actions(self, actions):
        self.raw.copy_(actions)
        self.previous.copy_(self.target)
        self.target.copy_(actions.clamp(-20, 20))
        self.last_effort.copy_(self.effort)
        self.last_velocity.copy_(self.velocity)
        self.delay.random_(0, self.cfg.max_delay + 1)
        self.substep = 0

    def apply_actions(self):
        a = torch.where(self.delay > self.substep, self.previous, self.target)
        self.effort.copy_(
            torque(a, self.position, self.velocity, self.q0, self.wheels, self.kp, self.kd, self.limits, self.cfg.gains)
        )
        self._asset.actuators.target_command.set_effort_index(value=self.effort, joint_ids=self.ids)
        self.substep += 1


@configclass
class HybridDriveCfg(ActionTermCfg):
    class_type: type = HybridDrive
    asset_name: str = "robot"
    joints: tuple[str, ...] = MISSING
    wheels: tuple[str, ...] = MISSING
    hips: tuple[str, ...] = MISSING
    gains: tuple[float, ...] = MISSING
    max_delay: int = 4
