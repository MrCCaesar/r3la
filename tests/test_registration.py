# Copyright (c) 2022-2026, The Isaac Lab Project Developers (https://github.com/isaac-sim/IsaacLab/blob/main/CONTRIBUTORS.md).
# All rights reserved.
#
# SPDX-License-Identifier: BSD-3-Clause

"""Tests for the project's task registrations."""

import gymnasium as gym
import pytest

import r3la.tasks  # noqa: F401


def test_task_registrations():
    """The project tasks must expose valid environment and agent entry points."""
    from importlib import import_module

    specs = [
        spec for spec in gym.registry.values() if str(spec.kwargs.get("env_cfg_entry_point")).startswith("r3la.tasks.")
    ]
    assert any(spec.id == "R3la-TrustLoco-Go2W" for spec in specs)
    assert len(specs) >= 7
    for spec in specs:
        assert "rsl_rl_cfg_entry_point" in spec.kwargs
        for key, entry in spec.kwargs.items():
            if key.endswith("_entry_point"):
                module, name = entry.split(":")
                assert getattr(import_module(module), name)() is not None


@pytest.mark.parametrize("critic_width", [56, 243])
def test_m20_symmetry(critic_width):
    from types import SimpleNamespace

    import torch
    from tensordict import TensorDict

    from r3la.tasks.velocity.config.DeepRobotics.M20.rough_env_cfg import DeeproboticsM20RoughEnvCfg
    from r3la.tasks.velocity.mdp.symmetry.m20 import compute_symmetric_states

    env = SimpleNamespace(unwrapped=SimpleNamespace(cfg=DeeproboticsM20RoughEnvCfg()))
    obs = TensorDict({"policy": torch.randn(2, 53), "critic": torch.randn(2, critic_width)}, batch_size=[2])
    actions = torch.randn(2, 16)
    aug, act = compute_symmetric_states(env, obs, actions)
    assert act.shape == (8, 16)
    torch.testing.assert_close(act[2:4, 0], -actions[:, 3])
    torch.testing.assert_close(aug["policy"][2:4, 9], -obs["policy"][:, 12])
    torch.testing.assert_close(aug["critic"][2:4, 12], -obs["critic"][:, 15])
    for index in range(1, 4):
        block = slice(index * 2, index * 2 + 2)
        restored, restored_actions = compute_symmetric_states(env, aug[block], act[block])
        torch.testing.assert_close(restored_actions[block], actions)
        for key in obs.keys(include_nested=False):
            torch.testing.assert_close(restored[key][block], obs[key])
