"""One triangle mesh shared by collision, camera and privileged sampling."""

from itertools import pairwise

import numpy as np
import torch
import trimesh
from scipy.ndimage import map_coordinates


def _axis(field, spacing):
    """Split at every designed cliff before subdividing the intervening flat spans."""
    cuts = np.flatnonzero(np.any(field[1:] != field[:-1], axis=1)) + 1
    bounds = np.r_[0, cuts, len(field)]
    return np.concatenate(
        [np.linspace(a, b, max(1, round((b - a) / spacing)), endpoint=False) for a, b in pairwise(bounds)]
        + [[len(field)]]
    )


def _surface(field, cfg, rng):
    """Index each vertex by its grid position and quantized elevation."""
    scale = cfg.horizontal_scale
    step = cfg.surface_spacing / scale
    x, y = _axis(field, step), _axis(field.T, step)
    # Each quad belongs to one elevation. Share a corner only at the same elevation.
    ix = ((x[:-1] + x[1:]) / 2).astype(int)
    iy = ((y[:-1] + y[1:]) / 2).astype(int)
    levels = np.rint(field[np.ix_(ix, iy)] / cfg.vertical_scale).astype(np.int32)
    grid = np.arange(len(x) * len(y)).reshape(len(x), len(y))
    corners = grid[:-1, :-1, None] + [0, len(y), len(y) + 1, 1]
    keys = levels[..., None] * grid.size + corners
    unique, inverse = np.unique(keys, return_inverse=True)
    quads = inverse.reshape(keys.shape)
    z, vertex = np.divmod(unique, grid.size)
    xx, yy = np.meshgrid(x, y, indexing="ij")
    noise = _roughness(cfg, rng, field.shape, xx, yy)
    vertices = np.column_stack(
        (
            xx.flat[vertex] * scale,
            yy.flat[vertex] * scale,
            (z + noise.flat[vertex]) * cfg.vertical_scale,
        )
    ).astype(np.float32)
    return vertices, _triangulate(quads, levels)


def _roughness(cfg, rng, shape, xx, yy):
    """Sample a 7.5 cm noise field on the cliff-aligned grid, leaving shared seams level."""
    amplitude = round(rng.uniform(min(0.02, cfg.roughness), cfg.roughness) / cfg.vertical_scale)
    noise_shape = tuple(round(size / 0.075) for size in cfg.size)
    coarse = rng.integers(-amplitude, amplitude + 1, noise_shape)
    dense = torch.nn.functional.interpolate(
        torch.from_numpy(coarse).float()[None, None], shape, mode="bilinear", align_corners=True
    )[0, 0].numpy()
    noise = np.rint(map_coordinates(dense, (xx, yy), order=1, mode="nearest"))
    noise[[0, -1], :] = noise[:, [0, -1]] = 0
    return noise


def _triangulate(quads, levels):
    """Add vertical faces between adjacent surface quads of different elevations."""
    # Wind the exposed risers toward the lower side, in both longitudinal and lateral directions.
    i, j = np.nonzero(np.diff(levels, axis=0))
    x_walls = np.column_stack((quads[i, j, 1], quads[i + 1, j, 0], quads[i + 1, j, 3], quads[i, j, 2]))
    i, j = np.nonzero(np.diff(levels, axis=1))
    y_walls = np.column_stack((quads[i, j, 2], quads[i, j + 1, 1], quads[i, j + 1, 0], quads[i, j, 3]))
    faces = np.concatenate((quads.reshape(-1, 4), x_walls, y_walls))
    return faces[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3).astype(np.int32)


def build_tile(field, goals, offsets, cfg, rng):
    """Level the seams, mark both sides of each cliff and triangulate one lane."""
    pad = round(0.1 / cfg.horizontal_scale)
    if pad:
        field[:pad] = field[-pad:] = 0
        field[:, :pad] = field[:, -pad:] = 0

    edges = np.zeros_like(field, dtype=bool)
    dx = np.diff(field, axis=0) != 0
    dy = np.diff(field, axis=1) != 0
    edges[:-1] |= dx
    edges[1:] |= dx
    edges[:, :-1] |= dy
    edges[:, 1:] |= dy

    vertices, faces = _surface(field, cfg, rng)
    mesh = trimesh.Trimesh(vertices, faces, process=False)
    mesh.metadata.update(edges=edges, goals=[*goals, cfg.size[0] - 1], lateral=offsets)
    origin = np.array([1.0, field.shape[1] * cfg.horizontal_scale / 2, 0.0])
    return [mesh], origin
