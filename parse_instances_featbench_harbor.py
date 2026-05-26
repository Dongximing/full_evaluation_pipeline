#!/usr/bin/env python3
"""
Parse a FeatBench Harbor experiment directory and emit a JSONL file.

Usage:
    python parse_instances_featbench_harbor.py <experiment_dir>

Output:
    <experiment_dir>/instances.jsonl
"""

import json
import sys
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_patch(path: Path) -> str | None:
    if not path.exists():
        return None
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="replace")


def task_name_from_result(result: dict[str, Any] | None, instance_dir: Path) -> str:
    if result and result.get("task_name"):
        return result["task_name"]

    # Harbor trial directories are usually <task_name>__<random_suffix>.
    parts = instance_dir.name.rsplit("__", 1)
    return parts[0] if len(parts) == 2 else instance_dir.name


def verifier_entry(report: dict[str, Any] | None, task_name: str) -> dict[str, Any] | None:
    if not report:
        return None
    if task_name in report:
        return report[task_name]
    if len(report) == 1:
        return next(iter(report.values()))
    return None


def test_bucket(entry: dict[str, Any], bucket: str) -> dict[str, list[str]]:
    status = entry.get("tests_status") or {}
    value = status.get(bucket) or {}
    return {
        "success": value.get("success") or [],
        "failure": value.get("failure") or [],
    }


def build_report(
    result: dict[str, Any] | None,
    verifier: dict[str, Any] | None,
) -> dict[str, Any]:
    report: dict[str, Any] = {}

    if verifier:
        report.update(verifier)

        f2p = test_bucket(verifier, "FAIL_TO_PASS")
        p2p = test_bucket(verifier, "PASS_TO_PASS")

        report["resolved"] = bool(verifier.get("resolved"))
        report["success_f2p"] = not f2p["failure"]
        report["success_p2p"] = not p2p["failure"]
        report["success_adjusted"] = report["resolved"]
        report["passed_f2p_tests"] = f2p["success"]
        report["passed_p2p_tests"] = p2p["success"]
        report["expected_f2p_tests"] = f2p["success"] + f2p["failure"]
        report["expected_p2p_tests"] = p2p["success"] + p2p["failure"]
    else:
        reward = None
        if result:
            reward = (result.get("verifier_result") or {}).get("rewards", {}).get("reward")
        report["resolved"] = bool(reward)

    if result:
        exception = result.get("exception_info")
        if exception:
            report["exception_type"] = exception.get("exception_type")
            report["exception_message"] = exception.get("exception_message")

    return report


def parse_instance(instance_dir: Path) -> dict[str, Any]:
    result = load_json(instance_dir / "result.json")
    task_name = task_name_from_result(result, instance_dir)
    verifier_report = load_json(instance_dir / "verifier" / "report.json")
    verifier = verifier_entry(verifier_report, task_name)

    patch = load_patch(instance_dir / "artifacts" / "patch.diff")

    record = {
        "instance_id": task_name,
        "patch": patch,
        "report": build_report(result, verifier),
    }

    agent_result = (result or {}).get("agent_result") or {}
    input_tokens = agent_result.get("n_input_tokens")
    output_tokens = agent_result.get("n_output_tokens")
    record["input_tokens"] = input_tokens
    record["output_tokens"] = output_tokens
    record["total_tokens"] = (
        input_tokens + output_tokens
        if input_tokens is not None and output_tokens is not None
        else None
    )

    return record


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <experiment_dir>")
        sys.exit(1)

    experiment_dir = Path(sys.argv[1]).resolve()
    if not experiment_dir.is_dir():
        print(f"Error: {experiment_dir} is not a directory")
        sys.exit(1)

    instance_dirs = sorted(
        d for d in experiment_dir.iterdir()
        if d.is_dir() and (d / "result.json").exists()
    )

    if not instance_dirs:
        print(f"No instance directories with result.json found in {experiment_dir}")
        sys.exit(1)

    output_path = experiment_dir / "instances.jsonl"
    count = 0
    with output_path.open("w", encoding="utf-8") as f:
        for d in instance_dirs:
            row = parse_instance(d)
            f.write(json.dumps(row) + "\n")
            count += 1

    print(f"Wrote {count} instances to {output_path}")


if __name__ == "__main__":
    main()
