#!/usr/bin/env python3

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

from dotenv import load_dotenv


RUBRIC_GENERATION_SKILL = "/architectural-rubric-generation-v11"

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


def generate_rubric(problem_statement: Path, repo_path: Path) -> Path:
    problem_statement = problem_statement.resolve()
    repo_path = repo_path.resolve()

    prompt = f"{RUBRIC_GENERATION_SKILL} {problem_statement} {repo_path}"
    cmd = ["claude", "-p", prompt, "--dangerously-skip-permissions"]

    print("Generating rubric...")
    result = subprocess.run(cmd, capture_output=True, text=True, env=_env())

    if result.returncode != 0:
        print(f"STDOUT: {result.stdout}")
        print(f"STDERR: {result.stderr}")
        raise subprocess.CalledProcessError(result.returncode, cmd, result.stdout, result.stderr)

    output_log = problem_statement.parent / "rubric-generation-output.txt"
    with open(output_log, "w") as f:
        f.write(result.stdout)
    print(f"Saved rubric generation output to {output_log}")

    rubric_path = problem_statement.parent / "rubric.yaml"
    print(f"Rubric generated at {rubric_path}")
    return rubric_path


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

    parser = argparse.ArgumentParser(description="Generate an architectural rubric for an issue.")
    parser.add_argument("issue_dir", type=Path, help="Path to the issue directory")
    args = parser.parse_args()

    issue_dir = args.issue_dir.resolve()
    instance_path = issue_dir / "instance.json"
    problem_statement = issue_dir / "problem_statement.txt"

    print(f"=== Issue directory: {issue_dir} ===")

    with open(instance_path) as f:
        instance = json.load(f)

    print(f"=== Step 1/3: Cloning repo ({instance['repo']}) ===")
    repo_path = clone_repo(instance["repo"], issue_dir)

    print(f"=== Step 2/3: Checking out base commit ({instance['base_commit'][:12]}) ===")
    checkout_base_commit(repo_path, instance["base_commit"])

    print(f"=== Step 3/3: Generating rubric ===")
    try:
        generate_rubric(problem_statement, repo_path)
    finally:
        print(f"=== Saving Claude Code logs ===")
        save_claude_logs(issue_dir)

    print("=== Done ===")


if __name__ == "__main__":
    main()
