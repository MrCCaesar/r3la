# Copyright (c) 2022-2026, The Isaac Lab Project Developers (https://github.com/isaac-sim/IsaacLab/blob/main/CONTRIBUTORS.md).
# All rights reserved.
#
# SPDX-License-Identifier: BSD-3-Clause

"""Functions to specify the symmetry in the observation and action space for M20."""

from __future__ import annotations

import functools
from typing import TYPE_CHECKING

import torch
from tensordict import TensorDict

if TYPE_CHECKING:
    from isaaclab.envs import ManagerBasedRLEnv

# specify the functions that are available for import
__all__ = ["compute_symmetric_states", "equivariance_cfg"]


@torch.no_grad()
def compute_symmetric_states(
    env: ManagerBasedRLEnv,
    obs: TensorDict | None = None,
    actions: torch.Tensor | None = None,
):
    """Augments the given observations and actions by applying symmetry transformations.

    This function creates augmented versions of the provided observations and actions by applying
    four symmetrical transformations: original, left-right, front-back, and diagonal. The symmetry
    transformations are beneficial for reinforcement learning tasks by providing additional
    diverse data without requiring additional data collection.

    Args:
        env: The environment instance.
        obs: The original observation tensor dictionary. Defaults to None.
        actions: The original actions tensor. Defaults to None.

    Returns:
        Augmented observations and actions tensors, or None if the respective input was None.
    """
    if obs is None and actions is None:
        return None, None

    # Actions and observations both use the configured leg-then-wheel order.
    joint_names = tuple(env.unwrapped.cfg.joint_names)

    obs_aug = None
    if obs is not None:
        obs_aug = obs.repeat(4)
        for key in ("policy", "critic"):
            if key not in obs:
                continue
            values = obs[key]
            transformed = []
            for kind in ("left_right", "front_back"):
                perm, sign = _policy_obs_symmetry(
                    kind, values.shape[-1], key == "critic" and values.shape[-1] > 56, joint_names, str(values.device)
                )
                transformed.append(values[:, perm] * sign)
            diagonal = transformed[0][:, perm] * sign
            obs_aug[key] = torch.cat([values, *transformed, diagonal])

    # actions
    if actions is not None:
        batch_size = actions.shape[0]
        # since we have 4 different symmetries, we need to augment the batch size by 4
        actions_aug = torch.zeros(batch_size * 4, actions.shape[1], device=actions.device)
        # -- original
        actions_aug[:batch_size] = actions[:]
        # -- left-right
        actions_aug[batch_size : 2 * batch_size] = _transform_actions_left_right(actions, joint_names)
        # -- front-back
        actions_aug[2 * batch_size : 3 * batch_size] = _transform_actions_front_back(actions, joint_names)
        # -- diagonal
        actions_aug[3 * batch_size :] = _transform_actions_front_back(
            actions_aug[batch_size : 2 * batch_size], joint_names
        )
    else:
        actions_aug = None

    return obs_aug, actions_aug


def _transform_actions_left_right(actions: torch.Tensor, joint_names: tuple[str, ...]) -> torch.Tensor:
    """Applies a left-right symmetry transformation to the actions tensor.

    This function modifies the given actions tensor by applying transformations
    that represent a symmetry with respect to the left-right axis. This includes
    flipping the joint positions, joint velocities, and last actions for the
    M20 robot.

    Args:
        actions: The actions tensor to be transformed.
        joint_names: The robot's joint names, in the order of the actions.

    Returns:
        The transformed actions tensor with left-right symmetry applied.
    """
    perm, sign = _joint_symmetry("left_right", joint_names, str(actions.device))
    return actions[:, perm] * sign


def _transform_actions_front_back(actions: torch.Tensor, joint_names: tuple[str, ...]) -> torch.Tensor:
    """Applies a front-back symmetry transformation to the actions tensor.

    This function modifies the given actions tensor by applying transformations
    that represent a symmetry with respect to the front-back axis. This includes
    flipping the joint positions, joint velocities, and last actions for the
    M20 robot.

    Args:
        actions: The actions tensor to be transformed.
        joint_names: The robot's joint names, in the order of the actions.

    Returns:
        The transformed actions tensor with front-back symmetry applied.
    """
    perm, sign = _joint_symmetry("front_back", joint_names, str(actions.device))
    return actions[:, perm] * sign


# signs of the base lin vel, ang vel, projected gravity, and velocity command columns
_BASE_SIGNS = {
    "left_right": (1, -1, 1, -1, 1, -1, 1, -1, 1, 1, -1, -1),
    "front_back": (-1, 1, 1, 1, -1, -1, -1, 1, 1, -1, 1, -1),
}
# side and end letters swapped, and joint types negated, per transform
_JOINT_SWAPS = {"left_right": str.maketrans("lr", "rl"), "front_back": str.maketrans("fh", "hf")}
_NEGATED_JOINTS = {"left_right": ("hipx_joint",), "front_back": ("hipy_joint", "knee_joint", "wheel_joint")}
# height-scan grid dimension flipped per transform, for the (11, 17) grid
_HEIGHT_SCAN_FLIP_DIM = {"left_right": 0, "front_back": 1}


def _joint_permutation(kind: str, joint_names: tuple[str, ...]) -> tuple[list[int], list[float]]:
    """Source joint index and sign of each joint for a transform, resolved from the joint names."""
    perm = [joint_names.index(name[:2].translate(_JOINT_SWAPS[kind]) + name[2:]) for name in joint_names]
    sign = [-1.0 if name[3:] in _NEGATED_JOINTS[kind] else 1.0 for name in joint_names]
    return perm, sign


@functools.cache
def _joint_symmetry(kind: str, joint_names: tuple[str, ...], device: str) -> tuple[torch.Tensor, torch.Tensor]:
    """Column permutation and signs of a transform over the joints, cached per joint order and device."""
    perm, sign = _joint_permutation(kind, joint_names)
    return torch.tensor(perm, dtype=torch.long, device=device), torch.tensor(sign, device=device)


@functools.cache
def _policy_obs_symmetry(
    kind: str, num_obs: int, height_scan: bool, joint_names: tuple[str, ...], device: str
) -> tuple[torch.Tensor, torch.Tensor]:
    """Column permutation and signs of a transform over the policy observation, cached per joint order and device."""
    perm = list(range(num_obs))
    sign = [1] * num_obs
    base = num_obs - 44 - (187 if height_scan else 0)
    if base not in (9, 12):
        raise ValueError(f"Unexpected M20 observation width {num_obs}")
    sign[:base] = _BASE_SIGNS[kind][-base:]
    # joint positions, joint velocities, and last actions
    joint_perm, joint_sign = _joint_permutation(kind, joint_names)
    sign[base : base + 12] = joint_sign[:12]
    perm[base : base + 12] = [base + joint for joint in joint_perm[:12]]
    for start in (base + 12, base + 28):
        perm[start : start + 16] = [start + joint for joint in joint_perm]
        sign[start : start + 16] = joint_sign
    # note: this is hard-coded for grid-pattern of ordering "xy" and size (1.6, 1.0)
    if height_scan:
        grid = torch.arange(56, 243).view(11, 17).flip(dims=[_HEIGHT_SCAN_FLIP_DIM[kind]])
        perm[56:243] = grid.flatten().tolist()
    return (
        torch.tensor(perm, dtype=torch.long, device=device),
        torch.tensor(sign, device=device),
    )


def equivariance_cfg(joint_names: tuple[str, ...], *, height_scan: bool) -> dict:
    """Return serializable left-right rules in the same order as the augmentation callback."""

    def observation(width: int) -> dict:
        indices, signs = _policy_obs_symmetry("left_right", width, width == 243, joint_names, "cpu")
        return {"permutation": indices.tolist(), "signs": signs.tolist()}

    indices, signs = _joint_permutation("left_right", joint_names)
    return {
        "observations": {"policy": observation(53), "critic": observation(243 if height_scan else 56)},
        "actions": {"permutation": indices, "signs": [int(sign) for sign in signs]},
    }
