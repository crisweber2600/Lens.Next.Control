#!/usr/bin/env python3
"""Bootstrap a local lens.next.control workspace."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


DEFAULT_REPO_URL = "https://github.com/crisweber2600/lens.next.release"
DEFAULT_RELEASE_DIR = "lens.core"
CONTROL_REPO_NAME = "lens.next.control"
COPIED_DIRECTORIES = (".github", ".agents")
WORKSPACE_DIRECTORIES = ("TargetProjects", "docs", ".lens")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Clone lens.next.release into lens.core, copy release adapters into "
            "the control repo root, and create the standard workspace folders."
        )
    )
    parser.add_argument(
        "--repo-url",
        default=DEFAULT_REPO_URL,
        help=f"Git URL for lens.next.release. Default: {DEFAULT_REPO_URL}",
    )
    parser.add_argument(
        "--branch",
        default="",
        help="Optional branch to clone from the release repo.",
    )
    parser.add_argument(
        "--release-dir",
        default=DEFAULT_RELEASE_DIR,
        help=f"Local release checkout folder. Default: {DEFAULT_RELEASE_DIR}",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace existing root .github and .agents directories before copying.",
    )
    return parser.parse_args()


def run(command: list[str], cwd: Path) -> None:
    print(f"+ {' '.join(command)}")
    subprocess.run(command, cwd=cwd, check=True)


def require_control_repo_root(root: Path) -> None:
    if not (root / ".git").is_dir():
        raise RuntimeError("Run this script from the root of the lens.next.control git repo.")

    if root.name.lower() != CONTROL_REPO_NAME:
        raise RuntimeError(
            f"Run this script from a folder named {CONTROL_REPO_NAME!r}; current folder is {root.name!r}."
        )


def clone_release_repo(root: Path, repo_url: str, branch: str, release_dir: str) -> Path:
    release_path = root / release_dir
    if release_path.exists():
        if not (release_path / ".git").is_dir():
            raise RuntimeError(
                f"{release_path} already exists but is not a git checkout. "
                "Move it aside or choose another --release-dir."
            )
        print(f"Using existing release checkout: {release_path}")
        return release_path

    command = ["git", "clone"]
    if branch:
        command.extend(["--branch", branch, "--single-branch"])
    command.extend([repo_url, str(release_path)])
    run(command, root)
    return release_path


def copy_required_directory(source_root: Path, dest_root: Path, name: str, force: bool) -> None:
    source = source_root / name
    dest = dest_root / name

    if not source.is_dir():
        raise RuntimeError(f"Required source directory is missing from release checkout: {source}")

    if dest.exists():
        if not force:
            raise RuntimeError(f"{dest} already exists. Re-run with --force to replace it.")
        if dest.is_dir():
            shutil.rmtree(dest)
        else:
            dest.unlink()

    shutil.copytree(source, dest)
    print(f"Copied {source} -> {dest}")


def ensure_workspace_directories(root: Path) -> None:
    for name in WORKSPACE_DIRECTORIES:
        path = root / name
        path.mkdir(parents=True, exist_ok=True)
        print(f"Ensured {path}")

    for tracked_empty_dir in ("docs", ".lens"):
        gitkeep = root / tracked_empty_dir / ".gitkeep"
        gitkeep.touch(exist_ok=True)


def main() -> int:
    args = parse_args()
    root = Path.cwd().resolve()

    try:
        require_control_repo_root(root)
        release_path = clone_release_repo(root, args.repo_url, args.branch, args.release_dir)

        for directory in COPIED_DIRECTORIES:
            copy_required_directory(release_path, root, directory, args.force)

        ensure_workspace_directories(root)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    print("lens.next.control workspace setup complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
