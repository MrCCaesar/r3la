"""M20 SAC configuration fields missing from Isaac Lab 3.0. Other defaults come from RSL-RL."""

from dataclasses import MISSING

from isaaclab.utils import configclass

from isaaclab_rl.rsl_rl import RslRlBaseRunnerCfg, RslRlSymmetryCfg
from isaaclab_rl.rsl_rl import RslRlMLPModelCfg as BaseMLPCfg


@configclass
class RslRlMLPModelCfg(BaseMLPCfg):
    @configclass
    class SquashedGaussianDistributionCfg(BaseMLPCfg.DistributionCfg):
        class_name: str = "SquashedGaussianDistribution"
        action_range: tuple[float, float] = (-1.0, 1.0)


@configclass
class RslRlResidualMLPCfg:
    class_name: str = "ResidualMLP"
    hidden_dim: int = 256
    num_blocks: int = 2
    expansion: int = 4
    batch_norm_momentum: float = 0.01


@configclass
class RslRlResidualMLPModelCfg(RslRlMLPModelCfg):
    network_cfg: RslRlResidualMLPCfg = MISSING


@configclass
class RslRlQMLPModelCfg(RslRlResidualMLPModelCfg):
    class_name: str = "QMLPModel"


@configclass
class RslRlSacAlgorithmCfg:
    class_name: str = "SAC"
    replay_buffer_capacity: int = 10_000_000
    batch_size: int = 2048
    gamma: float = 0.98
    num_updates: int = 16
    actor_learning_rate: float = 1e-4
    critic_learning_rate: float = 1e-4
    alpha_learning_rate: float = 1e-4
    learning_rate_schedule: str = "constant"
    final_learning_rate_ratio: float = 0.5
    num_schedule_updates: int | None = None
    num_warmup_transitions: int = 100_000
    use_cuda_graph: bool = False
    symmetry_cfg: RslRlSymmetryCfg | None = None


@configclass
class RslRlSacRunnerCfg(RslRlBaseRunnerCfg):
    class_name: str = "OffPolicyRunner"
    compute_final_obs: bool = True
    actor: RslRlResidualMLPModelCfg = MISSING
    critic: RslRlQMLPModelCfg = MISSING
    algorithm: RslRlSacAlgorithmCfg = MISSING
