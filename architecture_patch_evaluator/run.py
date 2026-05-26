#!/usr/bin/env python3

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

from dotenv import load_dotenv


PATCH_EVALUATION_SKILL = "/patch-evaluation-v11"

REQUIRED_ENV_VARS = [
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_DEFAULT_OPUS_MODEL",
    "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "ANTHROPIC_HAIKU_MODEL",
]


def clone_repo(repo: str, issue_dir: Path) -> Path:
    repo_path = (issue_dir / "repo").resolve()

    if repo_path.exists():
        print(f"Repo already cloned at {repo_path}")
        return repo_path

    url = f"https://github.com/{repo}.git"
    print(f"Cloning {url} into {repo_path}...")
    subprocess.run(["git", "clone", url, str(repo_path)], check=True)

    return repo_path


def checkout_base_commit(repo_path: Path, base_commit: str):
    print(f"Checking out {base_commit}...")
    subprocess.run(["git", "reset", "--hard"], cwd=repo_path, check=True)
    subprocess.run(["git", "clean", "-fdx"], cwd=repo_path, check=True)
    subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "checkout", base_commit], cwd=repo_path, check=True)


def evaluate_patch(problem_statement: Path, patch_path: Path, rubric_path: Path, repo_path: Path):
    problem_statement = problem_statement.resolve()
    patch_path = patch_path.resolve()
    rubric_path = rubric_path.resolve()
    repo_path = repo_path.resolve()

    prompt = f"{PATCH_EVALUATION_SKILL} {problem_statement} {patch_path} {rubric_path} {repo_path}"
    cmd = ["claude", "-p", prompt, "--dangerously-skip-permissions"]

    patch_stem = patch_path.stem
    print(f"Evaluating {patch_path.name}...")
    result = subprocess.run(cmd, capture_output=True, text=True, env=_env())

    if result.returncode != 0:
        print(f"STDOUT: {result.stdout}")
        print(f"STDERR: {result.stderr}")
        raise subprocess.CalledProcessError(result.returncode, cmd, result.stdout, result.stderr)

    output_log = problem_statement.parent / f"evaluation-output-{patch_stem}.txt"
    with open(output_log, "w") as f:
        f.write(result.stdout)

    print(f"Saved evaluation output to {output_log}")


def save_claude_logs(issue_dir: Path):
    claude_dir = Path.home() / ".claude"
    if not claude_dir.exists():
        print("No .claude directory found to save.")
        return
    dest = issue_dir / "claude_logs"
    shutil.copytree(claude_dir, dest, dirs_exist_ok=True)
    print(f"Saved .claude directory to {dest}")


def _env():
    env = os.environ.copy()
    for var in REQUIRED_ENV_VARS:
        if var not in env:
            raise ValueError(f"Required environment variable {var} is not set")
    return env


def main():
    load_dotenv()
    os.environ["GIT_LFS_SKIP_SMUDGE"] = "1"

    parser = argparse.ArgumentParser(description="Evaluate patches against a pre-generated architectural rubric.")
    parser.add_argument("issue_dir", type=Path, help="Path to the issue directory")
    args = parser.parse_args()

    issue_dir = args.issue_dir.resolve()
    instance_path = issue_dir / "instance.json"
    problem_statement = issue_dir / "problem_statement.txt"
    rubric_path = issue_dir / "rubric.yaml"

    print(f"=== Issue directory: {issue_dir} ===")

    if not rubric_path.exists():
        raise FileNotFoundError(f"Rubric not found at {rubric_path}. Run rubric generation first.")

    with open(instance_path) as f:
        instance = json.load(f)

    print(f"=== Step 1/3: Cloning repo ({instance['repo']}) ===")
    repo_path = clone_repo(instance["repo"], issue_dir)

    print(f"=== Step 2/3: Checking out base commit ({instance['base_commit'][:12]}) ===")
    checkout_base_commit(repo_path, instance["base_commit"])

    patches = sorted(issue_dir.glob("*.diff"))
    print(f"=== Step 3/3: Evaluating {len(patches)} patch(es) ===")
    try:
        for i, patch_path in enumerate(patches, 1):
            print(f"--- Patch {i}/{len(patches)}: {patch_path.name} ---")
            checkout_base_commit(repo_path, instance["base_commit"])
            evaluate_patch(problem_statement, patch_path, rubric_path, repo_path)
    finally:
        print(f"=== Saving Claude Code logs ===")
        save_claude_logs(issue_dir)

    print("=== Done ===")


if __name__ == "__main__":
    main()
