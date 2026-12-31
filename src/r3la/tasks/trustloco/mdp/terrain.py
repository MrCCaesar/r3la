"""One height field shared by collision, camera and privileged sampling."""

import numpy as np
import torch
import trimesh

from isaaclab.terrains import TerrainGeneratorCfg, TerrainImporter
from isaaclab.terrains.height_field.utils import convert_height_field_to_mesh
from isaaclab.utils import configclass
from isaaclab.utils.warp.ops import convert_to_warp_mesh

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
        field = np.zeros((rows * nx + 2 * pad, cols * ny + 2 * pad), dtype=np.int16)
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
        edges = np.zeros(field.shape, dtype=bool)
        counts = np.zeros((rows, cols), np.int64)
        for i in range(rows):
            for j, kind in enumerate(kinds):
                x, y = pad + i * nx, pad + j * ny
                d = (cfg.fixed_level if cfg.fixed_level is not None else i) / 9
                profile, points = lane(kind, d, length, scale, rng, cfg.progressive)
                amplitude = round(rng.uniform(min(0.02, cfg.roughness), cfg.roughness) / cfg.vertical_scale)
                coarse = rng.integers(-amplitude, amplitude + 1, (round(length / 0.075), round(width / 0.075)))
                noise = (
                    torch.nn.functional.interpolate(
                        torch.from_numpy(coarse).float()[None, None], (nx, ny), mode="bilinear", align_corners=True
                    )[0, 0].numpy()
                    * cfg.vertical_scale
                )
                cliffs = np.flatnonzero(np.abs(np.diff(profile)) > 0.025)
                edges[x + cliffs, y : y + ny] = True
                edges[x + cliffs + 1, y : y + ny] = True
                if not cfg.progressive and kind == STAIRS:
                    lateral[i, j, : len(points) - 1] = rng.uniform(-0.1, 0.1, len(points) - 1)
                field[x : x + nx, y : y + ny] = np.rint((profile[:, None] + noise) / cfg.vertical_scale)
                self.terrain_origins[i, j] = [x * scale + 1, (y + ny / 2) * scale, 0]
                goals[i, j, : len(points)] = np.asarray(points) + x * scale
                counts[i, j] = len(points)
        vertices, faces = convert_height_field_to_mesh(field, scale, cfg.vertical_scale, slope_threshold=1.0)
        self.terrain_mesh = trimesh.Trimesh(vertices, faces, process=False)
        self.terrain_mesh.metadata.update(
            field=field, kinds=kinds, goals=goals, lateral=lateral, counts=counts, edges=edges
        )


@configclass
class ParkourMapCfg(TerrainGeneratorCfg):
    class_type: type = ParkourMap
    size: tuple[float, float] = (18.0, 4.0)
    border_width: float = 5.0
    horizontal_scale: float = 0.05
    vertical_scale: float = 0.005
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
        super().import_mesh(name, mesh)
        self.ray_mesh = convert_to_warp_mesh(mesh.vertices, mesh.faces, self.device)
        self.scale = self.cfg.terrain_generator.horizontal_scale
        self.heights = (
            torch.as_tensor(mesh.metadata["field"], device=self.device) * self.cfg.terrain_generator.vertical_scale
        )
        self.goals = torch.as_tensor(mesh.metadata["goals"], device=self.device)
        self.counts = torch.as_tensor(mesh.metadata["counts"], device=self.device)
        self.kinds = torch.as_tensor(mesh.metadata["kinds"], device=self.device)
        self.lateral = torch.as_tensor(mesh.metadata["lateral"], device=self.device)
        self.edge = torch.as_tensor(mesh.metadata["edges"], device=self.device)

    def indices(self, xy):
        i, j = (xy / self.scale).long().unbind(-1)
        return i.clamp(0, self.heights.shape[0] - 2), j.clamp(0, self.heights.shape[1] - 2)

    def scan(self, xy):
        i, j = self.indices(xy)
        h = self.heights
        return torch.minimum(h[i, j], torch.minimum(h[i + 1, j], h[i, j + 1]))
