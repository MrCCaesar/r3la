import numpy as np
import pytest
import torch

from isaaclab.utils.types import ArticulationActions
from isaaclab.utils.warp.ops import convert_to_warp_mesh

from r3la.tasks.trustloco import mdp
from r3la.tasks.trustloco.config.Unitree.Go2W.parkour_env_cfg import Go2WEnvCfg
from r3la.tasks.trustloco.mdp.depth import axial_depth, pinhole
from r3la.tasks.trustloco.terrains import (
    GAP,
    PLATFORM,
    STAIRS,
    ParkourImporter,
    ParkourMap,
    ParkourMapCfg,
)


def test_wall_axial_distance():
    x = pinhole("cpu")[:, 0]
    image = axial_depth(1.4 / x, x)
    torch.testing.assert_close(image, torch.full((1, 55, 85), 0.2))
    assert (axial_depth(torch.full_like(x, float("inf")), x) > 0.49).all()


@pytest.mark.parametrize("delay", range(5))
def test_substep_drive(delay):
    cfg = Go2WEnvCfg().scene.robot.actuators["drive"]
    cfg.min_delay = cfg.max_delay = delay
    cfg.actuator_effort_limit = {".*_hip_joint": 4.0, ".*_foot_joint": 6.0}
    pd = cfg.class_type(cfg, ["FL_hip_joint", "FL_foot_joint"], slice(None), 1, "cpu")
    pd.reset()
    q = torch.tensor([[0.1, -10.0]])
    for step in range(-4, 6):
        if step == 5:
            pd.reset()
        a = float(0 <= step < 5)
        target = ArticulationActions(
            joint_positions=torch.tensor([[a * 0.25, 0.0]]),
            joint_velocities=torch.tensor([[0.0, a * 10]]),
            joint_efforts=torch.zeros_like(q),
        )
        effort = pd.compute(target, q, torch.ones_like(q)).joint_efforts
        torch.testing.assert_close(effort, torch.tensor([[-4.0, -0.5] if step < delay or step == 5 else [4.0, 4.5]]))


def test_cliff_uses_lower_neighbor():
    t = object.__new__(ParkourImporter)
    t.heights = torch.tensor([[0.0, 0.0, 0.0], [-0.5, 0.0, -0.7], [0.0, 0.0, 0.0]])
    t.scale = 1.0
    torch.testing.assert_close(t.scan(torch.tensor([[0.0, 0.0], [1.0, 1.0]])), torch.tensor([-0.5, -0.7]))


def _sample_mesh(mesh, cfg):
    t = object.__new__(ParkourImporter)
    t.device = "cpu"
    t.scale = cfg.horizontal_scale
    t.edge = torch.as_tensor(mesh.metadata["edges"])
    t.ray_mesh = convert_to_warp_mesh(mesh.vertices, mesh.faces, t.device)
    return t._sample_surface()


@pytest.mark.parametrize("kind", [GAP, PLATFORM, STAIRS])
def test_progressive_geometry(kind):
    cfg = ParkourMapCfg(
        num_rows=1, num_cols=1, size=(33.0, 4.0), border_width=0, seed=0, only_kind=kind, progressive=True, roughness=0
    )
    mesh = ParkourMap(cfg, "cpu").terrain_mesh
    goals = mesh.metadata["goals"][0, 0]
    h = _sample_mesh(mesh, cfg)[:, 40].numpy()
    assert mesh.metadata["counts"].item() == 11
    assert len(goals) == 11 and np.all(np.diff(goals) > 0)
    if kind == GAP:
        assert (h[580:600] < 0).sum() == 18
    elif kind == PLATFORM:
        assert mesh.bounds[1, 2] == pytest.approx(0.8)
        assert h.max() == pytest.approx(0.8, abs=1e-5)
    else:
        assert np.diff(h).max() == pytest.approx(0.2, abs=1e-5)


def test_parkour_surface_and_vertical_walls():
    cfg = ParkourMapCfg(num_rows=1, num_cols=4, seed=0, fixed_level=5, roughness=0)
    mesh = ParkourMap(cfg, "cpu").terrain_mesh
    assert cfg.surface_spacing == 0.075
    assert mesh.area_faces.min() > 0
    assert mesh.bounds[0, 2] < -0.49
    assert mesh.bounds[1, 2] > 0.45
    # Only the border and the horizontal surfaces face up. Every other face is an exact wall.
    normals = mesh.face_normals
    assert np.allclose(normals[:, 2], np.round(normals[:, 2]))
    assert {tuple(n) for n in np.round(normals, 4)} == {(0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)}
    # Ray-test both sides of every design edge, independent of triangle order.
    z = _sample_mesh(mesh, cfg)
    expected = torch.as_tensor(mesh.metadata["edges"])
    edge = torch.zeros_like(expected)
    dx = z.diff(dim=0).abs() > 0.025
    dy = z.diff(dim=1).abs() > 0.025
    edge[:-1] |= dx
    edge[1:] |= dx
    edge[:, :-1] |= dy
    edge[:, 1:] |= dy
    assert torch.equal(expected, edge)
    assert not edge[:, 100:180].any()
    for kind, lo, hi in [(PLATFORM, 28, 36), (GAP, 20, 28), (STAIRS, 44, 56)]:
        y = 100 + 80 * kind
        h = z[100:460, y : y + 80]
        if kind == GAP:
            assert h[60, 40].abs() < 1e-4 and h[60, 10] < -0.49
            assert (h[:, 40] < -0.49).any()
            width = (h[60].abs() < 1e-4).sum() - 4
        else:
            assert h[:, 5].abs().max() < 1e-4
            width = (h > 0.025).sum(1).max()
        assert lo <= width <= hi
    shifts = mesh.metadata["lateral"][0, STAIRS]
    assert abs(shifts).max() <= 0.10001 and shifts.any()
    assert np.allclose(shifts / 0.05, np.rint(shifts / 0.05))


def test_default_mdp_exports():
    cfg = Go2WEnvCfg()
    assert cfg.observations.depth.value.func is mdp.DepthCamera
    assert isinstance(cfg.actions.legs, mdp.JointPositionActionCfg)
    assert cfg.commands.course.class_type is mdp.Course
    assert cfg.events.domain.func is mdp.RandomizeDomain
    assert cfg.rewards.target.func is mdp.target
    assert cfg.terminations.tilt.func is mdp.tilt
    assert cfg.curriculum.levels.func is mdp.levels
