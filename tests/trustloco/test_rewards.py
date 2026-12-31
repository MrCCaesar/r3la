"""Independent deterministic references for each unweighted reward."""

from types import SimpleNamespace

import torch

from r3la.tasks.trustloco.mdp import rewards


def test_reward_rates():
    def field(x):
        return SimpleNamespace(torch=torch.tensor(x, dtype=torch.float32))

    data = SimpleNamespace(
        root_lin_vel_w=field([[2, 0, 0], [0, 0, 0]]),
        root_lin_vel_b=field([[0, 0, 2], [0, 0, 2]]),
        root_ang_vel_b=field([[3, 4, 0]] * 2),
        projected_gravity_b=field([[0.6, 0.8, 0]] * 2),
        body_pos_w=field([[[0, 0, 0]]] * 2),
        joint_vel_limits=field([[10, 10]] * 2),
        soft_joint_pos_limits=field([[[-1, 1], [-1, 1]]] * 2),
    )
    terrain = SimpleNamespace(
        scale=0.05,
        indices=lambda xy: (torch.zeros((2, 1), dtype=torch.long), torch.zeros((2, 1), dtype=torch.long)),
        terrain_levels=torch.tensor([4, 4]),
        edge=torch.ones((1, 1), dtype=torch.bool),
    )
    c = SimpleNamespace(
        data=data,
        terrain=terrain,
        kind=torch.tensor([0, 1]),
        speed=torch.tensor([1.0, 0.0]),
        direction=torch.tensor([[1.0, 0.0]] * 2),
        yaw_error=torch.zeros(2),
        feet=[0],
        foot_links=[0],
        penalized=[0],
        contact=torch.ones(2, 1, dtype=torch.bool),
        forces=torch.tensor([[[5.0, 0.0, 1.0]]] * 2),
    )
    d = SimpleNamespace(
        data=data,
        ids=[0, 1],
        wheels=torch.tensor([False, True]),
        hips=torch.tensor([True, False]),
        q0=torch.zeros(2, 2),
        position=torch.tensor([[2.0, -3.0]] * 2),
        velocity=torch.tensor([[11.0, -10.0]] * 2),
        last_velocity=torch.tensor([[10.0, -8.0]] * 2),
        limits=torch.full((2, 2), 10.0),
        effort=torch.tensor([[10.0, 3.0]] * 2),
        last_effort=torch.tensor([[7.0, -1.0]] * 2),
    )
    env = SimpleNamespace(
        command_manager=SimpleNamespace(get_term=lambda _: c),
        action_manager=SimpleNamespace(
            get_term=lambda _: d, action=torch.tensor([[3.0, 4.0]] * 2), prev_action=torch.zeros(2, 2)
        ),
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
    for key, values in expected.items():
        torch.testing.assert_close(getattr(rewards, key)(env), torch.tensor(values))
