"""Axial depth from the static collision mesh."""

import math

import torch
import torch.nn.functional as F

from isaaclab.managers import ManagerTermBase
from isaaclab.utils.math import matrix_from_quat
from isaaclab.utils.warp.ops import raycast_mesh


def pinhole(device):
    y, x = torch.meshgrid(torch.arange(60, device=device), torch.arange(106, device=device), indexing="ij")
    f = 53 / math.tan(math.radians(43.5))
    return F.normalize(torch.stack((torch.ones_like(x), (52.5 - x) / f, (29.5 - y) / f), -1).reshape(-1, 3), dim=-1)


def axial_depth(distance, cosine):
    axial = (distance * cosine).reshape(-1, 1, 60, 106)[:, :, :-2].clamp(0, 2)
    return F.interpolate(axial, (55, 85), mode="bicubic", align_corners=False).squeeze(1) * 0.5 - 0.5


class DepthCamera(ManagerTermBase):
    def __init__(self, cfg, env):
        super().__init__(cfg, env)
        self.offset = torch.tensor(cfg.params["offset"], device=env.device)
        self.rays = pinhole(env.device)
        self.position = torch.empty(env.num_envs, 3, device=env.device)
        self.pitch = torch.empty(env.num_envs, device=env.device)
        self.image = torch.zeros(env.num_envs, 55, 85, device=env.device)
        self.last = None

    def reset(self, env_ids=None):
        ids = slice(None) if env_ids is None else env_ids
        if isinstance(ids, slice):
            ids = torch.arange(self.num_envs, device=self.device)[ids]
        if len(ids) == self.num_envs:
            self.last = -1
        jitter = F.normalize(torch.randn(len(ids), 3, device=self.position.device), dim=-1)
        self.position[ids] = self.offset + 0.002 * jitter * torch.rand_like(jitter[:, :1]).pow(1 / 3)
        self.pitch[ids] = torch.empty_like(jitter[:, 0]).uniform_(math.radians(8), math.radians(12))
        self.image[ids] = 0

    def __call__(self, env, offset):
        step = env.common_step_counter
        if self.last is not None and step % 5 == 0 and step != self.last:
            data = env.scene["robot"].data
            rotation = matrix_from_quat(data.root_quat_w.torch)
            origin = data.root_pos_w.torch + torch.bmm(rotation, self.position.unsqueeze(2)).squeeze(2)
            c, s = self.pitch.cos()[:, None], self.pitch.sin()[:, None]
            x, y, z = self.rays.unbind(1)
            local = torch.stack((x * c + z * s, y.expand(len(c), -1), z * c - x * s), -1)
            directions = torch.bmm(local, rotation.transpose(1, 2))
            starts = origin[:, None].expand_as(directions).contiguous()
            distance = raycast_mesh(starts, directions, env.scene.terrain.ray_mesh, max_dist=10, return_distance=True)[
                1
            ]
            self.image.copy_(axial_depth(distance, x))
            self.last = step
        return self.image
