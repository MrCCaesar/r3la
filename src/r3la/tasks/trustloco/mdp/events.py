"""Keep the sampled domain labels aligned with the physical parameters."""

import torch
import warp as wp

from isaaclab.managers import ManagerTermBase
from isaaclab_newton.physics import NewtonCfg


class RandomizeDomain(ManagerTermBase):
    def __init__(self, cfg, env):
        super().__init__(cfg, env)
        self.body = torch.zeros(env.num_envs, 5, device=env.device)
        self.gains = torch.zeros(env.num_envs, 2, env.scene["robot"].num_joints, device=env.device)

    def __call__(self, env, env_ids, base):
        robot = env.scene["robot"]
        ids, _ = robot.find_bodies(base)
        labels = self.body
        labels[:, 0].uniform_(0, 3)
        labels[:, 1:4].uniform_(-0.05, 0.05)
        labels[:, 4].uniform_(0.125, 1.5)
        mass = robot.data.body_mass.torch[:, ids] + labels[:, :1]
        com = robot.data.body_com_pose_b.torch[:, ids].clone()
        com[:, 0, :3] += labels[:, 1:4]
        robot.set_masses_index(masses=mass, body_ids=ids)
        robot.set_coms_index(coms=com, body_ids=ids)
        if isinstance(env.sim.cfg.physics, NewtonCfg):
            from newton import ModelFlags

            manager = env.sim.backend_manager
            mu = robot.root_view.get_attribute("shape_material_mu", manager.backend.model)[:, 0]
            wp.to_torch(mu)[:] = labels[:, 4:5]
            manager.add_model_change(ModelFlags.SHAPE_PROPERTIES)
        else:
            materials = robot.root_view.get_material_properties()
            wp.to_torch(materials)[..., :2] = labels[:, 4, None, None].cpu()
            robot.root_view.set_material_properties(materials)

        # Sample relative changes directly, including axes whose nominal stiffness is zero.
        pd = robot.actuators["drive"]
        self.gains.uniform_(-0.2, 0.2)
        pd.stiffness.mul_(1 + self.gains[:, 0])
        pd.damping.mul_(1 + self.gains[:, 1])
