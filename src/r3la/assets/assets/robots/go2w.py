"""Go2-W model from TrustLoco 4577e8b, legged_gym/resources/robots/go2w_30_unitree."""

from pathlib import Path

import isaaclab.sim as sim
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets import ArticulationCfg
from isaaclab_ov.sim.schemas import PhysxArticulationCfg

GO2W_CFG = ArticulationCfg(
    spawn=sim.UrdfFileCfg(
        asset_path=str(Path(__file__).parent / "go2w" / "go2w.urdf"),
        fix_base=False,
        merge_fixed_joints=True,
        joint_drive=None,
        self_collision=True,
        activate_contact_sensors=True,
        articulation_props=PhysxArticulationCfg(
            enabled_self_collisions=True, solver_position_iteration_count=4, solver_velocity_iteration_count=1
        ),
    ),
    init_state=ArticulationCfg.InitialStateCfg(
        pos=(0.0, 0.0, 0.5),
        joint_pos={".*_hip_joint": 0.0, ".*_thigh_joint": 0.8, ".*_calf_joint": -1.5, ".*_foot_joint": 0.0},
    ),
    soft_joint_pos_limit_factor=0.98,
    actuators={
        "legs": ImplicitActuatorCfg(joint_names_expr=[".*_(hip|thigh|calf)_joint"], stiffness=0.0, damping=0.0),
        "wheels": ImplicitActuatorCfg(joint_names_expr=[".*_foot_joint"], stiffness=0.0, damping=0.0, armature=0.001),
    },
)
