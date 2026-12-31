"""Collect one independently seeded stratum of clean student observations."""

import argparse
import random

import torch
from common import digest, make_runner, replay_args
from rsl_rl.modules.visual_trust import PREPROCESS


@torch.no_grad()
def collect(args):
    with make_runner(args) as runner:
        policy = runner.get_inference_policy()
        env = runner.env
        obs = env.get_observations()
        state = policy.initial_state(obs["policy"])
        visible = torch.ones(args.num_envs, 25, dtype=torch.bool, device=args.device)
        capacity = 400 if args.split == "bank" else 100
        rng = random.Random(args.seed)
        frames = []
        seen = ended = 0
        for step in range(2000):
            fresh = bool(obs["frame_new"][0])
            if fresh:
                for row, image in enumerate(obs["depth"]):
                    seen += 1
                    record = (step, row, image.clone())
                    if seen <= capacity:
                        frames.append(record)
                    else:
                        index = rng.randrange(seen)
                        if index < capacity:
                            frames[index] = record
            actions, state, _ = policy(obs["policy"], obs["depth"], visible, ~visible.any(1), fresh, state)
            obs, _, done, _ = env.step(actions)
            state = policy.reset(state, done)
            ended += int(done.sum())
            if ended >= 8 and seen >= capacity:
                break
        if ended < 8 or seen < capacity:
            raise RuntimeError(f"Incomplete stratum, {ended} episodes and {seen} images")
        args.output.mkdir(parents=True, exist_ok=True)
        path = args.output / f"{args.split}-{args.kind}-{args.level}.pt"
        with path.open("xb") as stream:
            torch.save(
                dict(
                    split=args.split,
                    kind=args.kind,
                    level=args.level,
                    seed=args.seed,
                    physics=args.physics,
                    episodes=ended,
                    checkpoint=digest(args.checkpoint),
                    preprocess=PREPROCESS,
                    frames=torch.stack([f[2] for f in frames]).cpu(),
                    indices=[f[:2] for f in frames],
                ),
                stream,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    replay_args(parser)
    parser.add_argument("--split", required=True, choices=("bank", "held"))
    collect(parser.parse_args())
