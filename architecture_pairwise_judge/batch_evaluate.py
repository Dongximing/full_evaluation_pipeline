#!/usr/bin/env python3

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from filelock import FileLock

DOCKER_IMAGE = "batch-arch-pairwise-judge"
JUDGE_NAME = "architecture_pairwise_judge"


def load_records(jsonl_path: Path) -> list[dict]:
    records = []
    with open(jsonl_path) as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def build_docker_image(pipeline_dir: Path):
    print("Building Docker image...")
    subprocess.run(
        ["docker", "build", "-t", DOCKER_IMAGE, str(pipeline_dir)],
        check=True,
    )


def ensure_bare_repo(repo: str, cloned_repos: Path) -> Path:
    repo_key = repo.replace("/", "__")
    bare_path = cloned_repos / repo_key
    lock_path = cloned_repos / f"{repo_key}.lock"

    with FileLock(lock_path):
        if bare_path.exists():
            return bare_path
        url = f"https://github.com/{repo}.git"
        print(f"[cache] Cloning bare repo {url} -> {bare_path}")
        subprocess.run(
            ["git", "clone", "--bare", url, str(bare_path)],
            check=True,
        )

    return bare_path


def setup_issue_dir(record: dict, output_dir: Path, rubric_dir: Path) -> Path:
    issue_dir = output_dir / JUDGE_NAME / record["instance_id"]
    issue_dir.mkdir(parents=True, exist_ok=True)

    instance_data = {
        "repo": record["repo"],
        "instance_id": record["instance_id"],
        "base_commit": record["base_commit"],
    }
    (issue_dir / "instance.json").write_text(json.dumps(instance_data, indent=4))
    (issue_dir / "problem_statement.txt").write_text(record["problem_statement"])

    swap = random.choice([False, True])
    if swap:
        patch_a, patch_b = record["patch_b"], record["patch_a"]
        report_a, report_b = record["report_b"], record["report_a"]
        model_a, model_b = record["model_b"], record["model_a"]
    else:
        patch_a, patch_b = record["patch_a"], record["patch_b"]
        report_a, report_b = record["report_a"], record["report_b"]
        model_a, model_b = record["model_a"], record["model_b"]

    (issue_dir / "patch_a.diff").write_text(patch_a)
    (issue_dir / "patch_b.diff").write_text(patch_b)

    assignment = {"a": model_a, "b": model_b}
    (issue_dir / "assignment.json").write_text(json.dumps(assignment, indent=4))

    if report_a is not None:
        (issue_dir / "report_a.json").write_text(json.dumps(report_a, indent=4))
    if report_b is not None:
        (issue_dir / "report_b.json").write_text(json.dumps(report_b, indent=4))

    rubric_key = record.get("rubric_directory_key", record["instance_id"])
    rubric_src = rubric_dir / rubric_key / "rubric.yaml"
    rubric_dst = issue_dir / "rubric.yaml"
    if not rubric_dst.exists():
        if not rubric_src.exists():
            raise FileNotFoundError(f"Rubric not found at {rubric_src}")
        shutil.copy2(str(rubric_src), str(rubric_dst))

    return issue_dir


def create_working_clone(bare_path: Path, issue_dir: Path) -> Path:
    repo_path = issue_dir / "repo"
    if repo_path.exists():
        return repo_path
    env = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"}
    subprocess.run(
        ["git", "clone", str(bare_path), str(repo_path)],
        check=True,
        env=env,
    )
    return repo_path


def run_docker(issue_dir: Path, env_file: Path):
    issue_dir = issue_dir.resolve()
    cmd = [
        "docker", "run", "--rm",
        "--env-file", str(env_file),
        "--user", f"{os.getuid()}:{os.getgid()}",
        "-v", f"{issue_dir}:/issue",
        DOCKER_IMAGE, "/issue",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"STDOUT:\n{result.stdout}")
        print(f"STDERR:\n{result.stderr}")
        raise subprocess.CalledProcessError(result.returncode, cmd, result.stdout, result.stderr)
    return result


def already_completed(output_dir: Path, instance_id: str) -> bool:
    result_path = output_dir / JUDGE_NAME / instance_id / "preference.yaml"
    return result_path.exists()


def write_error(issue_dir: Path, stage: str, error: Exception):
    error_file = issue_dir / "error.txt"
    error_file.write_text(f"stage: {stage}\n\n{error}\n")
    print(f"[{issue_dir.name}] Wrote error to {error_file}")


def process_issue(record: dict, cloned_repos: Path, output_dir: Path, rubric_dir: Path, env_file: Path) -> str:
    instance_id = record["instance_id"]

    if already_completed(output_dir, instance_id):
        print(f"[{instance_id}] Already completed, skipping.")
        return instance_id

    print(f"[{instance_id}] Starting...")

    try:
        issue_dir = setup_issue_dir(record, output_dir, rubric_dir)
    except FileNotFoundError as e:
        issue_dir = output_dir / JUDGE_NAME / instance_id
        issue_dir.mkdir(parents=True, exist_ok=True)
        write_error(issue_dir, "rubric_copy", e)
        raise

    try:
        bare_path = ensure_bare_repo(record["repo"], cloned_repos)
    except subprocess.CalledProcessError as e:
        write_error(issue_dir, "bare_clone", e)
        raise

    print(f"[{instance_id}] Creating working clone...")
    try:
        create_working_clone(bare_path, issue_dir)
    except subprocess.CalledProcessError as e:
        write_error(issue_dir, "working_clone", e)
        raise

    print(f"[{instance_id}] Running Docker container...")
    try:
        run_docker(issue_dir, env_file)
    except subprocess.CalledProcessError as e:
        write_error(issue_dir, "docker_run", e)
        raise
    finally:
        repo_path = issue_dir / "repo"
        if repo_path.exists():
            shutil.rmtree(repo_path)

    print(f"[{instance_id}] Done.")
    return instance_id


def main():
    os.environ["GIT_TERMINAL_PROMPT"] = "0"

    parser = argparse.ArgumentParser(
        description="Batch pairwise preference evaluation of patches against pre-generated architectural rubrics."
    )
    parser.add_argument("input_jsonl", type=Path, help="Path to JSONL file with pairwise records")
    parser.add_argument("--rubric-dir", type=Path, required=True,
                        help="Path to rubric generator output (contains <instance_id>/rubric.yaml)")
    parser.add_argument("--cloned-repos", type=Path, default=Path("cloned_repos"),
                        help="Directory for cached bare repo clones (default: ./cloned_repos)")
    parser.add_argument("--experiment-output-dir", type=Path, default=Path("batch_output"),
                        help="Directory for per-issue output (default: ./batch_output)")
    parser.add_argument("--concurrency", type=int, default=1,
                        help="Max parallel Docker containers (default: 1)")
    args = parser.parse_args()

    pipeline_dir = Path(__file__).parent.resolve()
    env_file = pipeline_dir / ".env"

    records = load_records(args.input_jsonl)
    print(f"Loaded {len(records)} records from {args.input_jsonl}")

    args.cloned_repos.mkdir(parents=True, exist_ok=True)
    args.experiment_output_dir.mkdir(parents=True, exist_ok=True)

    build_docker_image(pipeline_dir)

    succeeded = []
    failed = []

    with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        futures = {
            executor.submit(process_issue, record, args.cloned_repos, args.experiment_output_dir, args.rubric_dir, env_file): record
            for record in records
        }
        for future in as_completed(futures):
            record = futures[future]
            instance_id = record["instance_id"]
            try:
                future.result()
                succeeded.append(instance_id)
            except Exception as e:
                print(f"[{instance_id}] FAILED: {e}", file=sys.stderr)
                failed.append(instance_id)

    print(f"\n=== Summary ===")
    print(f"Total: {len(records)}")
    print(f"Succeeded: {len(succeeded)}")
    print(f"Failed: {len(failed)}")
    if failed:
        print(f"Failed instances: {', '.join(failed)}")


if __name__ == "__main__":
    main()
