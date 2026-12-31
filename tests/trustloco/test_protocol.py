"""Native training, collection provenance and deterministic progressive evaluation."""

import argparse
from pathlib import Path

import pytest
import torch


def test_stratum_rejection(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts" / "trustloco"))
    from calibrate import PREPROCESS, validate

    sample = dict(
        split="held",
        kind=2,
        level=7,
        seed=3,
        episodes=8,
        checkpoint="a",
        preprocess=PREPROCESS,
        frames=torch.zeros(100, 55, 85),
        indices=[(5 * i, 0) for i in range(100)],
    )
    key = ("held", 2, 7)
    seeds = set()
    validate(sample, key, "a", seeds)
    with pytest.raises(ValueError, match="seed"):
        validate(sample, key, "a", seeds)
    with pytest.raises(ValueError, match="Checkpoint"):
        validate(sample, key, "b", set())
    with pytest.raises(ValueError, match="Incomplete"):
        validate({**sample, "episodes": 7}, key, "a", set())


def test_corruptions_and_metrics(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts" / "trustloco"))
    from evaluate import corrupt, summarize

    x = torch.zeros(2, 55, 85)
    for mode in ("artifact", "sky", "gaussian", "combined"):
        for severity in (1, 2, 3):
            y = corrupt(x, mode, severity, 123)
            torch.testing.assert_close(y, corrupt(x, mode, severity, 123))
            assert y.abs().max() <= 0.5 and y.any()
    assert not x.any()
    metrics = summarize([dict(success=True, mxd=100), dict(success=False, mxd=20)])
    assert metrics["mxd_pct"] == 60 and metrics["success_pct"] == 50
    assert metrics["wilson95_pct"] == pytest.approx([9.453, 90.547], abs=0.01)


def test_replay_args(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts" / "trustloco"))
    from common import replay_args

    parser = argparse.ArgumentParser()
    replay_args(parser)
    args = ["model.pt", "out", "--seed", "0", "--kind", "2"]
    assert parser.parse_args(args).visualizer is None
    assert parser.parse_args([*args, "--viz", "viser"]).visualizer == ["viser"]


def test_native_training_config():
    from rsl_rl.runners import OnPolicyRunner
    from rsl_rl.utils import resolve_callable

    from isaaclab_tasks.utils import resolve_task_config

    import r3la.tasks  # noqa: F401

    task = "R3la-TrustLoco-Go2W"
    entry = "rsl_rl_cfg_entry_point"
    env, agent = resolve_task_config(task, entry, overrides=[])
    assert not env.sim.visualizer_cfgs.backend
    assert not agent.init_at_random_ep_len and not agent.algorithm.mlp_fusion
    algo = agent.algorithm
    assert (algo.student_start, algo.student_end, algo.mask_start) == (3000, 5000, 7000)
    runner = resolve_callable(str(agent.class_name))
    assert runner.learn is OnPolicyRunner.learn and runner.save is OnPolicyRunner.save

    env, agent = resolve_task_config(
        task,
        entry,
        overrides=[
            "visualizer=viser",
            "agent.algorithm.mlp_fusion=true",
            "env.scene.terrain.terrain_generator.num_cols=4",
        ],
    )
    assert env.sim.visualizer_cfgs.backend.bind_address == "127.0.0.1"
    assert env.scene.terrain.terrain_generator.num_cols == 4
    assert agent.algorithm.mlp_fusion


def test_native_resume_rejects_counter_mismatch(tmp_path):
    from unittest.mock import Mock

    from r3la.tasks.trustloco.runner import TrustLocoRunner

    runner = object.__new__(TrustLocoRunner)
    runner.alg = Mock(k=4)
    runner.alg.load.return_value = True
    path = tmp_path / "model.pt"
    torch.save({"iter": 3, "infos": {"test": True}}, path)
    assert runner.load(path, map_location="cpu") == {"test": True}
    runner.alg.k = 3
    with pytest.raises(ValueError, match="Inconsistent checkpoint counters"):
        runner.load(path, map_location="cpu")
