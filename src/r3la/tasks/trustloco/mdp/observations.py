"""Only the policy group carries proprioceptive history."""

import torch

from isaaclab.utils.math import euler_xyz_from_quat


def roll_pitch(env):
    roll, pitch, _ = euler_xyz_from_quat(env.scene["robot"].data.root_quat_w.torch)
    return torch.stack((roll, pitch), dim=1)


def filtered_contact(env, sensor_cfg):
    history = env.scene[sensor_cfg.name].data.net_forces_w_history.torch
    ids = sensor_cfg.body_ids
    now = history[:, 0, ids].norm(dim=-1) > 2
    previous = history[:, env.cfg.decimation, ids].norm(dim=-1) > 2
    return now | previous


def priv(env, asset_cfg, sensor_cfg):
    domain = env.event_manager.get_term_cfg("domain").func
    gains = domain.gains[:, :, asset_cfg.joint_ids].flatten(1)
    return torch.cat((domain.body, gains, filtered_contact(env, sensor_cfg).float() - 0.5), 1)


def scan(env):
    data = env.scene["robot"].data
    pos = data.root_pos_w.torch
    yaw = euler_xyz_from_quat(data.root_quat_w.torch)[2][:, None]
    x, y = (
        torch.cartesian_prod(torch.arange(-3, 13, device=env.device), torch.arange(-5, 6, device=env.device)).T * 0.15
    )
    xy = torch.stack((x * yaw.cos() - y * yaw.sin(), x * yaw.sin() + y * yaw.cos()), -1) + pos[:, None, :2]
    return (pos[:, 2:3] - 0.3 - env.scene.terrain.scan(xy)).clamp(-1, 1)


def frame_new(env):
    return torch.full((env.num_envs, 1), env.common_step_counter % 5 == 0, device=env.device)


def terrain_id(env):
    return env.scene.terrain.kind[:, None]
