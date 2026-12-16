# Copyright (c) 2022-2026, The Isaac Lab Project Developers (https://github.com/isaac-sim/IsaacLab/blob/main/CONTRIBUTORS.md).
# All rights reserved.
#
# SPDX-License-Identifier: BSD-3-Clause

from isaaclab.utils import configclass

from isaaclab_rl.rsl_rl import RslRlSymmetryCfg

try:
    from isaaclab_rl.rsl_rl import (
        RslRlMLPModelCfg,
        RslRlQMLPModelCfg,
        RslRlResidualMLPCfg,
        RslRlResidualMLPModelCfg,
        RslRlSacAlgorithmCfg,
        RslRlSacRunnerCfg,
    )
except ImportError:
    from .sac_cfg_30 import (
        RslRlMLPModelCfg,
        RslRlQMLPModelCfg,
        RslRlResidualMLPCfg,
        RslRlResidualMLPModelCfg,
        RslRlSacAlgorithmCfg,
        RslRlSacRunnerCfg,
    )

from r3la.tasks.velocity.mdp.symmetry import m20


@configclass
class DeeproboticsM20FlatSACRunnerCfg(RslRlSacRunnerCfg):
    """FlashSAC runner configuration for flat DeepRobotics M20 velocity tracking."""

    num_steps_per_env = 8
    max_iterations = 5300
    save_interval = 500
    experiment_name = "deeprobotics_m20_flat_sac"
    obs_groups = {"actor": ["policy"], "critic": ["policy"]}
    actor = RslRlResidualMLPModelCfg(
        hidden_dims=[],
        activation="relu",
        network_cfg=RslRlResidualMLPCfg(hidden_dim=128, num_blocks=2),
        distribution_cfg=RslRlMLPModelCfg.SquashedGaussianDistributionCfg(action_range=(-2.0, 2.0)),
    )
    critic = RslRlQMLPModelCfg(
        hidden_dims=[],
        activation="relu",
        network_cfg=RslRlResidualMLPCfg(hidden_dim=256, num_blocks=2),
    )
    algorithm = RslRlSacAlgorithmCfg(
        gamma=0.99,
        num_updates=64,
        actor_learning_rate=3.0e-4,
        critic_learning_rate=3.0e-4,
        alpha_learning_rate=3.0e-4,
        learning_rate_schedule="cosine",
        final_learning_rate_ratio=0.5,
        num_schedule_updates=96_000,
        num_warmup_transitions=8192,
        use_cuda_graph=True,
    )


@configclass
class DeeproboticsM20RoughSACRunnerCfg(DeeproboticsM20FlatSACRunnerCfg):
    """FlashSAC runner configuration for rough DeepRobotics M20 velocity tracking, tuned with ``--num_envs 1024``."""

    max_iterations = 25000
    experiment_name = "deeprobotics_m20_rough_sac"
    algorithm = RslRlSacAlgorithmCfg(
        actor_learning_rate=3.0e-4,
        critic_learning_rate=3.0e-4,
        alpha_learning_rate=3.0e-4,
        use_cuda_graph=True,
    )


@configclass
class DeeproboticsM20FlatSACRunnerWithSymmetryCfg(DeeproboticsM20FlatSACRunnerCfg):
    """Configuration for the SAC agent with symmetry augmentation."""

    algorithm = RslRlSacAlgorithmCfg(
        gamma=0.99,
        num_updates=64,
        actor_learning_rate=3.0e-4,
        critic_learning_rate=3.0e-4,
        alpha_learning_rate=3.0e-4,
        learning_rate_schedule="cosine",
        final_learning_rate_ratio=0.5,
        num_schedule_updates=96_000,
        num_warmup_transitions=8192,
        use_cuda_graph=True,
        symmetry_cfg=RslRlSymmetryCfg(use_data_augmentation=True, data_augmentation_func=m20.compute_symmetric_states),
    )


@configclass
class DeeproboticsM20RoughSACRunnerWithSymmetryCfg(DeeproboticsM20RoughSACRunnerCfg):
    """Configuration for the SAC agent with symmetry augmentation."""

    # all the other settings are inherited from the parent class
    algorithm = RslRlSacAlgorithmCfg(
        actor_learning_rate=3.0e-4,
        critic_learning_rate=3.0e-4,
        alpha_learning_rate=3.0e-4,
        use_cuda_graph=True,
        symmetry_cfg=RslRlSymmetryCfg(use_data_augmentation=True, data_augmentation_func=m20.compute_symmetric_states),
    )
