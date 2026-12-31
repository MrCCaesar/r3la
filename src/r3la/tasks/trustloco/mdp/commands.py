"""Per-episode waypoint state shared by terminations, rewards and curriculum."""

import torch
import torch.nn.functional as F

from isaaclab.managers import CommandTerm, CommandTermCfg
from isaaclab.utils import configclass
from isaaclab.utils.math import euler_xyz_from_quat, wrap_to_pi

from ..terrains import FLAT, GAP, PLATFORM


class Course(CommandTerm):
    def __init__(self, cfg, env):
        super().__init__(cfg, env)
        self.terrain = env.scene.terrain
        self.data = env.scene["robot"].data
        self.progressive = self.terrain.cfg.terrain_generator.progressive
        self.rows = torch.arange(env.num_envs, device=env.device)
        self.goal = torch.zeros_like(self.rows)
        self.hits = torch.zeros_like(self.rows)
        self.success = torch.zeros_like(self.rows, dtype=torch.bool)
        self.speed = torch.zeros_like(self.time_left)
        self.requested = torch.zeros_like(self.time_left)
        self.flat_yaw = torch.zeros_like(self.time_left)
        self.error = torch.zeros_like(self.time_left)
        self.last = -1

    @property
    def command(self):
        return torch.stack((self.error, self.speed), -1)

    @property
    def delta(self):
        t = self.terrain
        x = t.goals[t.terrain_levels, t.terrain_types, self.goal]
        y = t.env_origins[:, 1] + t.lateral[t.terrain_levels, t.terrain_types, self.goal]
        return torch.stack((x, y), -1) - self.data.root_pos_w.torch[:, :2]

    @property
    def direction(self):
        flat = torch.stack((self.flat_yaw.cos(), self.flat_yaw.sin()), 1)
        return torch.where((self.terrain.kind == FLAT)[:, None], flat, F.normalize(self.delta, dim=1))

    @property
    def yaw_error(self):
        heading = self.direction
        yaw = euler_xyz_from_quat(self.data.root_quat_w.torch)[2]
        return wrap_to_pi(torch.atan2(heading[:, 1], heading[:, 0]) - yaw)

    def advance(self):
        if self.last == self._env.common_step_counter:
            return self.success
        t = self.terrain
        self.last = self._env.common_step_counter
        last = self.goal == t.counts[t.terrain_levels, t.terrain_types] - 1
        reached = self.delta.norm(dim=1) < 0.2
        if self.progressive:
            reached = (self.delta[:, 0] <= 0) & (
                (self.data.root_pos_w.torch[:, 1] - t.env_origins[:, 1]).abs() < t.cfg.terrain_generator.size[1] / 2
            )
        self.hits += reached.long()
        move = (reached if self.progressive else self.hits * self._env.step_dt > 0.1) & ~last
        self.goal += move.long()
        self.hits[move] = 0
        self.success = last & reached
        return self.success

    def reset(self, env_ids=None):
        ids = self.rows if env_ids is None else env_ids
        if isinstance(ids, slice):
            ids = self.rows[ids]
        for buf in (self.goal, self.hits, self.success):
            buf[ids] = 0
        result = super().reset(ids)
        self.error[ids] = self.yaw_error[ids]
        return result

    def _update_metrics(self):
        pass

    def _resample_command(self, env_ids):
        kind = self.terrain.kind[env_ids]
        speed = torch.rand(len(kind), device=self.device)
        speed = torch.where(kind == PLATFORM, speed * 0.8, speed)
        speed = torch.where(speed <= torch.where(kind == PLATFORM, 0.3, 0.2), 0.0, speed)
        self.requested[env_ids] = torch.where(kind == GAP, speed.clamp_min(0.5), speed)
        self.speed[env_ids] = 1.0 if self.progressive else self.requested[env_ids]
        self.flat_yaw[env_ids] = torch.empty_like(speed).uniform_(-1.2, 1.2)
        self.time_left[env_ids] = torch.where(kind == FLAT, 2.0, 6.0) if not self.progressive else 1e6
        self.time_left[env_ids] -= 1e-4  # Float32 countdown must resample at step 100 or 300.

    def _update_command(self):
        y = self.data.root_pos_w.torch[:, 1] - self.terrain.env_origins[:, 1]
        outward = (y.abs() > self.terrain.cfg.terrain_generator.size[1] / 2 - 0.5) & (self.flat_yaw * y > 0)
        self.flat_yaw[outward] *= -1
        if not self.progressive:
            near = self.terrain.near_edge(self.data.root_pos_w.torch[:, :2])
            self.speed = torch.where(
                near & (self.terrain.kind == PLATFORM), self.requested.clamp_min(0.5), self.requested
            )
        if self._env.common_step_counter % 5 == 0:
            self.error.copy_(self.yaw_error)


@configclass
class CourseCfg(CommandTermCfg):
    class_type: type = Course
    resampling_time_range: tuple[float, float] = (6.0, 6.0)
