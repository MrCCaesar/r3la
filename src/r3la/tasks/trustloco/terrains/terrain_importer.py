"""Expose the same mesh to the simulator, depth camera and MDP queries."""

import torch

from isaaclab.sim import SimulationContext
from isaaclab.terrains import TerrainImporter
from isaaclab.utils import replace
from isaaclab.utils.warp.ops import convert_to_warp_mesh, raycast_mesh
from isaaclab_newton.physics import NewtonCfg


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
