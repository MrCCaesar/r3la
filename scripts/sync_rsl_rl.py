"""Sync Isaac Lab and install the sibling RSL-RL checkout or the fork's dev branch."""

import os
import subprocess
import sys
import tomllib
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    lab = root.parent / "IsaacLab"
    local = root.parent / "rsl_rl"
    env = (root / os.environ.get("UV_PROJECT_ENVIRONMENT", ".venv")).resolve()
    lab30 = (lab / "VERSION").read_text().strip().startswith("3.0.")
    project = lab if lab30 else root
    sync = ["uv", "sync", "--project", str(project), "--frozen", "--no-install-package", "rsl-rl-lib"]
    subprocess.run(
        [*sync, "--extra", "rsl-rl", *sys.argv[1:]],
        cwd=root,
        env={**os.environ, "UV_PROJECT_ENVIRONMENT": str(env)},
        check=True,
    )
    if "--dry-run" in sys.argv:
        return
    install = ["uv", "pip", "install", "--no-config", "--python", str(env), "--no-deps"]
    if lab30:
        install.extend(["--editable", str(root)])
    if (local / "pyproject.toml").is_file() and (local / "rsl_rl" / "__init__.py").is_file():
        install.extend(["--editable", str(local)])
    else:
        project_cfg = tomllib.loads((root / "pyproject.toml").read_text())
        source = project_cfg["tool"]["uv"]["sources"]["rsl-rl-lib"]
        install.extend(["--refresh-package", "rsl-rl-lib", f"rsl-rl-lib @ git+{source['git']}@{source['branch']}"])
    subprocess.run(install, cwd=root, check=True)


if __name__ == "__main__":
    main()
