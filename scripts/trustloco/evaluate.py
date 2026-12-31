"""Fixed progressive lane evaluation. One checkpoint, scene seed, and condition per invocation."""

import argparse
import json
import math
import statistics
from pathlib import Path

import torch
import torch.nn.functional as F
from common import digest, make_runner, replay_args
from rsl_rl.models.trustloco import split_policy
from rsl_rl.modules.visual_trust import VisualTrust, errors


def corrupt(image, mode, severity, seed):
    """Apply the project's approximate degradation protocol in metres."""
    if mode == "clean":
        return image
    generator = torch.Generator(device=image.device).manual_seed(seed)
    level = severity - 1
    x = (image + 0.5) * 2
    if mode in ("artifact", "combined"):
        fraction = (0.05, 0.15, 0.30)[level]
        h = round(55 * math.sqrt(fraction))
        w = round(85 * math.sqrt(fraction))
        y = torch.randint(56 - h, (len(x), 1, 1), generator=generator, device=x.device)
        left = torch.randint(86 - w, (len(x), 1, 1), generator=generator, device=x.device)
        rows = torch.arange(55, device=x.device)[:, None] - y
        cols = torch.arange(85, device=x.device) - left
        mask = (rows >= 0) & (rows < h) & (cols >= 0) & (cols < w)
        fill = 2 * torch.randint(2, (len(x), 1, 1), generator=generator, device=x.device)
        x = torch.where(mask, fill, x)
    if mode in ("sky", "combined"):
        x[:, : round(55 * (0.10, 0.25, 0.40)[level])] = 2.0
    if mode in ("gaussian", "combined"):
        x = x + torch.randn(x.shape, device=x.device, generator=generator) * (0.02, 0.05, 0.10)[level]
    if mode == "combined":
        edges = (F.pad(x.diff(dim=1).abs(), (0, 0, 0, 1)) > 0.2) | (F.pad(x.diff(dim=2).abs(), (0, 1)) > 0.2)
        width = 2 * severity + 1
        expanded = F.max_pool2d(edges.float(), width, 1, severity) > 0
        x = x.masked_fill(expanded, 2.0)
        sigma = 0.5 * severity
        radius = math.ceil(3 * sigma)
        v = torch.arange(-radius, radius + 1, device=x.device)
        kernel = torch.softmax(-0.5 * (v / sigma).square(), 0)
        padded = F.pad(x[:, None], (radius,) * 4, mode="replicate")
        x = F.conv2d(padded, torch.outer(kernel, kernel)[None, None])[:, 0]
    return x.clamp(0, 2) * 0.5 - 0.5


def summarize(rows):
    n = len(rows)
    count = sum(record["success"] for record in rows)
    p = count / n
    z = 1.96
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    radius = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    mxd = [record["mxd"] for record in rows]
    return dict(
        episodes=n,
        successes=count,
        success_pct=100 * p,
        wilson95_pct=[100 * (center - radius), 100 * (center + radius)],
        mxd_pct=statistics.mean(mxd),
        mxd_sd_pct=statistics.stdev(mxd) if n > 1 else None,
    )


@torch.no_grad()
def evaluate(args):
    if args.kind == 0 or args.episodes < 1:
        raise ValueError("Select a non-flat progressive lane and a positive episode count")
    checksum = digest(args.checkpoint)
    gate = None
    if args.method in ("trust", "switch"):
        bundle = torch.load(args.calibration, map_location=args.device, weights_only=True)
        if args.seed in bundle["seeds"]:
            raise ValueError("Test and calibration seeds overlap")
        gate = VisualTrust(bundle, checksum, args.filtered).to(args.device)
    args.output.mkdir(parents=True, exist_ok=False)
    with make_runner(args, progressive=True) as runner:
        policy = runner.get_inference_policy()
        env = runner.env
        manager = env.unwrapped.termination_manager
        stats = env.unwrapped.recorder_manager.get_term("course")
        terrain = env.unwrapped.scene.terrain
        obs = env.get_observations()
        state = policy.initial_state(obs["policy"])
        teacher = torch.zeros_like(state[1])
        starts = terrain.env_origins.cpu().tolist()
        visible = torch.ones(args.num_envs, 25, device=args.device, dtype=torch.bool)
        blocked = ~visible.any(1)
        summary = []
        paths = [[] for _ in starts]
        traces = [[] for _ in starts]
        frame = 0
        metadata = dict(
            args=vars(args),
            checkpoint=checksum,
            fusion="mlp" if policy.fusion.mixer is not None else "tcf",
            source=bundle["source"] if gate else None,
            goals=terrain.goals[0, 0].tolist(),
            finish_distance=31.0,
            difficulty=[i / 9 for i in range(10)],
            time_limit=env.unwrapped.cfg.episode_length_s,
            dt=env.unwrapped.step_dt,
        )
        (args.output / "protocol.json").write_text(json.dumps(metadata, default=str, indent=2))
        with (args.output / "episodes.jsonl").open("w") as stream:
            while len(summary) < args.episodes:
                fresh = bool(obs["frame_new"][0])
                depth = obs["depth"]
                if fresh:
                    depth = corrupt(depth, args.noise, args.severity, args.seed * 1000000 + frame)
                    frame += 1
                    if args.method == "trust":
                        visible, blocked = gate(depth)
                    elif args.method == "switch":
                        blocked = errors(gate.ae(depth), depth)[:, 0] > bundle["switch_limit"]
                        visible = (~blocked[:, None]).expand(-1, 25)
                    elif args.method == "gd":
                        visible.zero_()
                        blocked.fill_(True)
                if args.method == "oracle":
                    if fresh:
                        teacher = runner.alg.actor.scan(obs["scan"])
                    current, _ = split_policy(obs["policy"])
                    action = policy.head(
                        torch.cat((current, teacher, policy.estimator(current), runner.alg.actor.priv(obs["priv"])), 1)
                    )
                else:
                    action, state, attention = policy(obs["policy"], depth, visible, blocked, fresh, state)
                    if fresh:
                        if attention is not None:
                            vision = attention[:, :, :25].sum(2).mean(1)
                            values = torch.stack(((~visible).sum(1), blocked, vision, 1 - vision), 1).tolist()
                        else:
                            values = [
                                [n, flag, None, None]
                                for n, flag in zip((~visible).sum(1).tolist(), blocked.tolist(), strict=True)
                            ]
                        for i, value in enumerate(values):
                            traces[i].append([len(paths[i]), *value])
                obs, _, dones, _ = env.step(action)
                state = policy.reset(state, dones)
                teacher[dones.bool()] = 0
                if gate:
                    gate.reset(dones)
                for i, point in enumerate(stats.end_pos.tolist()):
                    paths[i].append(point)
                for i in dones.nonzero().flatten().tolist():
                    reason = next(name for name in manager.active_terms if manager.get_term(name)[i])
                    dx = paths[i][-1][0] - starts[i][0]
                    row = dict(
                        env=i,
                        episode=len(summary),
                        start=starts[i],
                        end=paths[i][-1],
                        reason=reason,
                        duration=len(paths[i]) * env.unwrapped.step_dt,
                        success=reason == "success",
                        mxd=100 * min(1, max(0, dx / 31)),
                        peak=max(p[0] for p in paths[i]) - starts[i][0],
                    )
                    summary.append(row)
                    print(
                        json.dumps(dict(**row, path=paths[i], visual=traces[i]), allow_nan=False),
                        file=stream,
                        flush=True,
                    )
                    paths[i], traces[i] = [], []
                    if len(summary) == args.episodes:
                        break
        (args.output / "summary.json").write_text(json.dumps(summarize(summary), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    replay_args(parser)
    parser.add_argument("--method", choices=("trust", "oracle", "gd", "bypass", "switch"), default="trust")
    parser.add_argument("--noise", choices=("clean", "artifact", "sky", "gaussian", "combined"), default="clean")
    parser.add_argument("--severity", type=int, choices=(1, 2, 3), default=1)
    parser.add_argument("--calibration", type=Path)
    parser.add_argument("--filtered", action="store_true")
    parser.add_argument("--episodes", type=int, default=512)
    args = parser.parse_args()
    if args.method in ("trust", "switch") and args.calibration is None:
        parser.error("--calibration is required for trust and switch")
    evaluate(args)
