from __future__ import annotations

import math
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, ClassVar

import torch

from isaaclab.managers import CurriculumTermCfg, ManagerTermBase

if TYPE_CHECKING:
    from isaaclab.envs import ManagerBasedRLEnv


class gait_level_modify_reward_weight(ManagerTermBase):
    """Modify the reward weight based on the gait level."""

    name: ClassVar[str] = "gait_level_modify_reward_weight"
    default_cfg: ClassVar[dict[str, Any]] = {
        "gait_level": 0.0,
        "reward_weight": 1.0,
    }

    def __init__(self, cfg: CurriculumTermCfg, env: ManagerBasedRLEnv) -> None:
        super().__init__(cfg, env)

        # retrieve parameters and cache reward term base weights
        term_names: list[str] = cfg.params["term_names"]
        self._min_level: float = cfg.params.get("min_level", 0.0)
        self._max_level: float = cfg.params.get("max_level", 3.0)
        self._base_weights: dict[str, float] = {
            name: env.reward_manager.get_term_cfg(name).weight for name in term_names
        }

        self._apply_scale(env, self._compute_scale(env))

    def _compute_scale(self, env: ManagerBasedRLEnv) -> float:
        terrain = env.scene.terrain
        if getattr(terrain, "terrain_levels", None) is None or terrain.terrain_levels.numel() == 0:
            mean_val = 0.0
        else:
            mean_val = float(torch.mean(terrain.terrain_levels.float()).item())

        if math.isnan(mean_val) or math.isinf(mean_val):
            mean_val = 0.0

        if mean_val <= self._min_level:
            return 0.0
        elif mean_val < self._max_level:
            return math.exp(mean_val - self._max_level)
        else:
            return 1.0

    def _apply_scale(self, env: ManagerBasedRLEnv, scale: float) -> None:
        for name, base_weight in self._base_weights.items():
            term_cfg = env.reward_manager.get_term_cfg(name)
            term_cfg.weight = base_weight * scale
            env.reward_manager.set_term_cfg(name, term_cfg)

    def __call__(
        self,
        env: ManagerBasedRLEnv,
        env_ids: Sequence[int],
        term_names: list[str],
        min_level: float = 0.0,
        max_level: float = 3.0,
    ) -> float:
        scale = self._compute_scale(env)
        self._apply_scale(env, scale)
        return scale


def command_levels_vel(
    env: ManagerBasedRLEnv,
    env_ids: Sequence[int],
    reward_term_name: str,
    range_multiplier: Sequence[float] = (0.1, 1.0),
) -> None:
    """command_levels_vel"""
    base_velocity_ranges = env.command_manager.get_term("base_velocity").cfg.ranges
    # Get original velocity ranges (ONLY ON FIRST EPISODE)
    if env.common_step_counter == 0:
        env._original_vel_x = torch.tensor(base_velocity_ranges.lin_vel_x, device=env.device)
        env._original_vel_y = torch.tensor(base_velocity_ranges.lin_vel_y, device=env.device)
        env._initial_vel_x = env._original_vel_x * range_multiplier[0]
        env._final_vel_x = env._original_vel_x * range_multiplier[1]
        env._initial_vel_y = env._original_vel_y * range_multiplier[0]
        env._final_vel_y = env._original_vel_y * range_multiplier[1]

        # Initialize command ranges to initial values
        base_velocity_ranges.lin_vel_x = env._initial_vel_x.tolist()
        base_velocity_ranges.lin_vel_y = env._initial_vel_y.tolist()

    # avoid updating command curriculum at each step since the maximum command is common to all envs
    if env.common_step_counter % env.max_episode_length == 0:
        episode_sums = env.reward_manager._episode_sums[reward_term_name]
        reward_term_cfg = env.reward_manager.get_term_cfg(reward_term_name)
        delta_command = torch.tensor([-0.1, 0.1], device=env.device)

        # If the tracking reward is above 80% of the maximum, increase the range of commands
        if torch.mean(episode_sums[env_ids]) / env.max_episode_length_s > 0.8 * reward_term_cfg.weight:
            new_vel_x = torch.tensor(base_velocity_ranges.lin_vel_x, device=env.device) + delta_command
            new_vel_y = torch.tensor(base_velocity_ranges.lin_vel_y, device=env.device) + delta_command

            # Clamp to ensure we don't exceed final ranges
            new_vel_x = torch.clamp(new_vel_x, min=env._final_vel_x[0], max=env._final_vel_x[1])
            new_vel_y = torch.clamp(new_vel_y, min=env._final_vel_y[0], max=env._final_vel_y[1])

            # Update ranges
            base_velocity_ranges.lin_vel_x = new_vel_x.tolist()
            base_velocity_ranges.lin_vel_y = new_vel_y.tolist()

    return torch.tensor(base_velocity_ranges.lin_vel_x[1], device=env.device)
