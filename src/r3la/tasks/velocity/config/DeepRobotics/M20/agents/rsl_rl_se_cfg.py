"""Left-right equivariant variants of the M20 velocity runners."""

from dataclasses import MISSING, fields

from isaaclab.utils import configclass

from isaaclab_rl.rsl_rl import RslRlMLPModelCfg, RslRlRNNModelCfg

from r3la.tasks.velocity.mdp.symmetry.m20 import equivariance_cfg

from ..joints import LEG_JOINT_NAMES, WHEEL_JOINT_NAMES
from .rsl_rl_ppo_cfg import (
    DeeproboticsM20FlatPPORunnerCfg,
    DeeproboticsM20FlatPPORunnerRecurrentCfg,
    DeeproboticsM20RoughPPORunnerCfg,
)
from .rsl_rl_sac_cfg import DeeproboticsM20FlatSACRunnerCfg, DeeproboticsM20RoughSACRunnerCfg, RslRlResidualMLPCfg


@configclass
class _SEMLPCfg(RslRlMLPModelCfg):
    equivariance_cfg: dict = MISSING
    network_cfg: RslRlResidualMLPCfg | None = None


@configclass
class _SEGRUCfg(RslRlRNNModelCfg):
    equivariance_cfg: dict = MISSING


def _set_models(cfg, *, rough: bool, sac: bool = False, recurrent: bool = False):
    mirror = equivariance_cfg(tuple(LEG_JOINT_NAMES + WHEEL_JOINT_NAMES), height_scan=rough)
    for role in ("actor", "critic"):
        source = getattr(cfg, role)
        params = {f.name: getattr(source, f.name) for f in fields(source) if f.init}
        params["equivariance_cfg"] = mirror
        params["class_name"] = "SEMLPModel"
        if recurrent:
            params.update(class_name="SEGRUModel", rnn_type="gru")
        if sac:
            params["network_cfg"].class_name = "ResidualSEMLP"
            if role == "critic":
                params["class_name"] = "QSEMLPModel"
        elif role == "actor":
            params["distribution_cfg"].class_name = "SEGaussianDistribution"
        setattr(cfg, role, (_SEGRUCfg if recurrent else _SEMLPCfg)(**params))
    cfg.experiment_name += "_se_gru" if recurrent else "_se_mlp"


@configclass
class M20FlatSEPPOCfg(DeeproboticsM20FlatPPORunnerCfg):
    def __post_init__(self):
        super().__post_init__()
        _set_models(self, rough=False)


@configclass
class M20RoughSEPPOCfg(DeeproboticsM20RoughPPORunnerCfg):
    def __post_init__(self):
        _set_models(self, rough=True)


@configclass
class M20FlatSERecurrentPPOCfg(DeeproboticsM20FlatPPORunnerRecurrentCfg):
    def __post_init__(self):
        super().__post_init__()
        _set_models(self, rough=False, recurrent=True)


@configclass
class M20FlatSESACCfg(DeeproboticsM20FlatSACRunnerCfg):
    def __post_init__(self):
        _set_models(self, rough=False, sac=True)


@configclass
class M20RoughSESACCfg(DeeproboticsM20RoughSACRunnerCfg):
    def __post_init__(self):
        _set_models(self, rough=True, sac=True)
