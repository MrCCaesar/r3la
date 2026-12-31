from isaaclab.sensors import ContactSensorCfg
from isaaclab.utils import configclass, replace

from r3la.assets.assets.robots.go2w import GO2W_CFG
from r3la.tasks.trustloco.mdp.actions import HybridDriveCfg
from r3la.tasks.trustloco.mdp.commands import CourseCfg
from r3la.tasks.trustloco.trustloco_env_cfg import TrustLocoEnvCfg

LEGS = ("FL", "FR", "RL", "RR")


@configclass
class Go2WEnvCfg(TrustLocoEnvCfg):
    def __post_init__(self):
        super().__post_init__()
        self.scene.robot = replace(GO2W_CFG, prim_path="{ENV_REGEX_NS}/Robot")
        self.scene.contact_forces = ContactSensorCfg(
            prim_path="{ENV_REGEX_NS}/Robot/[^/]*", history_length=3, update_period=0.005
        )
        self.actions.drive = HybridDriveCfg(
            joints=tuple(f"{leg}_{joint}_joint" for leg in LEGS for joint in ("hip", "thigh", "calf", "foot")),
            wheels=tuple(f"{leg}_foot_joint" for leg in LEGS),
            hips=tuple(f"{leg}_hip_joint" for leg in LEGS),
            gains=(40.0, 1.0, 0.5, 0.25, 10.0),
        )
        self.commands.course = CourseCfg(
            base="base",
            feet=tuple(f"{leg}_foot" for leg in LEGS),
            penalized=".*_(thigh|calf)",
            camera=(0.31, 0.0, 0.09),
            contact_order=(1, 0, 3, 2),
        )
        self.events.domain.params["base"] = self.commands.course.base
