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
    assert len(specs) >= 6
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
    from r3la.tasks.velocity.mdp.symmetry.m20 import compute_symmetric_states, equivariance_cfg

    env = SimpleNamespace(unwrapped=SimpleNamespace(cfg=DeeproboticsM20RoughEnvCfg()))
    obs = TensorDict({"policy": torch.randn(2, 53), "critic": torch.randn(2, critic_width)}, batch_size=[2])
    actions = torch.randn(2, 16)
    aug, act = compute_symmetric_states(env, obs, actions)
    mirror = equivariance_cfg(tuple(env.unwrapped.cfg.joint_names), height_scan=critic_width == 243)
    for key, rule in mirror["observations"].items():
        torch.testing.assert_close(aug[key][2:4], obs[key][:, rule["permutation"]] * torch.tensor(rule["signs"]))
    rule = mirror["actions"]
    torch.testing.assert_close(act[2:4], actions[:, rule["permutation"]] * torch.tensor(rule["signs"]))
    assert act.shape == (8, 16)
    torch.testing.assert_close(act[2:4, 0], -actions[:, 3])
    torch.testing.assert_close(aug["policy"][2:4, 9], -obs["policy"][:, 12])
    torch.testing.assert_close(aug["critic"][2:4, 12], -obs["critic"][:, 15])
    for index in range(1, 4):
        block = slice(index * 2, index * 2 + 2)
        restored, restored_actions = compute_symmetric_states(env, aug[block], act[block])
        torch.testing.assert_close(restored_actions[block], actions)
        for key in ("policy", "critic"):
            torch.testing.assert_close(restored[key][block], obs[key])


@pytest.mark.parametrize(
    ("terrain", "variant", "base", "actor", "critic"),
    [
        ("Flat", "ppo_se_mlp", "", "SEMLPModel", "SEMLPModel"),
        ("Rough", "ppo_se_mlp", "", "SEMLPModel", "SEMLPModel"),
        ("Flat", "ppo_se_gru", "_recurrent", "SEGRUModel", "SEGRUModel"),
        ("Flat", "sac_se_mlp", "_sac", "SEMLPModel", "QSEMLPModel"),
        ("Rough", "sac_se_mlp", "_sac", "SEMLPModel", "QSEMLPModel"),
    ],
)
def test_m20_se_agents(terrain, variant, base, actor, critic):
    from isaaclab.utils import to_dict

    from isaaclab_tasks.utils import load_cfg_from_registry

    task = f"Isaac-Velocity-{terrain}-DeepRobotics-M20-v0"
    cfg = load_cfg_from_registry(task, f"rsl_rl_{variant}_cfg_entry_point")
    baseline = load_cfg_from_registry(task, f"rsl_rl{base}_cfg_entry_point")
    assert cfg.obs_groups == baseline.obs_groups == {"actor": ["policy"], "critic": ["policy"]}
    assert cfg.actor.class_name == actor
    assert cfg.critic.class_name == critic
    assert cfg.algorithm.symmetry_cfg is None
    assert cfg.actor.equivariance_cfg == cfg.critic.equivariance_cfg
    assert cfg.actor.hidden_dims == baseline.actor.hidden_dims
    assert cfg.critic.hidden_dims == baseline.critic.hidden_dims
    assert to_dict(cfg.algorithm) == to_dict(baseline.algorithm)
    if base == "_sac":
        for model, width in ((cfg.actor, 128), (cfg.critic, 256)):
            assert model.network_cfg.class_name == "ResidualSEMLP"
            assert (model.network_cfg.hidden_dim, model.network_cfg.num_blocks) == (width, 2)
        assert baseline.actor.network_cfg.class_name == "ResidualMLP"
    elif base == "_recurrent":
        assert cfg.actor.rnn_type == cfg.critic.rnn_type == "gru"
        assert baseline.actor.rnn_type == "lstm"
    else:
        assert baseline.actor.class_name == "MLPModel"
