"""Collection provenance and deterministic progressive evaluation."""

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
