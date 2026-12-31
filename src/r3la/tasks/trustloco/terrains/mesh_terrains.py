"""Isaac Lab mesh sub-terrains with ordered goals and lateral waypoint offsets."""

import numpy as np

from .mesh_terrains_cfg import FlatTerrainCfg, GapTerrainCfg, PlatformTerrainCfg, StairsTerrainCfg
from .mesh_utils import build_tile


def _field(cfg):
    return np.zeros(tuple(round(size / cfg.horizontal_scale) for size in cfg.size))


def _interpolate(bounds, difficulty):
    low, high = bounds
    return low + (high - low) * difficulty


def _progressive_obstacles(length):
    """Ten test obstacles, each three metres apart, from easiest to hardest."""
    for index, difficulty in enumerate(np.linspace(0, 1, 10)):
        x = 2.0 + 3 * index
        if x + 2 > length - 1:
            raise ValueError("Progressive course must fit ten obstacles")
        yield x, difficulty


def _mirrored_flights(profile, length, scale, rise, steps, rng, width_range):
    """Mirror each ascent about the course midpoint, leaving a central landing."""
    x = rng.uniform(3, 5)
    goals = [x - 1]
    width = rng.uniform(*width_range)
    for _ in range(4):
        if x + steps * width >= length / 2 - 0.5:
            break
        for step in range(steps):
            left = round((x + step * width) / scale)
            profile[left : len(profile) - left] += rise
        goals.extend((x + (steps - 1) * width + 0.3, length - x + 0.3))
        x += rng.uniform(1.4 + rise, 4.0) if steps == 1 else steps * width + rng.uniform(0, 1)
    return sorted(goals)


def _stairs_centers(profile, centers, limit, rng):
    """Shift each three-step flight independently, keeping the middle landing centered."""
    rises = np.flatnonzero(np.diff(profile) > 0) + 1
    falls = np.flatnonzero(np.diff(profile) < 0) + 1
    starts = np.r_[rises[::3], falls[::3]]
    stops = np.r_[starts[1:], len(profile)]
    stops[len(rises) // 3 - 1] = rises[-1] + (rises[1] - rises[0])
    offsets = []
    for start, stop in zip(starts, stops, strict=True):
        shift = rng.integers(-limit, limit + 1)
        centers[start:stop] += shift
        offsets.append(shift)
    return offsets


def _raised_lane(field, profile, goals, cfg, rng, *, shift_limit=0.0):
    scale = cfg.horizontal_scale
    half = round(rng.uniform(*cfg.half_width_range) / scale)
    centers = np.full(len(profile), field.shape[1] // 2)
    offsets = []
    if shift_limit and not cfg.progressive:
        shifts = _stairs_centers(profile, centers, round(shift_limit / scale), rng)
        offsets = [shift * scale for shift in shifts]
    y = np.arange(field.shape[1])
    inside = (y >= centers[:, None] - half) & (y < centers[:, None] + half)
    field[:] = np.where(inside, profile[:, None], 0.0)
    return build_tile(field, goals, offsets, cfg, rng)


def flat_terrain(difficulty: float, cfg: FlatTerrainCfg, *, rng=None):
    """Rough ground with only the finish waypoint."""
    return build_tile(_field(cfg), [], [], cfg, np.random.default_rng(rng))


def platform_terrain(difficulty: float, cfg: PlatformTerrainCfg, *, rng=None):
    """Raised platforms with a centered, constant-width walking surface."""
    rng = np.random.default_rng(rng)
    field = _field(cfg)
    profile = np.zeros(len(field))
    length, scale = cfg.size[0], cfg.horizontal_scale
    if cfg.progressive:
        goals = []
        for start, level in _progressive_obstacles(length):
            end = start + cfg.platform_length
            profile[round(start / scale) : round(end / scale)] = _interpolate(cfg.height_range, level)
            goals.append(end + 0.25)
    else:
        rise = _interpolate(cfg.height_range, difficulty)
        goals = _mirrored_flights(profile, length, scale, rise, 1, rng, (0.26, 0.34))
    return _raised_lane(field, profile, goals, cfg, rng)


def gap_terrain(difficulty: float, cfg: GapTerrainCfg, *, rng=None):
    """A narrow bridge with cross gaps and a common floor under the side pits."""
    rng = np.random.default_rng(rng)
    field = _field(cfg)
    length, scale = cfg.size[0], cfg.horizontal_scale
    goals = []
    if cfg.progressive:
        for start, level in _progressive_obstacles(length):
            end = start + _interpolate(cfg.gap_width_range, level)
            field[round(start / scale) : round(end / scale)] = -rng.uniform(*cfg.depth_range)
            goals.append(end + 0.25)
    else:
        x = 2.5
        goals.append(x - 0.05)
        width = _interpolate(cfg.gap_width_range, difficulty)
        while len(goals) < 10:
            x += rng.uniform(1.4, 1.8) + width
            if x + width / 2 + 0.5 >= length - 1:
                break
            left = round((x - width / 2) / scale)
            field[left : left + round(width / scale)] = -rng.uniform(*cfg.depth_range)
            goals.append(x + width / 2 + 0.5)

    half = round(rng.uniform(*cfg.half_width_range) / scale)
    center = field.shape[1] // 2
    pits = np.flatnonzero(field[:, 0] < 0)
    floor = field[pits[0], 0]
    field[pits] = floor
    bridge = slice(round((2.0 if cfg.progressive else 2.5) / scale), pits[-1] + 1)
    field[bridge, : center - half] = floor
    field[bridge, center + half :] = floor
    return build_tile(field, goals, [], cfg, rng)


def stairs_terrain(difficulty: float, cfg: StairsTerrainCfg, *, rng=None):
    """Three-step flights with lateral shifts on the training course."""
    rng = np.random.default_rng(rng)
    field = _field(cfg)
    profile = np.zeros(len(field))
    length, scale = cfg.size[0], cfg.horizontal_scale
    if cfg.progressive:
        goals = []
        for start, level in _progressive_obstacles(length):
            width = rng.uniform(*cfg.step_width_range)
            for step in range(3):
                profile[round((start + width * step) / scale) :] += _interpolate(cfg.step_height_range, level)
            goals.append(start + 3 * width + 0.25)
    else:
        rise = _interpolate(cfg.step_height_range, difficulty)
        goals = _mirrored_flights(profile, length, scale, rise, 3, rng, cfg.step_width_range)
    return _raised_lane(field, profile, goals, cfg, rng, shift_limit=cfg.max_lateral_shift)
