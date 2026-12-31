"""Kitless manager integration on four distinct lanes."""

import gymnasium as gym
import pytest
import torch

from isaaclab_tasks.utils import parse_env_cfg

import r3la.tasks  # noqa: F401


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
        d = env.action_manager.get_term("drive")
        c = env.command_manager.get_term("course")
        assert c.kind.tolist() == list(range(4))
        assert obs["policy"].shape == (4, 627)
        assert obs["priv"].shape == (4, 41)
        assert obs["scan"].shape == (4, 176)
        assert obs["depth"].shape == (4, 55, 85)
        assert sorted(d.ids) == list(range(16))
        for axis in range(16):
            d.reset(c.rows)
            pulse = torch.zeros(4, 16)
            pulse[:, axis] = 1
            d.process_actions(pulse)
            d.delay[:, 0] = torch.arange(4)
            for substep in range(4):
                d.apply_actions()
                signal = torch.zeros_like(pulse)
                signal[: substep + 1, axis] = 1
                reference = (d.q0 - d.position + 0.25 * signal) * 40 * d.kp - d.velocity * d.kd
                reference[:, 3::4] = (0.5 * d.kd * (10 * signal - d.velocity))[:, 3::4]
                torch.testing.assert_close(d.effort, reference.clamp(-d.limits, d.limits))
        d.reset(c.rows)
        for i in range(32):
            old = obs["policy"].clone()
            a = torch.randn(4, 16) * 0.1
            if i == 11:
                env.episode_length_buf[:3] = torch.tensor([1000, 999, 998])
            if i == 17:
                c.goal[1] = c.terrain.counts[0, 1] - 1
                c.terrain.goals[0, 1, c.goal[1]] = c.data.root_pos_w.torch[1, 0]
            obs, r, f, s, _ = env.step(a)
            assert d.substep == 4
            assert all(v.isfinite().all() for v in obs.values()) and r.isfinite().all()
            torch.testing.assert_close(r, env.reward_manager._step_reward.sum(1) * 0.02)
            done = f | s
            assert obs["frame_new"].all().item() == ((i + 1) % 5 == 0)
            if i == 11:
                assert s.tolist() == [True, False, False, False] and not obs["depth"][0].any()
            if i == 17:
                assert s[1] and c.end_success[1]
            torch.testing.assert_close(obs["policy"][~done, :-57], old[~done, 57:])
            torch.testing.assert_close(obs["policy"][~done, -16:], a[~done])
            if done.any():
                frames = obs["policy"][done].reshape(-1, 11, 57)
                torch.testing.assert_close(frames, frames[:, :1].expand_as(frames))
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
