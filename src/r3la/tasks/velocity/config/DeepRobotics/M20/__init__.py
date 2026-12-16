# Copyright (c) 2022-2026, The Isaac Lab Project Developers (https://github.com/isaac-sim/IsaacLab/blob/main/CONTRIBUTORS.md).
# All rights reserved.
#
# SPDX-License-Identifier: BSD-3-Clause

"""ANYmal-D velocity-tracking locomotion environments."""

import gymnasium as gym

from . import agents

##
# Register Gym environments.
##

gym.register(
    id="Isaac-Velocity-Flat-DeepRobotics-M20-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": f"{__name__}.flat_env_cfg:DeeproboticsM20FlatEnvCfg",
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DeeproboticsM20FlatPPORunnerCfg",
        "rsl_rl_sac_cfg_entry_point": f"{agents.__name__}.rsl_rl_sac_cfg:DeeproboticsM20FlatSACRunnerCfg",
        "default_agent": "rsl_rl",
        "rsl_rl_ppo_se_mlp_cfg_entry_point": f"{agents.__name__}.rsl_rl_se_cfg:M20FlatSEPPOCfg",
        "rsl_rl_sac_se_mlp_cfg_entry_point": f"{agents.__name__}.rsl_rl_se_cfg:M20FlatSESACCfg",
        "rsl_rl_ppo_se_gru_cfg_entry_point": f"{agents.__name__}.rsl_rl_se_cfg:M20FlatSERecurrentPPOCfg",
        "rsl_rl_recurrent_cfg_entry_point": (
            f"{agents.__name__}.rsl_rl_ppo_cfg:DeeproboticsM20FlatPPORunnerRecurrentCfg"
        ),
        "rsl_rl_distillation_cfg_entry_point": (
            f"{agents.__name__}.rsl_rl_distillation_cfg:DeeproboticsM20DistillationRunnerCfg"
        ),
        "rsl_rl_distillation_recurrent_cfg_entry_point": (
            f"{agents.__name__}.rsl_rl_distillation_cfg:DeeproboticsM20DistillationRunnerRecurrentCfg"
        ),
        "rsl_rl_ppo_with_symmetry_cfg_entry_point": (
            f"{agents.__name__}.rsl_rl_ppo_cfg:DeeproboticsM20FlatPPORunnerWithSymmetryCfg"
        ),
        "rsl_rl_sac_with_symmetry_cfg_entry_point": (
            f"{agents.__name__}.rsl_rl_sac_cfg:DeeproboticsM20FlatSACRunnerWithSymmetryCfg"
        ),
    },
)

gym.register(
    id="Isaac-Velocity-Rough-DeepRobotics-M20-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": f"{__name__}.rough_env_cfg:DeeproboticsM20RoughEnvCfg",
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DeeproboticsM20RoughPPORunnerCfg",
        "rsl_rl_sac_cfg_entry_point": f"{agents.__name__}.rsl_rl_sac_cfg:DeeproboticsM20RoughSACRunnerCfg",
        "default_agent": "rsl_rl",
        "rsl_rl_ppo_se_mlp_cfg_entry_point": f"{agents.__name__}.rsl_rl_se_cfg:M20RoughSEPPOCfg",
        "rsl_rl_sac_se_mlp_cfg_entry_point": f"{agents.__name__}.rsl_rl_se_cfg:M20RoughSESACCfg",
        "rsl_rl_ppo_with_symmetry_cfg_entry_point": (
            f"{agents.__name__}.rsl_rl_ppo_cfg:DeeproboticsM20RoughPPORunnerWithSymmetryCfg"
        ),
        "rsl_rl_sac_with_symmetry_cfg_entry_point": (
            f"{agents.__name__}.rsl_rl_sac_cfg:DeeproboticsM20RoughSACRunnerWithSymmetryCfg"
        ),
    },
)
