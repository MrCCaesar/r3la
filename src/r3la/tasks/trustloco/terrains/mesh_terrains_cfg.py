"""Per-lane dimensions in metres. The map supplies the shared sampling scales."""

from isaaclab.terrains import SubTerrainBaseCfg
from isaaclab.utils import configclass


@configclass
class ParkourTerrainCfg(SubTerrainBaseCfg):
    size: tuple[float, float] = (18.0, 4.0)
    horizontal_scale: float = 0.05
    vertical_scale: float = 0.005
    surface_spacing: float = 0.075
    roughness: float = 0.06
    progressive: bool = False


@configclass
class FlatTerrainCfg(ParkourTerrainCfg):
    function: str = "{DIR}.mesh_terrains:flat_terrain"


@configclass
class PlatformTerrainCfg(ParkourTerrainCfg):
    function: str = "{DIR}.mesh_terrains:platform_terrain"
    half_width_range: tuple[float, float] = (0.7, 0.9)
    height_range: tuple[float, float] = (0.03, 0.8)
    platform_length: float = 1.5


@configclass
class GapTerrainCfg(ParkourTerrainCfg):
    function: str = "{DIR}.mesh_terrains:gap_terrain"
    half_width_range: tuple[float, float] = (0.5, 0.7)
    gap_width_range: tuple[float, float] = (0.1, 0.9)
    depth_range: tuple[float, float] = (0.5, 1.0)


@configclass
class StairsTerrainCfg(ParkourTerrainCfg):
    function: str = "{DIR}.mesh_terrains:stairs_terrain"
    half_width_range: tuple[float, float] = (1.1, 1.4)
    step_height_range: tuple[float, float] = (0.04, 0.2)
    step_width_range: tuple[float, float] = (0.26, 0.34)
    max_lateral_shift: float = 0.1
