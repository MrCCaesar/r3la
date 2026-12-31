"""Build a checkpoint-specific bank and fit calibrated local and global gates."""

import argparse
from pathlib import Path

import torch
from common import digest
from rsl_rl.modules.visual_trust import PREPROCESS, DepthAE, VisualTrust, calibrate


def validate(sample, key, expected, seeds):
    split, kind, level = key
    count = 400 if split == "bank" else 100
    if key != (sample["split"], sample["kind"], sample["level"]) or sample["seed"] in seeds:
        raise ValueError(f"Duplicate seed or mislabeled stratum {key}")
    if sample["checkpoint"] != expected or sample["preprocess"] != PREPROCESS:
        raise ValueError("Checkpoint or preprocessing mismatch")
    if sample["episodes"] < 8 or sample["frames"].shape != (count, 55, 85) or len(set(sample["indices"])) != count:
        raise ValueError(f"Incomplete stratum {key}")
    if not torch.isfinite(sample["frames"]).all():
        raise ValueError(f"Non-finite depth in {key}")
    seeds.add(sample["seed"])


@torch.no_grad()
def build(args):
    device = args.device
    checkpoint = digest(args.checkpoint)
    state = torch.load(args.checkpoint, weights_only=True, map_location="cpu")["trustloco"]["aux"]
    model = DepthAE().to(device).eval()
    model.load_state_dict({k[3:]: v for k, v in state.items() if k.startswith("ae.")})
    seeds = set()
    groups = {}
    max_error = 0.0
    for split in ("bank", "held"):
        features = []
        for kind in range(4):
            for level in range(10):
                path = args.data / f"{split}-{kind}-{level}.pt"
                sample = torch.load(path, map_location="cpu", weights_only=True)
                validate(sample, (split, kind, level), checkpoint, seeds)
                for x in sample["frames"].to(device).split(128):
                    features.append(model.features(x))
                    if split == "bank":
                        max_error = max(max_error, (model(x) - x).square().mean((1, 2)).max().item())
        groups[split] = torch.cat(features)
    blocked = torch.load(args.occluded, weights_only=True, map_location=device)
    if blocked["preprocess"] != PREPROCESS or blocked["source"] not in ("real", "synthetic"):
        raise ValueError("Occluded frames require preprocessing and source metadata")
    bundle = calibrate(model, groups["bank"], groups["held"], blocked["frames"], checkpoint, blocked["source"])
    bundle.update(seeds=sorted(seeds), occluded_sha256=digest(args.occluded), switch_limit=max_error)
    VisualTrust(bundle, checkpoint)
    with args.output.open("xb") as stream:
        torch.save(bundle, stream)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("checkpoint", "data", "occluded", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--device", default="cuda:0")
    build(parser.parse_args())
