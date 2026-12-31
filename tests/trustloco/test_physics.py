import numpy as np
import pytest
import torch

from r3la.tasks.trustloco.mdp.actions import torque
from r3la.tasks.trustloco.mdp.depth import axial_depth, pinhole
from r3la.tasks.trustloco.mdp.terrain import GAP, PLATFORM, STAIRS, ParkourImporter, lane


def test_wall_axial_distance():
    x = pinhole("cpu")[:, 0]
    image = axial_depth(1.4 / x, x)
    torch.testing.assert_close(image, torch.full((1, 55, 85), 0.2))
    assert (axial_depth(torch.full_like(x, float("inf")), x) > 0.49).all()


@pytest.mark.parametrize("delay", range(5))
def test_substep_drive(delay):
    q = torch.tensor([[0.1, -10.0]])
    for step in range(4):
        a = torch.full_like(q, 0 if step < delay else 1)
        effort = torque(
            a,
            q,
            torch.ones_like(q),
            torch.zeros_like(q),
            torch.tensor([False, True]),
            torch.ones_like(q),
            torch.ones_like(q),
            torch.tensor([4.0, 6.0]),
            (40.0, 1.0, 0.5, 0.25, 10.0),
        )
        torch.testing.assert_close(effort, torch.tensor([[-4.0, -0.5] if step < delay else [4.0, 4.5]]))


def test_cliff_uses_lower_neighbor():
    t = object.__new__(ParkourImporter)
    t.heights = torch.tensor([[0.0, 0.0, 0.0], [-0.5, 0.0, -0.7], [0.0, 0.0, 0.0]])
    t.scale = 1.0
    torch.testing.assert_close(t.scan(torch.tensor([[0.0, 0.0], [1.0, 1.0]])), torch.tensor([-0.5, -0.7]))


@pytest.mark.parametrize("kind", [GAP, PLATFORM, STAIRS])
def test_progressive_geometry(kind):
    h, goals = lane(kind, 1.0, 33.0, 0.05, np.random.default_rng(0), True)
    assert len(goals) == 11 and np.all(np.diff(goals) > 0)
    if kind == GAP:
        assert (h[580:600] < 0).sum() == 18
    elif kind == PLATFORM:
        assert h.max() == pytest.approx(0.8)
    else:
        assert np.diff(h).max() == pytest.approx(0.2)
