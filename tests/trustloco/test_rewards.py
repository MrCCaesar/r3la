"""Independent deterministic references for each unweighted reward."""

from types import SimpleNamespace

import torch

from isaaclab.managers import ManagerTermBase

from r3la.tasks.trustloco.config.Unitree.Go2W.parkour_env_cfg import Go2WEnvCfg


def test_reward_rates():
    def field(x):
        return SimpleNamespace(torch=torch.tensor(x, dtype=torch.float32))

    data = SimpleNamespace(
        root_lin_vel_w=field([[2, 0, 0], [0, 0, 0]]),
        root_lin_vel_b=field([[0, 0, 2], [0, 0, 2]]),
        root_ang_vel_b=field([[3, 4, 0]] * 2),
        projected_gravity_b=field([[0.6, 0.8, 0]] * 2),
        body_pos_w=field([[[0, 0, 0]]] * 2),
        soft_joint_vel_limits=field([[10, 10]] * 2),
        joint_vel=field([[10.0, -8.0]] * 2),
        joint_pos=field([[2.0, -3.0]] * 2),
        default_joint_pos=field([[0.0, 0.0]] * 2),
        soft_joint_pos_limits=field([[[-1, 1], [-1, 1]]] * 2),
    )
    terrain = SimpleNamespace(
        kind=torch.tensor([0, 1]),
        scale=0.05,
        indices=lambda xy: (torch.zeros((2, 1), dtype=torch.long), torch.zeros((2, 1), dtype=torch.long)),
        terrain_levels=torch.tensor([4, 4]),
        edge=torch.ones((1, 1), dtype=torch.bool),
    )
    c = SimpleNamespace(
        speed=torch.tensor([1.0, 0.0]),
        direction=torch.tensor([[1.0, 0.0]] * 2),
        yaw_error=torch.zeros(2),
    )

    class Scene(dict):
        pass

    class Actuators(dict):
        applied_effort = field([[7.0, -1.0]] * 2)

    actuators = Actuators(drive=SimpleNamespace(actuator_effort_limit=torch.full((2, 2), 10.0)))
    contact = SimpleNamespace(
        net_forces_w=field([[[5.0, 0.0, 1.0]]] * 2), net_forces_w_history=field([[[[5.0, 0.0, 1.0]]] * 5] * 2)
    )
    scene = Scene(robot=SimpleNamespace(data=data, actuators=actuators), contact_forces=SimpleNamespace(data=contact))
    scene.terrain = terrain
    env = SimpleNamespace(
        scene=scene,
        cfg=SimpleNamespace(decimation=4),
        command_manager=SimpleNamespace(get_term=lambda _: c),
        action_manager=SimpleNamespace(action=torch.tensor([[3.0, 4.0]] * 2), prev_action=torch.zeros(2, 2)),
        termination_manager=SimpleNamespace(terminated=torch.tensor([True, False])),
        step_dt=0.02,
    )
    expected = dict(
        target=[1 / 1.00001, 1.0],
        heading=[1.0, 1.0],
        failed=[1.0, 0.0],
        vertical=[4.0, 2.0],
        angular=[25.0] * 2,
        orientation=[1.0, 0.0],
        leg_acceleration=[2500.0] * 2,
        wheel_acceleration=[10000.0] * 2,
        leg_velocity=[121.0] * 2,
        collision=[1.0] * 2,
        action_change=[5.0] * 2,
        torque_change=[25.0] * 2,
        torques=[109.0] * 2,
        torque_limits=[0.2] * 2,
        velocity_limits=[1.2] * 2,
        position_limits=[3.0] * 2,
        hips=[4.0] * 2,
        posture=[4.0] * 2,
        stumble=[1.0, 0.0],
        edge=[1.0, 0.0],
    )
    terms = Go2WEnvCfg().rewards
    for key, values in expected.items():
        cfg = getattr(terms, key)
        if "sensor_cfg" in cfg.params:
            cfg.params["sensor_cfg"].body_ids = [0]
        if "asset_cfg" in cfg.params:
            asset = cfg.params["asset_cfg"]
            if key == "edge":
                asset.body_ids = [0]
            else:
                asset.joint_ids = [int(key == "wheel_acceleration")]
        fn = cfg.func
        if isinstance(fn, type) and issubclass(fn, ManagerTermBase):
            data.joint_vel = field([[10.0, -8.0]] * 2)
            fn = fn(cfg, env)
            if key == "torque_change":
                fn(env)
                actuators.applied_effort = field([[10.0, 3.0]] * 2)
        data.joint_vel = field([[11.0, -10.0]] * 2)
        torch.testing.assert_close(fn(env, **cfg.params), torch.tensor(values))
