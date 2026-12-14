# Copyright (c) 2025 Deep Robotics
# SPDX-License-Identifier: BSD 3-Clause

# Copyright (c) 2024-2025 Ziqi Fan
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from isaaclab.managers import ManagerTermBase, SceneEntityCfg
from isaaclab.managers import RewardTermCfg as RewTerm

if TYPE_CHECKING:
    from isaaclab.assets import RigidObject
    from isaaclab.envs import ManagerBasedRLEnv
    from isaaclab.sensors import ContactSensor


def upward(env: ManagerBasedRLEnv, asset_cfg: SceneEntityCfg = SceneEntityCfg("robot")) -> torch.Tensor:
    """Penalize z-axis base linear velocity using L2 squared kernel."""
    # extract the used quantities (to enable type-hinting)
    asset: RigidObject = env.scene[asset_cfg.name]
    reward = torch.square(1 - asset.data.projected_gravity_b.torch[:, 2])
    return reward


def feet_air_time_lin_xy_cmd(
    env: ManagerBasedRLEnv,
    command_name: str,
    sensor_cfg: SceneEntityCfg,
    threshold: float,
    cmd_threshold: float = 0.1,
) -> torch.Tensor:
    """Air-time reward gated by planar linear velocity command (x, y)."""
    contact_sensor: ContactSensor = env.scene.sensors[sensor_cfg.name]

    # Core logic unchanged
    first_contact = contact_sensor.compute_first_contact(env.step_dt).torch[:, sensor_cfg.body_ids]
    last_air_time = contact_sensor.data.last_air_time.torch[:, sensor_cfg.body_ids]
    reward = torch.sum((last_air_time - threshold) * first_contact, dim=1)

    # Gate by planar linear velocity command only
    cmd_lin_xy = torch.norm(env.command_manager.get_command(command_name)[:, :2], dim=1)
    reward *= cmd_lin_xy > cmd_threshold
    return reward


def feet_air_time_x_neg_cmd(
    env: ManagerBasedRLEnv,
    command_name: str,
    sensor_cfg: SceneEntityCfg,
    threshold: float,
    cmd_threshold: float = 0.1,
) -> torch.Tensor:
    """Air-time reward gated by negative x velocity command only."""
    contact_sensor: ContactSensor = env.scene.sensors[sensor_cfg.name]

    # Core logic unchanged
    first_contact = contact_sensor.compute_first_contact(env.step_dt).torch[:, sensor_cfg.body_ids]
    last_air_time = contact_sensor.data.last_air_time.torch[:, sensor_cfg.body_ids]
    reward = torch.sum((last_air_time - threshold) * first_contact, dim=1)

    # Gate: x command must be negative and exceed magnitude threshold
    cmd_x = env.command_manager.get_command(command_name)[:, 0]
    reward *= cmd_x < 0.0

    return reward


def feet_air_time_ang_z_cmd_lite3(
    env: ManagerBasedRLEnv,
    command_name: str,
    sensor_cfg: SceneEntityCfg,
    threshold: float,
    cmd_threshold: float = 0.1,
) -> torch.Tensor:
    """Air-time reward gated by yaw angular velocity command (z)."""
    contact_sensor: ContactSensor = env.scene.sensors[sensor_cfg.name]

    # Core logic unchanged
    first_contact = contact_sensor.compute_first_contact(env.step_dt).torch[:, sensor_cfg.body_ids]
    last_air_time = contact_sensor.data.last_air_time.torch[:, sensor_cfg.body_ids]
    reward = torch.sum((last_air_time - threshold) * first_contact, dim=1)

    # Gate by angular velocity command only
    cmd_ang_z = torch.abs(env.command_manager.get_command(command_name)[:, 2])
    reward *= cmd_ang_z > cmd_threshold
    return reward


def feet_air_time_ang_z_cmd_M20(
    env: ManagerBasedRLEnv,
    command_name: str,
    sensor_cfg: SceneEntityCfg,
    threshold: float,
    cmd_threshold: float = 0.1,
    foot_height_threshold: float = 0.05,
    asset_cfg: SceneEntityCfg = SceneEntityCfg("robot"),
) -> torch.Tensor:
    """Air-time reward gated by yaw command and minimum foot clearance."""
    contact_sensor: ContactSensor = env.scene.sensors[sensor_cfg.name]
    asset: RigidObject = env.scene[asset_cfg.name]

    first_contact = contact_sensor.compute_first_contact(env.step_dt).torch[:, sensor_cfg.body_ids]
    last_air_time = contact_sensor.data.last_air_time.torch[:, sensor_cfg.body_ids]
    in_contact = contact_sensor.data.current_contact_time.torch[:, sensor_cfg.body_ids] > 0.0

    foot_height = asset.data.body_pos_w.torch[:, asset_cfg.body_ids, 2] - env.scene.env_origins[:, 2].unsqueeze(1)
    state_name = "_feet_air_time_ang_z_height_state"
    state = getattr(env, state_name, None)
    if state is None or state["ground_height"].shape != foot_height.shape:
        state = {
            "ground_height": foot_height.clone(),
            "max_air_height": foot_height.clone(),
        }
        setattr(env, state_name, state)

    ground_height = state["ground_height"].to(device=foot_height.device)
    max_air_height = state["max_air_height"].to(device=foot_height.device)
    max_air_height = torch.where(in_contact, max_air_height, torch.maximum(max_air_height, foot_height))
    cleared_ground = (max_air_height - ground_height) > foot_height_threshold
    reward = torch.sum((last_air_time - threshold) * first_contact * cleared_ground, dim=1)

    state["ground_height"] = torch.where(in_contact, foot_height, ground_height)
    state["max_air_height"] = torch.where(in_contact, foot_height, max_air_height)

    cmd_ang_z = torch.abs(env.command_manager.get_command(command_name)[:, 2])
    reward *= cmd_ang_z > cmd_threshold
    return reward


def feet_air_time_including_ang_z(
    env: ManagerBasedRLEnv, command_name: str, sensor_cfg: SceneEntityCfg, threshold: float
) -> torch.Tensor:
    """Reward long steps taken by the feet using L2-kernel.

    This function rewards the agent for taking steps that are longer than a threshold. This helps ensure
    that the robot lifts its feet off the ground and takes steps. The reward is computed as the sum of
    the time for which the feet are in the air.

    If the commands are small (i.e. the agent is not supposed to take a step), then the reward is zero.
    """
    # extract the used quantities (to enable type-hinting)
    contact_sensor: ContactSensor = env.scene.sensors[sensor_cfg.name]
    # compute the reward
    first_contact = contact_sensor.compute_first_contact(env.step_dt).torch[:, sensor_cfg.body_ids]
    last_air_time = contact_sensor.data.last_air_time.torch[:, sensor_cfg.body_ids]
    reward = torch.sum((last_air_time - threshold) * first_contact, dim=1)
    # no reward for zero command
    reward *= torch.norm(env.command_manager.get_command(command_name), dim=1) > 0.1
    # reward *= torch.norm(env.command_manager.get_command(command_name)[:, :3], dim=1) > 0.1
    return reward


def rotation_gait_status(
    env: ManagerBasedRLEnv,
    command_name: str,
    sensor_cfg: SceneEntityCfg,
    asset_cfg: SceneEntityCfg,
    group_a_body_names: list[str],
    group_b_body_names: list[str],
    target_height: float = 0.05,
    lin_vel_threshold: float = 0.5,
    ang_vel_threshold: float = 0.05,
) -> torch.Tensor:
    """Reward alternating contact pattern during rotation.

    When linear velocity command is small and angular velocity command is significant,
    rewards the robot for having one diagonal group grounded while the other is lifted
    by at least `target_height` above the grounded group.

    Groups are diagonal leg pairs (e.g., FL+HR vs FR+HL).
    """
    # Cache body IDs on first call
    cache_key = "_rotation_gait_status_cache"
    if not hasattr(env, cache_key):
        _sensor = env.scene.sensors[sensor_cfg.name]
        _asset = env.scene[asset_cfg.name]
        group_a_ids = [_sensor.find_bodies(n)[0][0] for n in group_a_body_names]
        group_b_ids = [_sensor.find_bodies(n)[0][0] for n in group_b_body_names]
        group_a_body_ids = [_asset.find_bodies(n)[0][0] for n in group_a_body_names]
        group_b_body_ids = [_asset.find_bodies(n)[0][0] for n in group_b_body_names]
        setattr(
            env,
            cache_key,
            {
                "group_a_sensor_ids": group_a_ids,
                "group_b_sensor_ids": group_b_ids,
                "group_a_body_ids": group_a_body_ids,
                "group_b_body_ids": group_b_body_ids,
            },
        )

    cache = getattr(env, cache_key)
    contact_sensor: ContactSensor = env.scene.sensors[sensor_cfg.name]
    asset: RigidObject = env.scene[asset_cfg.name]

    # Gate: only active when rotating in place
    command = env.command_manager.get_command(command_name)
    lin_vel_cmd = torch.linalg.norm(command[:, :2], dim=1)
    ang_vel_cmd = torch.abs(command[:, 2])
    gate = (lin_vel_cmd < lin_vel_threshold) & (ang_vel_cmd > ang_vel_threshold)

    # Contact state: True if in contact
    contact_time = contact_sensor.data.current_contact_time.torch
    group_a_contact = contact_time[:, cache["group_a_sensor_ids"]] > 0  # [N, 2]
    group_b_contact = contact_time[:, cache["group_b_sensor_ids"]] > 0  # [N, 2]

    # Height of each group's feet (world z)
    z_a = asset.data.body_pos_w.torch[:, cache["group_a_body_ids"], 2]  # [N, 2]
    z_b = asset.data.body_pos_w.torch[:, cache["group_b_body_ids"], 2]  # [N, 2]
    mean_z_a = z_a.mean(dim=1)  # [N]
    mean_z_b = z_b.mean(dim=1)  # [N]

    # Pattern 1: Group A grounded, Group B lifted
    a_grounded = group_a_contact.all(dim=1).float()  # [N]
    b_lifted_height = torch.clamp(mean_z_b - mean_z_a - target_height, min=0.0)
    pattern_1 = a_grounded * torch.exp(-torch.square(b_lifted_height - target_height) / (0.02**2))
    # Simpler: reward if height diff >= target_height
    pattern_1 = a_grounded * (mean_z_b - mean_z_a > target_height).float()

    # Pattern 2: Group B grounded, Group A lifted
    b_grounded = group_b_contact.all(dim=1).float()  # [N]
    pattern_2 = b_grounded * (mean_z_a - mean_z_b > target_height).float()

    # Reward is max of either valid pattern
    reward = torch.maximum(pattern_1, pattern_2)
    reward *= gate.float()
    return reward


class RotationGaitSymmetry(ManagerTermBase):
    """Reward symmetric contact duty cycle during rotation.

    Tracks contact history over a 5-second window and rewards each diagonal leg group
    for spending roughly equal time in contact vs air (50/50 duty cycle).

    Only active when linear velocity command is small and angular velocity command
    is significant (rotating in place).
    """

    def __init__(self, cfg: RewTerm, env: ManagerBasedRLEnv):
        super().__init__(cfg, env)
        self.command_name: str = cfg.params["command_name"]
        self.lin_vel_threshold: float = cfg.params["lin_vel_threshold"]
        self.ang_vel_threshold: float = cfg.params["ang_vel_threshold"]
        self.target_duty: float = cfg.params["target_duty"]
        self.std: float = cfg.params["std"]

        # Resolve body IDs from contact sensor
        self.contact_sensor: ContactSensor = env.scene.sensors[cfg.params["sensor_cfg"].name]
        group_a_body_names = cfg.params["group_a_body_names"]
        group_b_body_names = cfg.params["group_b_body_names"]
        self.group_a_ids = [self.contact_sensor.find_bodies(n)[0][0] for n in group_a_body_names]
        self.group_b_ids = [self.contact_sensor.find_bodies(n)[0][0] for n in group_b_body_names]

        # Circular buffer: [num_envs, num_feet, buffer_size]
        # buffer_size = 5 seconds / step_dt
        self.buffer_size = int(5.0 / env.step_dt)
        num_feet = len(self.group_a_ids) + len(self.group_b_ids)
        self.all_ids = self.group_a_ids + self.group_b_ids
        self.contact_buffer = torch.zeros(env.num_envs, num_feet, self.buffer_size, device=env.device)
        self.buffer_idx = 0
        self.buffer_filled = False  # Track if buffer has filled at least once

    def reset(self, env_ids: torch.Tensor | None = None) -> None:
        """Clear buffer for reset envs."""
        if env_ids is not None and (isinstance(env_ids, slice) or len(env_ids) > 0):
            self.contact_buffer[env_ids] = 0.0

    def __call__(
        self,
        env: ManagerBasedRLEnv,
        command_name: str,
        sensor_cfg: SceneEntityCfg,
        group_a_body_names: list[str],
        group_b_body_names: list[str],
        target_duty: float,
        std: float,
        lin_vel_threshold: float,
        ang_vel_threshold: float,
    ) -> torch.Tensor:
        # Update buffer with current contact state
        contact_time = self.contact_sensor.data.current_contact_time.torch
        in_contact = (contact_time[:, self.all_ids] > 0).float()  # [N, num_feet]
        self.contact_buffer[:, :, self.buffer_idx] = in_contact
        self.buffer_idx = (self.buffer_idx + 1) % self.buffer_size
        if not self.buffer_filled and self.buffer_idx == 0:
            self.buffer_filled = True

        # Gate: only active when rotating in place
        command = env.command_manager.get_command(self.command_name)
        lin_vel_cmd = torch.linalg.norm(command[:, :2], dim=1)
        ang_vel_cmd = torch.abs(command[:, 2])
        gate = (lin_vel_cmd < self.lin_vel_threshold) & (ang_vel_cmd > self.ang_vel_threshold)

        # Compute duty cycle for each group over the buffer window
        num_a = len(self.group_a_ids)
        # Group A: first num_a entries, Group B: remaining
        duty_a = self.contact_buffer[:, :num_a, :].mean(dim=(1, 2))  # [N]
        duty_b = self.contact_buffer[:, num_a:, :].mean(dim=(1, 2))  # [N]

        # Reward: exp kernel on deviation from target duty (0.5)
        reward_a = torch.exp(-torch.square(duty_a - self.target_duty) / (self.std**2))
        reward_b = torch.exp(-torch.square(duty_b - self.target_duty) / (self.std**2))
        reward = reward_a * reward_b

        # Only give reward once buffer has meaningful data
        if not self.buffer_filled:
            reward = reward * (self.buffer_idx / self.buffer_size)

        reward *= gate.float()
        return reward


def bad_orientation_penalty(
    env: ManagerBasedRLEnv, asset_cfg: SceneEntityCfg = SceneEntityCfg("robot")
) -> torch.Tensor:
    """Penalty based on bad_orientation_2 condition.

    Returns 1.0 when orientation is considered bad (including back-up flip),
    else returns 0.0.
    """
    asset: RigidObject = env.scene[asset_cfg.name]
    bad = (asset.data.projected_gravity_b.torch[:, 2] > 0) | (
        asset.data.projected_gravity_b.torch[:, :2].abs() > 0.7
    ).any(-1)
    return bad.float()


def bad_orientation_2(
    env: ManagerBasedRLEnv,
    asset_cfg: SceneEntityCfg = SceneEntityCfg("robot"),  # type: ignore
) -> torch.Tensor:
    """Terminate when the asset's orientation is too far from the desired orientation limits.

    This is computed by checking the angle between the projected gravity vector and the z-axis.
    """
    # extract the used quantities (to enable type-hinting)
    asset: RigidObject = env.scene[asset_cfg.name]
    return (asset.data.projected_gravity_b.torch[:, 2] > 0) | (
        asset.data.projected_gravity_b.torch[:, :2].abs() > 0.7
    ).any(-1)


def ang_vel_z_l2_lateral_cmd(env, command_name, asset_cfg, y_cmd_threshold, ang_cmd_threshold):
    command = env.command_manager.get_command(command_name)
    lateral = (command[:, 1].abs() > y_cmd_threshold) & (command[:, 2].abs() < ang_cmd_threshold)
    return env.scene[asset_cfg.name].data.root_ang_vel_b.torch[:, 2].square() * lateral
