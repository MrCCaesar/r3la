"""Kitless manager integration on four distinct lanes."""

from types import SimpleNamespace
from unittest.mock import Mock

import gymnasium as gym
import pytest
import torch
import warp as wp

from isaaclab.managers import ObservationManager, SceneEntityCfg

from isaaclab_tasks.utils import parse_env_cfg

import r3la.tasks  # noqa: F401
from r3la.tasks.trustloco.mdp.observations import filtered_contact
from r3la.tasks.trustloco.mdp.recorders import CourseRecorder
from r3la.tasks.trustloco.trustloco_env_cfg import ObservationsCfg


def test_clip_before_scale():
    policy = ObservationsCfg.PolicyCfg()
    policy.attitude = policy.command = policy.joint_position = None
    policy.joint_velocity.params["asset_cfg"] = SceneEntityCfg("robot")
    raw = torch.tensor([[120.0, -120.0, 0.0]])
    field = SimpleNamespace(torch=raw)
    data = SimpleNamespace(root_lin_vel_b=field, root_ang_vel_b=field, joint_vel=field)
    env = SimpleNamespace(
        sim=SimpleNamespace(is_playing=lambda: True),
        scene={"robot": SimpleNamespace(data=data)},
        num_envs=1,
        device="cpu",
        action_manager=SimpleNamespace(action=raw),
    )
    manager = ObservationManager({"policy": policy, "velocity": ObservationsCfg.VelocityCfg()}, env)
    obs = manager.compute(update_history=True)
    frame = torch.tensor([[25.0, -25.0, 0.0, 5.0, -5.0, 0.0, 100.0, -100.0, 0.0]])
    torch.testing.assert_close(obs["policy"], frame.repeat(1, 11))
    torch.testing.assert_close(obs["velocity"], torch.tensor([[200.0, -200.0, 0.0]]))
    torch.testing.assert_close(raw, torch.tensor([[120.0, -120.0, 0.0]]))


def test_contact_endpoints():
    history = torch.zeros(4, 5, 1, 3)
    history[0, 0, 0, 0] = history[1, 1, 0, 0] = history[2, 4, 0, 0] = 3
    history[3, 4, 0, 0] = 2
    data = SimpleNamespace(net_forces_w_history=SimpleNamespace(torch=history))
    env = SimpleNamespace(cfg=SimpleNamespace(decimation=4), scene={"sensor": SimpleNamespace(data=data)})
    contact = filtered_contact(env, SimpleNamespace(name="sensor", body_ids=[0]))
    assert contact[:, 0].tolist() == [True, False, True, False]


def test_peak_and_terminal_position():
    class Scene(dict):
        terrain = SimpleNamespace(
            env_origins=torch.zeros(2, 3), cfg=SimpleNamespace(terrain_generator=SimpleNamespace(size=(18, 4)))
        )

    pos = torch.zeros(2, 3)
    done = torch.tensor([False, False])
    env = SimpleNamespace(
        num_envs=2,
        device="cpu",
        scene=Scene(robot=SimpleNamespace(data=SimpleNamespace(root_pos_w=SimpleNamespace(torch=pos)))),
        cfg=SimpleNamespace(terminations=SimpleNamespace(success=True, disabled=None)),
        termination_manager=SimpleNamespace(active_terms=["success"], get_term=lambda name: done),
    )
    stats = CourseRecorder(None, env)
    pos[:, 0] = 16
    stats.record_post_step()
    pos[:, 0] = 8
    done[0] = True
    stats.record_post_step()
    assert stats.progress.tolist() == [1, 1]
    stats.reset([0])
    pos.zero_()
    assert stats.progress.tolist() == [0, 1]
    assert stats.end_pos[0, 0] == 8 and stats.exit_counts.item() == 1


@pytest.mark.integration
def test_manager_clocks():
    task = "R3la-TrustLoco-Go2W"
    cfg = parse_env_cfg(task, num_envs=4, device="cpu", overrides=["physics=ovphysx"])
    cfg.seed = 0
    t = cfg.scene.terrain.terrain_generator
    t.num_rows = 1
    t.num_cols = 4
    t.roughness = 0.0
    env = gym.make(task, cfg=cfg).unwrapped
    try:
        obs, _ = env.reset()
        robot = env.scene["robot"]
        pd = robot.actuators["drive"]
        legs = env.action_manager.get_term("legs")
        wheels = env.action_manager.get_term("wheels")
        names = [f"{leg}_{joint}_joint" for leg in ("FL", "FR", "RL", "RR") for joint in ("hip", "thigh", "calf")]
        names += [f"{leg}_foot_joint" for leg in ("FL", "FR", "RL", "RR")]
        ids, matched = robot.find_joints(names, preserve_order=True)
        assert matched == names and sorted(ids) == list(range(16))
        c = env.command_manager.get_term("course")
        stats = env.recorder_manager.get_term("course")
        assert env.scene.terrain.kind.tolist() == list(range(4))
        assert obs["policy"].shape == (4, 605)
        assert obs["priv"].shape == (4, 41)
        assert obs["scan"].shape == (4, 176)
        assert obs["depth"].shape == (4, 55, 85)
        q0 = robot.data.default_joint_pos.torch[:, ids]
        torch.testing.assert_close(pd.actuator_effort_limit, robot.data.joint_effort_limits.torch)
        torch.testing.assert_close(pd.actuator_velocity_limit, robot.data.joint_vel_limits.torch)
        torch.testing.assert_close(
            pd.stiffness[:, ids], (1 + obs["priv"][:, 5:21]) * torch.tensor([40.0] * 12 + [0.0] * 4)
        )
        torch.testing.assert_close(
            pd.damping[:, ids], (1 + obs["priv"][:, 21:37]) * torch.tensor([1.0] * 12 + [0.5] * 4)
        )
        lags = pd.positions_delay_buffer.time_lags.clone()
        for axis in range(16):
            pulse = torch.zeros(4, 16)
            pulse[:, axis] = torch.tensor([-21.0, -1.0, 1.0, 21.0])
            env.action_manager.process_action(pulse)
            env.action_manager.apply_action()
            signal = pulse.clamp(-20, 20)
            torch.testing.assert_close(legs.processed_actions, q0[:, :12] + 0.25 * signal[:, :12])
            torch.testing.assert_close(wheels.processed_actions, 10 * signal[:, 12:])
            torch.testing.assert_close(
                robot.actuators.target_command.position.torch[:, ids[:12]], legs.processed_actions
            )
            torch.testing.assert_close(
                robot.actuators.target_command.velocity.torch[:, ids[12:]], wheels.processed_actions
            )
        env.action_manager.reset()
        first = env.observation_manager.compute_group("depth").clone()
        assert first.abs().any()
        torch.testing.assert_close(first, env.observation_manager.compute_group("depth"))
        pd.compute = Mock(wraps=pd.compute)
        for i in range(32):
            old = obs["policy"].clone()
            a = torch.randn(4, 16) * 0.1
            if i == 11:
                env.episode_length_buf[:3] = torch.tensor([1000, 999, 998])
            if i == 17:
                c.goal[1] = c.terrain.counts[0, 1] - 1
                c.terrain.goals[0, 1, c.goal[1]] = c.data.root_pos_w.torch[1, 0]
            sensor = env.scene["contact_forces"]
            previous = sensor.data.net_forces_w.torch.clone()
            obs, r, f, s, _ = env.step(a)
            assert pd.compute.call_count == env.cfg.decimation
            pd.compute.reset_mock()
            active = ~(f | s)
            hits = c.hits.clone()
            c.advance()
            torch.testing.assert_close(c.hits, hits)
            torch.testing.assert_close(
                robot.data.soft_joint_vel_limits.torch[active], robot.data.joint_vel_limits.torch[active]
            )
            history = sensor.data.net_forces_w_history.torch
            torch.testing.assert_close(history[active, 4], previous[active])
            torch.testing.assert_close(history[active, 0], sensor.data.net_forces_w.torch[active])
            torch.testing.assert_close(pd.velocities_delay_buffer.time_lags, pd.positions_delay_buffer.time_lags)
            torch.testing.assert_close(pd.positions_delay_buffer.time_lags[active], lags[active])
            lags = pd.positions_delay_buffer.time_lags.clone()
            torch.testing.assert_close(robot.actuators.applied_effort.torch[active], pd.applied_effort[active])
            assert all(v.isfinite().all() for v in obs.values()) and r.isfinite().all()
            torch.testing.assert_close(r, env.reward_manager._step_reward.sum(1) * 0.02)
            done = f | s
            assert obs["frame_new"].all().item() == ((i + 1) % 5 == 0)
            if i == 11:
                assert s.tolist() == [True, False, False, False] and not obs["depth"][0].any()
            if i == 17:
                assert s[1] and env.termination_manager.get_term("success")[1]
                assert stats.exit_counts[env.termination_manager.active_terms.index("success")] == 1
                assert stats.progress[1] == 0
            current = obs["policy"][:, -55:]
            torch.testing.assert_close(current[:, :3], robot.data.root_ang_vel_b.torch.clamp(-100, 100) * 0.25)
            torch.testing.assert_close(current[:, 5], c.error)
            torch.testing.assert_close(current[:, 6], c.speed)
            torch.testing.assert_close(
                current[:, 7:19], (robot.data.joint_pos.torch[:, ids[:12]] - q0[:, :12]).clamp(-100, 100)
            )
            assert not current[:, 19:23].any()
            torch.testing.assert_close(current[:, 23:39], robot.data.joint_vel.torch[:, ids].clamp(-100, 100) * 0.05)
            torch.testing.assert_close(obs["velocity"], robot.data.root_lin_vel_b.torch.clamp(-100, 100) * 2)
            torch.testing.assert_close(obs["policy"][~done, :-55], old[~done, 55:])
            torch.testing.assert_close(obs["policy"][~done, -16:], a[~done])
            if done.any():
                assert not current[done, 39:].any()
                frames = obs["policy"][done].reshape(-1, 11, 55)
                torch.testing.assert_close(frames, frames[:, :1].expand_as(frames))
        # Force failure, final waypoint and the time limit on the same transition.
        env.termination_manager.get_term_cfg("fall").params["minimum_height"] = 10.0
        env.episode_length_buf[1] = env.max_episode_length
        c.goal[1] = c.terrain.counts[0, 1] - 1
        c.terrain.goals[0, 1, c.goal[1]] = robot.data.root_pos_w.torch[1, 0]
        _, _, terminated, truncated, _ = env.step(torch.zeros(4, 16))
        assert terminated[1] and not truncated[1]
        assert not env.termination_manager.get_term("success")[1]
        c.reset(c.rows)
        before = c.command_counter.clone()
        for _ in range(99):
            c.compute(0.02)
        torch.testing.assert_close(c.command_counter, before)
        c.compute(0.02)
        torch.testing.assert_close(c.command_counter - before, torch.tensor([1, 0, 0, 0]))
        for _ in range(200):
            c.compute(0.02)
        torch.testing.assert_close(c.command_counter - before, torch.tensor([3, 1, 1, 1]))
    finally:
        env.close()


@pytest.mark.integration
@pytest.mark.skipif(not torch.cuda.is_available(), reason="MJWarp requires CUDA")
def test_newton_default_contacts():
    cfg = parse_env_cfg("R3la-TrustLoco-Go2W", num_envs=4, device="cuda:0")
    cfg.seed = 0
    grid = cfg.scene.terrain.terrain_generator
    grid.num_rows, grid.num_cols = 1, 4
    env = gym.make("R3la-TrustLoco-Go2W", cfg=cfg).unwrapped
    try:
        obs, _ = env.reset()
        assert grid.seed == cfg.seed
        solver = env.sim.backend_manager.backend.solver
        assert solver.mj_model.nmesh == 1 and solver.mj_model.nhfield == 0
        mu = wp.to_torch(solver.mjw_model.geom_friction)[:, :, 0]
        torch.testing.assert_close(mu[:, 0], torch.full_like(mu[:, 0], 0.05))
        torch.testing.assert_close(mu[:, 1:], obs["priv"][:, 4:5].expand_as(mu[:, 1:]))
        contact = env.scene["contact_forces"]
        wheels, _ = contact.find_sensors(".*_foot")
        assert len(wheels) == 4
        loaded = torch.zeros(4, 4, device=env.device, dtype=torch.bool)
        for _ in range(24):
            obs, reward, _, _, _ = env.step(torch.zeros(4, 16, device=env.device))
            loaded |= contact.data.net_forces_w.torch[:, wheels, 2] > 1
            assert torch.isfinite(reward).all()
        assert loaded.all()
        assert obs["policy"].shape == (4, 605)
        assert obs["depth"].shape == (4, 55, 85) and torch.isfinite(obs["depth"]).all()
        assert len(env.scene.terrain.terrain_prim_paths) == 1
    finally:
        env.close()
