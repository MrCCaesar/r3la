"""Robot-independent TrustLoco manager configuration."""

from dataclasses import MISSING

from isaaclab_visualizers.viser import ViserBackendCfg

import isaaclab.sim as sim_utils
from isaaclab.assets import ArticulationCfg
from isaaclab.envs import ManagerBasedRLEnvCfg
from isaaclab.managers import (
    CurriculumTermCfg,
    EventTermCfg,
    ObservationGroupCfg,
    ObservationTermCfg,
    RecorderManagerBaseCfg,
    RecorderTermCfg,
    RewardTermCfg,
    TerminationTermCfg,
)
from isaaclab.managers.recorder_manager import DatasetExportMode
from isaaclab.scene import InteractiveSceneCfg
from isaaclab.sensors import ContactSensorCfg
from isaaclab.terrains import TerrainImporterCfg
from isaaclab.utils import configclass
from isaaclab.visualizers import VisualizerCfg
from isaaclab_ov.physics import OvPhysxCfg

from isaaclab_tasks.core.velocity.velocity_env_cfg import RoughPhysicsCfg
from isaaclab_tasks.utils import PresetCfg
from isaaclab_tasks.utils.presets import MultiBackendVisualizerCfg

from . import mdp, terrains


@configclass
class PhysicsCfg(PresetCfg):
    ovphysx = OvPhysxCfg(gpu_max_rigid_patch_count=2**19)
    newton_mjwarp = RoughPhysicsCfg().newton_mjwarp
    default = newton_mjwarp


@configclass
class SceneCfg(InteractiveSceneCfg):
    robot: ArticulationCfg = MISSING
    contact_forces: ContactSensorCfg = MISSING
    terrain = TerrainImporterCfg(
        class_type=terrains.ParkourImporter,
        prim_path="/World/ground",
        terrain_type="generator",
        terrain_generator=terrains.ParkourMapCfg(),
        collision_group=-1,
        max_init_terrain_level=5,
        visual_material=None,
        physics_material=sim_utils.PhysxRigidBodyMaterialCfg(
            friction_combine_mode="multiply", static_friction=1.0, dynamic_friction=1.0
        ),
    )


@configclass
class ObservationsCfg:
    @configclass
    class PolicyCfg(ObservationGroupCfg):
        angular_velocity = ObservationTermCfg(func=mdp.base_ang_vel, clip=(-100.0, 100.0), scale=0.25)
        attitude = ObservationTermCfg(func=mdp.roll_pitch, clip=(-100.0, 100.0))
        command = ObservationTermCfg(
            func=mdp.generated_commands, params={"command_name": "course"}, clip=(-100.0, 100.0)
        )
        joint_position = ObservationTermCfg(func=mdp.joint_pos_rel, params={"asset_cfg": MISSING}, clip=(-100.0, 100.0))
        joint_velocity = ObservationTermCfg(
            func=mdp.joint_vel, params={"asset_cfg": MISSING}, clip=(-100.0, 100.0), scale=0.05
        )
        action = ObservationTermCfg(func=mdp.last_action, clip=(-100.0, 100.0))

        def __post_init__(self):
            self.history_length = 11
            self.history_order = "time"
            self.history_newest_first = False
            self.flatten_history_dim = True
            self.concatenate_terms = True
            self.concatenate_dim = -1

    @configclass
    class ScanCfg(ObservationGroupCfg):
        value = ObservationTermCfg(func=mdp.scan)

    @configclass
    class PrivCfg(ObservationGroupCfg):
        value = ObservationTermCfg(func=mdp.priv, params={"sensor_cfg": MISSING, "asset_cfg": MISSING})

    @configclass
    class VelocityCfg(ObservationGroupCfg):
        value = ObservationTermCfg(func=mdp.base_lin_vel, scale=2.0, clip=(-100.0, 100.0))

    @configclass
    class DepthCfg(ObservationGroupCfg):
        value = ObservationTermCfg(func=mdp.DepthCamera, params={"offset": MISSING})

    @configclass
    class FrameNewCfg(ObservationGroupCfg):
        value = ObservationTermCfg(func=mdp.frame_new)

    @configclass
    class TerrainIdCfg(ObservationGroupCfg):
        value = ObservationTermCfg(func=mdp.terrain_id)

    policy: PolicyCfg = PolicyCfg()
    scan: ScanCfg = ScanCfg()
    velocity: VelocityCfg = VelocityCfg()
    priv: PrivCfg = PrivCfg()
    depth: DepthCfg = DepthCfg()
    frame_new: FrameNewCfg = FrameNewCfg()
    terrain_id: TerrainIdCfg = TerrainIdCfg()


@configclass
class RewardsCfg:
    target = RewardTermCfg(func=mdp.target, weight=2)
    heading = RewardTermCfg(func=mdp.heading, weight=1)
    failed = RewardTermCfg(func=mdp.is_terminated, weight=-1)
    vertical = RewardTermCfg(func=mdp.vertical, weight=-1)
    angular = RewardTermCfg(func=mdp.ang_vel_xy_l2, weight=-0.05)
    orientation = RewardTermCfg(func=mdp.orientation, weight=-1)
    leg_acceleration = RewardTermCfg(func=mdp.JointAcceleration, params={"asset_cfg": MISSING}, weight=-2.5e-7)
    wheel_acceleration = RewardTermCfg(func=mdp.JointAcceleration, params={"asset_cfg": MISSING}, weight=-2.5e-7)
    leg_velocity = RewardTermCfg(func=mdp.joint_vel_l2, params={"asset_cfg": MISSING}, weight=-0.00001)
    collision = RewardTermCfg(func=mdp.collision, params={"sensor_cfg": MISSING}, weight=-5)
    action_change = RewardTermCfg(func=mdp.action_change, weight=-0.01)
    torque_change = RewardTermCfg(func=mdp.TorqueChange, weight=-1e-7)
    torques = RewardTermCfg(func=mdp.joint_torques_l2, weight=-0.0002)
    torque_limits = RewardTermCfg(func=mdp.torque_limits, weight=-0.7)
    velocity_limits = RewardTermCfg(func=mdp.joint_vel_limits, params={"soft_ratio": 0.98}, weight=-0.7)
    position_limits = RewardTermCfg(func=mdp.joint_pos_limits, weight=-3)
    hips = RewardTermCfg(func=mdp.joint_deviation_l2, params={"asset_cfg": MISSING}, weight=-0.31)
    posture = RewardTermCfg(func=mdp.joint_deviation_l2, params={"asset_cfg": MISSING}, weight=-0.04)
    stumble = RewardTermCfg(func=mdp.stumble, params={"sensor_cfg": MISSING}, weight=-1)
    edge = RewardTermCfg(func=mdp.edge, params={"asset_cfg": MISSING, "sensor_cfg": MISSING}, weight=-0.5)


@configclass
class TerminationsCfg:
    base_collision = TerminationTermCfg(func=mdp.base_collision, params={"sensor_cfg": MISSING})
    tilt = TerminationTermCfg(func=mdp.tilt)
    fall = TerminationTermCfg(func=mdp.root_height_below_minimum, params={"minimum_height": -0.25})
    outside = TerminationTermCfg(func=mdp.outside)
    # Check truncations only after all failures have populated TerminationManager.terminated.
    success = TerminationTermCfg(func=mdp.success, time_out=True)
    time_out = TerminationTermCfg(func=mdp.timeout, time_out=True)


@configclass
class EventsCfg:
    domain = EventTermCfg(func=mdp.RandomizeDomain, mode="startup", params={"base": MISSING})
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
    legs: mdp.JointPositionActionCfg = MISSING
    wheels: mdp.JointVelocityActionCfg = MISSING


@configclass
class CommandsCfg:
    course: mdp.CourseCfg = MISSING


@configclass
class CurriculumCfg:
    levels = CurriculumTermCfg(func=mdp.levels)


@configclass
class RecordersCfg(RecorderManagerBaseCfg):
    dataset_export_mode = DatasetExportMode.EXPORT_NONE
    export_in_record_pre_reset = False
    course = RecorderTermCfg(class_type=mdp.CourseRecorder)


@configclass
class TrustLocoEnvCfg(ManagerBasedRLEnvCfg):
    sim: sim_utils.SimulationCfg = sim_utils.SimulationCfg(
        dt=0.005,
        use_newton_actuators=False,
        render_interval=4,
        physics=PhysicsCfg(),
        visualizer_cfgs=VisualizerCfg(
            backend=MultiBackendVisualizerCfg(viser=ViserBackendCfg(bind_address="127.0.0.1")),
            eye=(2.0, 6.0, 6.0),
            lookat=(9.0, 13.0, 0.0),
        ),
    )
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
    recorders: RecordersCfg = RecordersCfg()
    curriculum: CurriculumCfg = CurriculumCfg()
