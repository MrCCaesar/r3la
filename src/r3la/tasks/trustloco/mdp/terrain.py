"""One triangle mesh shared by collision, camera and privileged sampling."""

from itertools import pairwise

import numpy as np
import torch
import trimesh
from scipy.ndimage import map_coordinates

from isaaclab.sim import SimulationContext
from isaaclab.terrains import TerrainGeneratorCfg, TerrainImporter
from isaaclab.utils import configclass, replace
from isaaclab.utils.warp.ops import convert_to_warp_mesh, raycast_mesh
from isaaclab_newton.physics import NewtonCfg

FLAT, PLATFORM, GAP, STAIRS = range(4)


def lane(kind, difficulty, length, scale, rng, progressive):
    """Return a longitudinal elevation profile in metres and ordered waypoint offsets."""
    profile = np.zeros(round(length / scale))
    if kind == FLAT:
        return profile, [length - 1]
    if not progressive:
        start = rng.uniform(3, 5) if kind != GAP else 2.5
        goals = [start - 1 if kind != GAP else start - 0.05]
        if kind == GAP:
            width = 0.1 + 0.8 * difficulty
            x = start
            while len(goals) < 10:
                x += rng.uniform(1.4, 1.8) + width
                if x + width / 2 + 0.5 >= length - 1:
                    break
                left = round((x - width / 2) / scale)
                profile[left : left + round(width / scale)] = -rng.uniform(0.5, 1)
                goals.append(x + width / 2 + 0.5)
        else:
            rise = 0.03 + 0.77 * difficulty if kind == PLATFORM else 0.04 + 0.16 * difficulty
            steps = 1 if kind == PLATFORM else 3
            width = rng.uniform(0.26, 0.34)
            x = start
            ascents = []
            while len(ascents) < 4 and x + steps * width < length / 2 - 0.5:
                ascents.append(x)
                x += rng.uniform(1.4 + rise, 4.0) if kind == PLATFORM else 3 * width + rng.uniform(0, 1)
            for x in ascents:
                for step in range(steps):
                    left = round((x + step * width) / scale)
                    profile[left : len(profile) - left] += rise
                goals.extend((x + (steps - 1) * width + 0.3, length - x + 0.3))
        return profile, [*sorted(goals), length - 1]
    goals = []
    x = 2.0
    for d in np.linspace(0, 1, 10):
        if x + 2 > length - 1:
            break
        start = round(x / scale)
        if kind == GAP:
            end = x + 0.1 + 0.8 * d
            profile[start : round(end / scale)] = -rng.uniform(0.5, 1)
        elif kind == PLATFORM:
            end = x + 1.5
            profile[start : round(end / scale)] = 0.03 + 0.77 * d
        else:
            step_width = rng.uniform(0.26, 0.34)
            for step in range(3):
                profile[round((x + step_width * step) / scale) :] += 0.04 + 0.16 * d
            end = x + 3 * step_width
        goals.append(end + 0.25)
        x += 3
    if len(goals) != 10:
        raise ValueError("Progressive course must fit ten obstacles")
    return profile, [*goals, length - 1]


def _layout(kind, profile, width, scale, rng, progressive):
    """Expand the longitudinal course into 5 cm cells, including side pits and landings."""
    nx, ny = len(profile), round(width / scale)
    field = np.broadcast_to(profile[:, None], (nx, ny)).copy()
    offsets = []
    if kind == FLAT:
        return field, offsets

    half_width = {PLATFORM: (0.7, 0.9), GAP: (0.5, 0.7), STAIRS: (1.1, 1.4)}[kind]
    half = round(rng.uniform(*half_width) / scale)
    center = ny // 2
    if kind == GAP:
        # Each course has a common floor under both the cross gaps and the side pits.
        pits = np.flatnonzero(profile < 0)
        floor = profile[pits[0]]
        field[pits] = floor
        bridge = slice(round((2.0 if progressive else 2.5) / scale), pits[-1] + 1)
        field[bridge, : center - half] = floor
        field[bridge, center + half :] = floor
    else:
        centers = np.full(nx, center)
        if kind == STAIRS and not progressive:
            # One lateral target per three-step flight. Keep the middle landing centered.
            rises = np.flatnonzero(np.diff(profile) > 0) + 1
            falls = np.flatnonzero(np.diff(profile) < 0) + 1
            starts = np.r_[rises[::3], falls[::3]]
            stops = np.r_[starts[1:], nx]
            stops[len(rises) // 3 - 1] = rises[-1] + (rises[1] - rises[0])
            limit = round(0.1 / scale)
            for start, stop in zip(starts, stops, strict=True):
                shift = rng.integers(-limit, limit + 1)
                centers[start:stop] += shift
                offsets.append(shift * scale)
        y = np.arange(ny)
        field[(y < centers[:, None] - half) | (y >= centers[:, None] + half)] = 0

    pad = round(0.1 / scale)
    field[:pad] = field[-pad:] = 0
    field[:, :pad] = field[:, -pad:] = 0
    return field, offsets


def _axis(field, spacing):
    """Split at every designed cliff before subdividing the intervening flat spans."""
    cuts = np.flatnonzero(np.any(field[1:] != field[:-1], axis=1)) + 1
    bounds = np.r_[0, cuts, len(field)]
    return np.concatenate(
        [np.linspace(a, b, max(1, round((b - a) / spacing)), endpoint=False) for a, b in pairwise(bounds)]
        + [[len(field)]]
    )


def _surface(field, cfg, rng):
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
    amplitude = round(rng.uniform(min(0.02, cfg.roughness), cfg.roughness) / cfg.vertical_scale)
    noise_shape = tuple(round(size / 0.075) for size in cfg.size)
    coarse = rng.integers(-amplitude, amplitude + 1, noise_shape)
    dense = torch.nn.functional.interpolate(
        torch.from_numpy(coarse).float()[None, None], field.shape, mode="bilinear", align_corners=True
    )[0, 0].numpy()
    noise = np.rint(map_coordinates(dense, (xx, yy), order=1, mode="nearest"))
    noise[[0, -1], :] = noise[:, [0, -1]] = 0
    vertices = np.column_stack(
        (
            xx.flat[vertex] * scale,
            yy.flat[vertex] * scale,
            (z + noise.flat[vertex]) * cfg.vertical_scale,
        )
    ).astype(np.float32)

    # Wind the exposed risers toward the lower side, in both longitudinal and lateral directions.
    i, j = np.nonzero(np.diff(levels, axis=0))
    x_walls = np.column_stack((quads[i, j, 1], quads[i + 1, j, 0], quads[i + 1, j, 3], quads[i, j, 2]))
    i, j = np.nonzero(np.diff(levels, axis=1))
    y_walls = np.column_stack((quads[i, j, 2], quads[i, j + 1, 1], quads[i, j + 1, 0], quads[i, j, 3]))
    faces = np.concatenate((quads.reshape(-1, 4), x_walls, y_walls))
    return vertices, faces[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3).astype(np.int32)


class ParkourMap:
    def __init__(self, cfg, device):
        self.cfg = cfg
        self.flat_patches = {}
        rng = np.random.default_rng(cfg.seed if cfg.seed is not None else np.random.randint(2**31))
        scale = cfg.horizontal_scale
        length, width = cfg.size
        nx, ny = round(length / scale), round(width / scale)
        rows, cols = cfg.num_rows, cfg.num_cols
        pad = round(cfg.border_width / scale)
        edges = np.zeros((rows * nx + 2 * pad, cols * ny + 2 * pad), dtype=bool)
        self.terrain_origins = np.zeros((rows, cols, 3), dtype=np.float32)
        kinds = np.searchsorted([0.1, 0.4, 0.8], (np.arange(cols) + 0.5) / cols)
        if cols % 10 == 0:
            kinds = np.tile([FLAT, PLATFORM, GAP, STAIRS, GAP, PLATFORM, GAP, STAIRS, GAP, PLATFORM], cols // 10)
        if cols == 4:
            kinds = np.arange(4)
        if cfg.only_kind is not None:
            kinds[:] = cfg.only_kind
        goals = np.zeros((rows, cols, 11), np.float32)
        lateral = np.zeros_like(goals)
        counts = np.zeros((rows, cols), np.int64)
        vertices, faces = [], []
        offset = 0
        for i in range(rows):
            for j, kind in enumerate(kinds):
                x, y = pad + i * nx, pad + j * ny
                d = (cfg.fixed_level if cfg.fixed_level is not None else i) / 9
                profile, points = lane(kind, d, length, scale, rng, cfg.progressive)
                field, shifts = _layout(kind, profile, width, scale, rng, cfg.progressive)
                lateral[i, j, : len(shifts)] = shifts
                tile = edges[x : x + nx, y : y + ny]
                dx = np.diff(field, axis=0) != 0
                dy = np.diff(field, axis=1) != 0
                tile[:-1] |= dx
                tile[1:] |= dx
                tile[:, :-1] |= dy
                tile[:, 1:] |= dy
                v, f = _surface(field, cfg, rng)
                v[:, :2] += [x * scale, y * scale]
                vertices.append(v)
                faces.append(f + offset)
                offset += len(v)
                self.terrain_origins[i, j] = [x * scale + 1, (y + ny / 2) * scale, 0]
                goals[i, j, : len(points)] = np.asarray(points) + x * scale
                counts[i, j] = len(points)

        if pad:
            a, b = edges.shape
            for x0, x1, y0, y1 in (
                (0, a, 0, pad),
                (0, a, b - pad, b),
                (0, pad, pad, b - pad),
                (a - pad, a, pad, b - pad),
            ):
                vertices.append(np.array([[x0, y0, 0], [x1, y0, 0], [x1, y1, 0], [x0, y1, 0]], np.float32) * scale)
                faces.append(np.array([[0, 1, 2], [0, 2, 3]], np.int32) + offset)
                offset += 4
        self.terrain_mesh = trimesh.Trimesh(np.concatenate(vertices), np.concatenate(faces), process=False)
        self.terrain_mesh.metadata.update(kinds=kinds, goals=goals, lateral=lateral, counts=counts, edges=edges)


@configclass
class ParkourMapCfg(TerrainGeneratorCfg):
    class_type: type = ParkourMap
    size: tuple[float, float] = (18.0, 4.0)
    border_width: float = 5.0
    horizontal_scale: float = 0.05
    vertical_scale: float = 0.005
    surface_spacing: float = 0.075
    num_rows: int = 10
    num_cols: int = 40
    curriculum: bool = True
    sub_terrains: dict = {}
    only_kind: int | None = None
    fixed_level: int | None = None
    progressive: bool = False
    roughness: float = 0.06


class ParkourImporter(TerrainImporter):
    def import_mesh(self, name, mesh):
        if isinstance(SimulationContext.instance().cfg.physics, NewtonCfg):
            # MJWarp combines equal-priority materials by maximum. Keep the ground below the robot range.
            self.cfg.physics_material = replace(self.cfg.physics_material, static_friction=0.05, dynamic_friction=0.05)
        super().import_mesh(name, mesh)
        self.ray_mesh = convert_to_warp_mesh(mesh.vertices, mesh.faces, self.device)
        self.scale = self.cfg.terrain_generator.horizontal_scale
        self.edge = torch.as_tensor(mesh.metadata["edges"], device=self.device)
        self.heights = self._sample_surface()
        self.goals = torch.as_tensor(mesh.metadata["goals"], device=self.device)
        self.counts = torch.as_tensor(mesh.metadata["counts"], device=self.device)
        self.kinds = torch.as_tensor(mesh.metadata["kinds"], device=self.device)
        self.lateral = torch.as_tensor(mesh.metadata["lateral"], device=self.device)

    def _sample_surface(self):
        """Sample the actual collision surface, just inside each 5 cm cell."""
        rows, cols = self.edge.shape
        heights = torch.empty((rows, cols), device=self.device)
        y = torch.arange(cols, device=self.device) * self.scale + 1e-4
        for i in range(0, rows, 100):
            x = torch.arange(i, min(i + 100, rows), device=self.device) * self.scale + 1e-4
            starts = torch.empty((len(x), cols, 3), device=self.device)
            starts[:, :, 0] = x[:, None]
            starts[:, :, 1] = y
            starts[:, :, 2] = 10.0
            down = torch.zeros_like(starts)
            down[:, :, 2] = -1
            heights[i : i + len(x)] = raycast_mesh(starts, down, self.ray_mesh, max_dist=15.0)[0][..., 2]
        if not torch.isfinite(heights).all():
            raise ValueError("Uncovered samples in the parkour collision mesh")
        return heights

    @property
    def kind(self):
        return self.kinds[self.terrain_types]

    def near_edge(self, xy):
        i, j = self.indices(xy)
        x = i[:, None] + torch.arange(-14, 15, device=xy.device)
        return self.edge[x.clamp(0, self.edge.shape[0] - 1), j[:, None]].any(1)

    def indices(self, xy):
        i, j = (xy / self.scale).long().unbind(-1)
        return i.clamp(0, self.heights.shape[0] - 2), j.clamp(0, self.heights.shape[1] - 2)

    def scan(self, xy):
        i, j = self.indices(xy)
        h = self.heights
        return torch.minimum(h[i, j], torch.minimum(h[i + 1, j], h[i, j + 1]))
