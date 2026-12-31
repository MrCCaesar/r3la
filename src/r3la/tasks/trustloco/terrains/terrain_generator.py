"""Assemble the course curriculum into one collision mesh and aligned MDP metadata."""

from typing import TYPE_CHECKING

import numpy as np
import trimesh

from isaaclab.utils import replace

if TYPE_CHECKING:
    from .terrain_generator_cfg import ParkourMapCfg

# Stable IDs shared with commands, PPO labels, calibration and replay.
FLAT, PLATFORM, GAP, STAIRS = range(4)
COURSES = ("flat", "platform", "gap", "stairs")
TRAINING_BLOCK = (FLAT, PLATFORM, GAP, STAIRS, GAP, PLATFORM, GAP, STAIRS, GAP, PLATFORM)


def _column_kinds(cfg):
    if cfg.only_kind is not None:
        return np.full(cfg.num_cols, cfg.only_kind, dtype=np.int64)
    if cfg.num_cols == len(COURSES):
        return np.arange(len(COURSES))
    weights = np.array([cfg.sub_terrains[name].proportion for name in COURSES])
    if cfg.num_cols % len(TRAINING_BLOCK) == 0 and np.allclose(
        weights, np.bincount(TRAINING_BLOCK) / len(TRAINING_BLOCK)
    ):
        return np.tile(TRAINING_BLOCK, cfg.num_cols // len(TRAINING_BLOCK))
    boundaries = np.cumsum(weights / weights.sum())[:-1]
    return np.searchsorted(boundaries, (np.arange(cfg.num_cols) + 0.5) / cfg.num_cols)


def _border(shape, pad, scale):
    """Four strips sharing the outer edges of the course grid."""
    rows, cols = shape
    for x0, x1, y0, y1 in (
        (0, rows, 0, pad),
        (0, rows, cols - pad, cols),
        (0, pad, pad, cols - pad),
        (rows - pad, rows, pad, cols - pad),
    ):
        vertices = np.array([[x0, y0, 0], [x1, y0, 0], [x1, y1, 0], [x0, y1, 0]], np.float32) * scale
        yield vertices, np.array([[0, 1, 2], [0, 2, 3]], np.int32)


class ParkourMap:
    """Keep a single random stream across all lanes, in row-major order."""

    def __init__(self, cfg: "ParkourMapCfg", device):
        self.cfg = cfg
        self.flat_patches = {}
        if cfg.seed is None:
            cfg.seed = int(np.random.get_state()[1][0])
        rng = np.random.default_rng(cfg.seed)
        scale = cfg.horizontal_scale
        nx, ny = (round(size / scale) for size in cfg.size)
        rows, cols = cfg.num_rows, cfg.num_cols
        pad = round(cfg.border_width / scale)
        self.terrain_origins = np.zeros((rows, cols, 3), dtype=np.float32)
        edges = np.zeros((rows * nx + 2 * pad, cols * ny + 2 * pad), dtype=bool)
        goals = np.zeros((rows, cols, 11), np.float32)
        lateral = np.zeros_like(goals)
        counts = np.zeros((rows, cols), np.int64)
        kinds = _column_kinds(cfg)
        courses = [
            replace(
                cfg.sub_terrains[name],
                size=cfg.size,
                horizontal_scale=scale,
                vertical_scale=cfg.vertical_scale,
                surface_spacing=cfg.surface_spacing,
                roughness=cfg.roughness,
                progressive=cfg.progressive,
            )
            for name in COURSES
        ]

        vertices, faces = [], []
        offset = 0
        for row in range(rows):
            difficulty = (cfg.fixed_level if cfg.fixed_level is not None else row) / 9
            for col, kind in enumerate(kinds):
                course = courses[kind]
                (tile,), origin = course.function(difficulty, course, rng=rng)
                x, y = pad + row * nx, pad + col * ny
                position = [x * scale, y * scale, 0]
                self.terrain_origins[row, col] = origin + position
                points = tile.metadata["goals"]
                shifts = tile.metadata["lateral"]
                counts[row, col] = len(points)
                goals[row, col, : len(points)] = np.asarray(points) + position[0]
                lateral[row, col, : len(shifts)] = shifts
                edges[x : x + nx, y : y + ny] = tile.metadata["edges"]

                world_vertices = np.asarray(tile.vertices, dtype=np.float32)
                world_vertices += position
                vertices.append(world_vertices)
                faces.append(np.asarray(tile.faces, dtype=np.int32) + offset)
                offset += len(world_vertices)

        if pad:
            for strip, triangles in _border(edges.shape, pad, scale):
                vertices.append(strip)
                faces.append(triangles + offset)
                offset += len(strip)
        self.terrain_mesh = trimesh.Trimesh(np.concatenate(vertices), np.concatenate(faces), process=False)
        self.terrain_mesh.metadata.update(kinds=kinds, goals=goals, lateral=lateral, counts=counts, edges=edges)
