# Copyright (c) 2022-2026, The Isaac Lab Project Developers (https://github.com/isaac-sim/IsaacLab/blob/main/CONTRIBUTORS.md).
# All rights reserved.
#
# SPDX-License-Identifier: BSD-3-Clause

"""Configuration for the DeepRobotics M20 velocity-tracking environment on flat terrain."""

from isaaclab.utils import configclass

from .rough_env_cfg import DeeproboticsM20RoughEnvCfg


@configclass
class DeeproboticsM20FlatEnvCfg(DeeproboticsM20RoughEnvCfg):
    def __post_init__(self):
        # post init of parent
        super().__post_init__()

        # physics
        newton_mjwarp = self.sim.physics.newton_mjwarp
        newton_mjwarp.solver_cfg.njmax = 65
        newton_mjwarp.solver_cfg.nconmax = 35
        self.sim.physics.default = newton_mjwarp
        # scene
        self.scene.terrain.terrain_type = "plane"
        self.scene.terrain.terrain_generator = None
        self.scene.height_scanner = None
        # observations
        self.observations.policy.height_scan = None
        self.observations.critic.height_scan = None

        # override rewards
        self.rewards.base_height_l2.params["sensor_cfg"] = None
        # no terrain curriculum
        self.curriculum.terrain_levels = None
        self.curriculum.gait_level = None

        # If the weight of rewards is 0, set rewards to None
        if self.__class__.__name__ == "DeeproboticsM20FlatEnvCfg":
            self.disable_zero_weight_rewards()
