"""TrustLoco training grid and single-lane evaluation presets."""

from isaaclab.terrains import TerrainGeneratorCfg
from isaaclab.utils import configclass

from .mesh_terrains_cfg import FlatTerrainCfg, GapTerrainCfg, ParkourTerrainCfg, PlatformTerrainCfg, StairsTerrainCfg


@configclass
class ParkourMapCfg(TerrainGeneratorCfg):
    class_type: str = "{DIR}.terrain_generator:ParkourMap"
    size: tuple[float, float] = (18.0, 4.0)
    border_width: float = 5.0
    horizontal_scale: float = 0.05
    vertical_scale: float = 0.005
    surface_spacing: float = 0.075
    roughness: float = 0.06
    num_rows: int = 10
    num_cols: int = 40
    curriculum: bool = True
    sub_terrains: dict[str, ParkourTerrainCfg] = {
        "flat": FlatTerrainCfg(proportion=0.1),
        "platform": PlatformTerrainCfg(proportion=0.3),
        "gap": GapTerrainCfg(proportion=0.4),
        "stairs": StairsTerrainCfg(proportion=0.2),
    }
    only_kind: int | None = None
    fixed_level: int | None = None
    progressive: bool = False
