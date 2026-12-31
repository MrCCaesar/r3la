"""Startup labels are sampled once and written to the same simulated bodies."""

import warp as wp


def randomize_body(env, env_ids, base):
    robot = env.scene["robot"]
    ids, _ = robot.find_bodies(base)
    labels = env.action_manager.get_term("drive").domain
    labels[:, 0].uniform_(0, 3)
    labels[:, 1:4].uniform_(-0.05, 0.05)
    labels[:, 4].uniform_(0.125, 1.5)
    mass = robot.data.body_mass.torch[:, ids] + labels[:, :1]
    com = robot.data.body_com_pose_b.torch[:, ids].clone()
    com[:, 0, :3] += labels[:, 1:4]
    robot.set_masses_index(masses=mass, body_ids=ids)
    robot.set_coms_index(coms=com, body_ids=ids)
    materials = robot.root_view.get_material_properties()
    wp.to_torch(materials)[..., :2] = labels[:, 4, None, None].cpu()
    robot.root_view.set_material_properties(materials)
