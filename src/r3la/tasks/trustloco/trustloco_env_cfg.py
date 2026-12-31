"""Robot-independent TrustLoco manager configuration."""

from dataclasses import MISSING

import isaaclab.sim as sim_utils
from isaaclab.assets import ArticulationCfg
from isaaclab.envs import ManagerBasedRLEnvCfg, mdp
from isaaclab.managers import (
    CurriculumTermCfg,
    EventTermCfg,
    ObservationGroupCfg,
    ObservationTermCfg,
    RewardTermCfg,
    TerminationTermCfg,
)
from isaaclab.scene import InteractiveSceneCfg
from isaaclab.sensors import ContactSensorCfg
from isaaclab.terrains import TerrainImporterCfg
from isaaclab.utils import configclass
from isaaclab_ov.physics import OvPhysxCfg

from isaaclab_tasks.utils import PresetCfg

from .mdp import curriculum, events, rewards
from .mdp import observations as obs
from .mdp import terminations as done
from .mdp.actions import HybridDriveCfg
from .mdp.commands import CourseCfg
from .mdp.terrain import ParkourImporter, ParkourMapCfg


@configclass
class PhysicsCfg(PresetCfg):
    ovphysx = OvPhysxCfg(gpu_max_rigid_patch_count=10 * 2**15)
    default = ovphysx


@configclass
class SceneCfg(InteractiveSceneCfg):
    robot: ArticulationCfg = MISSING
    contact_forces: ContactSensorCfg = MISSING
    terrain = TerrainImporterCfg(
        class_type=ParkourImporter,
        prim_path="/World/ground",
        terrain_type="generator",
        terrain_generator=ParkourMapCfg(),
        collision_group=-1,
        max_init_terrain_level=5,
        visual_material=None,
        physics_material=sim_utils.PhysxRigidBodyMaterialCfg(
            friction_combine_mode="multiply", static_friction=1.0, dynamic_friction=1.0
        ),
    )


@configclass
class PolicyCfg(ObservationGroupCfg):
    base = ObservationTermCfg(func=obs.base, clip=(-100.0, 100.0))
    joints = ObservationTermCfg(func=obs.joints, clip=(-100.0, 100.0))
    action = ObservationTermCfg(func=obs.action, clip=(-100.0, 100.0))
    history_length: int = 11
    history_order: str = "time"
    history_newest_first: bool = False
    flatten_history_dim: bool = True
    concatenate_terms: bool = True
    concatenate_dim: int = -1


@configclass
class ScanCfg(ObservationGroupCfg):
    value = ObservationTermCfg(func=obs.scan)


@configclass
class PrivCfg(ObservationGroupCfg):
    value = ObservationTermCfg(func=obs.priv)


@configclass
class VelocityCfg(ObservationGroupCfg):
    value = ObservationTermCfg(func=obs.velocity, clip=(-100.0, 100.0))


@configclass
class DepthCfg(ObservationGroupCfg):
    value = ObservationTermCfg(func=obs.depth)


@configclass
class FrameNewCfg(ObservationGroupCfg):
    value = ObservationTermCfg(func=obs.frame_new)


@configclass
class TerrainIdCfg(ObservationGroupCfg):
    value = ObservationTermCfg(func=obs.terrain_id)


@configclass
class ObservationsCfg:
    policy = PolicyCfg()
    scan = ScanCfg()
    velocity = VelocityCfg()
    priv = PrivCfg()
    depth = DepthCfg()
    frame_new = FrameNewCfg()
    terrain_id = TerrainIdCfg()


@configclass
class RewardsCfg:
    target = RewardTermCfg(func=rewards.target, weight=2)
    heading = RewardTermCfg(func=rewards.heading, weight=1)
    failed = RewardTermCfg(func=rewards.failed, weight=-1)
    vertical = RewardTermCfg(func=rewards.vertical, weight=-1)
    angular = RewardTermCfg(func=rewards.angular, weight=-0.05)
    orientation = RewardTermCfg(func=rewards.orientation, weight=-1)
    leg_acceleration = RewardTermCfg(func=rewards.leg_acceleration, weight=-2.5e-7)
    wheel_acceleration = RewardTermCfg(func=rewards.wheel_acceleration, weight=-2.5e-7)
    leg_velocity = RewardTermCfg(func=rewards.leg_velocity, weight=-0.00001)
    collision = RewardTermCfg(func=rewards.collision, weight=-5)
    action_change = RewardTermCfg(func=rewards.action_change, weight=-0.01)
    torque_change = RewardTermCfg(func=rewards.torque_change, weight=-1e-7)
    torques = RewardTermCfg(func=rewards.torques, weight=-0.0002)
    torque_limits = RewardTermCfg(func=rewards.torque_limits, weight=-0.7)
    velocity_limits = RewardTermCfg(func=rewards.velocity_limits, weight=-0.7)
    position_limits = RewardTermCfg(func=rewards.position_limits, weight=-3)
    hips = RewardTermCfg(func=rewards.hips, weight=-0.31)
    posture = RewardTermCfg(func=rewards.posture, weight=-0.04)
    stumble = RewardTermCfg(func=rewards.stumble, weight=-1)
    edge = RewardTermCfg(func=rewards.edge, weight=-0.5)


@configclass
class TerminationsCfg:
    base_collision = TerminationTermCfg(func=done.base_collision)
    tilt = TerminationTermCfg(func=done.tilt)
    fall = TerminationTermCfg(func=done.fall)
    outside = TerminationTermCfg(func=done.outside)
    success = TerminationTermCfg(func=done.success, time_out=True)
    time_out = TerminationTermCfg(func=done.timeout, time_out=True)


@configclass
class EventsCfg:
    domain = EventTermCfg(func=events.randomize_body, mode="startup", params={"base": MISSING})
    pose = EventTermCfg(
        func=mdp.reset_root_state_uniform, mode="reset", params={"pose_range": {}, "velocity_range": {}}
    )
    joints = EventTermCfg(
        func=mdp.reset_joints_by_scale,
        mode="reset",
        params={"position_range": (0.75, 1.25), "velocity_range": (0.0, 0.0)},
    )
    push = EventTermCfg(
        func=mdp.push_by_setting_velocity,
        mode="interval",
        interval_range_s=(12.0, 12.0),
        params={"velocity_range": {"x": (-0.5, 0.5), "y": (-0.5, 0.5)}},
    )


@configclass
class ActionsCfg:
    drive: HybridDriveCfg = MISSING


@configclass
class CommandsCfg:
    course: CourseCfg = MISSING


@configclass
class CurriculumCfg:
    levels = CurriculumTermCfg(func=curriculum.levels)


@configclass
class TrustLocoEnvCfg(ManagerBasedRLEnvCfg):
    sim: sim_utils.SimulationCfg = sim_utils.SimulationCfg(dt=0.005, render_interval=4, physics=PhysicsCfg())
    decimation: int = 4
    episode_length_s: float = 20.0
    is_finite_horizon: bool = False
    scene: SceneCfg = SceneCfg(num_envs=4096, env_spacing=2.5)
    actions: ActionsCfg = ActionsCfg()
    commands: CommandsCfg = CommandsCfg()
    observations: ObservationsCfg = ObservationsCfg()
    events: EventsCfg = EventsCfg()
    rewards: RewardsCfg = RewardsCfg()
    terminations: TerminationsCfg = TerminationsCfg()
    curriculum: CurriculumCfg = CurriculumCfg()
