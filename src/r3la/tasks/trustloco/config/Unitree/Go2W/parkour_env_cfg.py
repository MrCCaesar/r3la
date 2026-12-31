from isaaclab.actuators import DelayedPDActuatorCfg
from isaaclab.managers import SceneEntityCfg
from isaaclab.sensors import ContactSensorCfg
from isaaclab.utils import configclass, replace

from r3la.assets.assets.robots.go2w import GO2W_CFG
from r3la.tasks.trustloco import mdp
from r3la.tasks.trustloco.trustloco_env_cfg import TrustLocoEnvCfg

LEGS = ("FL", "FR", "RL", "RR")


@configclass
class Go2WEnvCfg(TrustLocoEnvCfg):
    def __post_init__(self):
        super().__post_init__()
        self.scene.robot = replace(GO2W_CFG, prim_path="{ENV_REGEX_NS}/Robot")
        self.scene.contact_forces = ContactSensorCfg(
            prim_path="{ENV_REGEX_NS}/Robot/.*", history_length=self.decimation + 1, update_period=self.sim.dt
        )
        legs = [f"{leg}_{joint}_joint" for leg in LEGS for joint in ("hip", "thigh", "calf")]
        wheels = [f"{leg}_foot_joint" for leg in LEGS]
        leg_pattern = ".*_(hip|thigh|calf)_joint"
        wheel_pattern = ".*_foot_joint"
        self.scene.robot.actuators = {
            "drive": DelayedPDActuatorCfg(
                joint_names_expr=[".*"],
                stiffness={leg_pattern: 40.0, wheel_pattern: 0.0},
                damping={leg_pattern: 1.0, wheel_pattern: 0.5},
                armature={leg_pattern: 0.0, wheel_pattern: 0.001},
                min_delay=0,
                max_delay=4,
            )
        }
        self.actions.legs = mdp.JointPositionActionCfg(
            asset_name="robot",
            joint_names=legs,
            preserve_order=True,
            scale=0.25,
            clip={
                pattern: (q0 - 5, q0 + 5)
                for pattern, q0 in self.scene.robot.init_state.joint_pos.items()
                if pattern != wheel_pattern
            },
        )
        self.actions.wheels = mdp.JointVelocityActionCfg(
            asset_name="robot",
            joint_names=wheels,
            preserve_order=True,
            scale=10.0,
            use_default_offset=False,
            clip={wheel_pattern: (-200.0, 200.0)},
        )
        policy = self.observations.policy
        policy.joint_position.scale = (1.0,) * len(legs) + (0.0,) * len(wheels)
        for term in (policy.joint_position, policy.joint_velocity, self.observations.priv.value):
            term.params["asset_cfg"] = SceneEntityCfg("robot", joint_names=legs + wheels, preserve_order=True)
        for term in (self.rewards.leg_acceleration, self.rewards.leg_velocity, self.rewards.posture):
            term.params["asset_cfg"] = SceneEntityCfg("robot", joint_names=legs)
        self.rewards.wheel_acceleration.params["asset_cfg"] = SceneEntityCfg("robot", joint_names=wheels)
        self.rewards.hips.params["asset_cfg"] = SceneEntityCfg("robot", joint_names=".*_hip_joint")
        self.commands.course = mdp.CourseCfg()
        self.observations.depth.value.params["offset"] = (0.31, 0.0, 0.09)
        self.events.domain.params["base"] = "base"
        feet = [f"{leg}_foot" for leg in LEGS]
        self.terminations.base_collision.params["sensor_cfg"] = SceneEntityCfg("contact_forces", body_names="base")
        self.rewards.collision.params["sensor_cfg"] = SceneEntityCfg("contact_forces", body_names=".*_(thigh|calf)")
        self.rewards.edge.params["asset_cfg"] = SceneEntityCfg("robot", body_names=feet, preserve_order=True)
        for term in (self.rewards.edge, self.rewards.stumble):
            term.params["sensor_cfg"] = SceneEntityCfg("contact_forces", body_names=feet, preserve_order=True)
        self.observations.priv.value.params["sensor_cfg"] = SceneEntityCfg(
            "contact_forces", body_names=[feet[i] for i in (1, 0, 3, 2)], preserve_order=True
        )
