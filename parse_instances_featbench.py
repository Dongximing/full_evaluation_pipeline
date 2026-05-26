#!/usr/bin/env python3
"""
Parse a FeatBench experiment directory and emit a JSONL file.

Usage:
    python parse_instances_featbench.py <experiment_dir>

Output:
    <experiment_dir>/instances.jsonl
"""

import json
import sys
from pathlib import Path


REPORT_KEYS = [
    "resolved", "success_f2p", "success_p2p", "success_adjusted",
    "passed_f2p_tests", "passed_p2p_tests", "passed_p2p_tests_base",
    "expected_f2p_tests", "expected_p2p_tests",
]


def load_results(experiment_dir: Path) -> dict[str, dict]:
    results_dir = experiment_dir / "results"
    jsonl_files = list(results_dir.glob("*.jsonl"))
    if not jsonl_files:
        raise FileNotFoundError(f"No JSONL file found in {results_dir}")
    if len(jsonl_files) > 1:
        print(f"Warning: multiple JSONL files found, using first: {jsonl_files[0]}")

    results = {}
    for line in jsonl_files[0].read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        report = {"resolved": row["success"]}
        for key in REPORT_KEYS[1:]:
            if key in row:
                report[key] = row[key]
        results[row["instance_id"]] = {
            "report": report,
            "total_tokens": row.get("total_tokens"),
            "input_tokens": row.get("input_tokens"),
            "output_tokens": row.get("output_tokens"),
        }
    return results


def parse_instance(instance_dir: Path, result: dict | None) -> dict:
    patch_path = instance_dir / "patch.diff"
    patch = patch_path.read_text(encoding="utf-8") if patch_path.exists() else None

    record = {
        "instance_id": instance_dir.name,
        "patch": patch,
        "report": result["report"] if result else None,
    }
    if result:
        record["total_tokens"] = result["total_tokens"]
        record["input_tokens"] = result["input_tokens"]
        record["output_tokens"] = result["output_tokens"]
    return record


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <experiment_dir>")
        sys.exit(1)

    experiment_dir = Path(sys.argv[1]).resolve()
    if not experiment_dir.is_dir():
        print(f"Error: {experiment_dir} is not a directory")
        sys.exit(1)

    results = load_results(experiment_dir)

    eval_logs_dir = experiment_dir / "eval_logs"
    instance_dirs = sorted(d for d in eval_logs_dir.iterdir() if d.is_dir())

    if not instance_dirs:
        print(f"No instance directories found in {eval_logs_dir}")
        sys.exit(1)

    output_path = experiment_dir / "instances.jsonl"
    count = 0
    with output_path.open("w", encoding="utf-8") as f:
        for d in instance_dirs:
            row = parse_instance(d, results.get(d.name))
            f.write(json.dumps(row) + "\n")
            count += 1

    print(f"Wrote {count} instances to {output_path}")


if __name__ == "__main__":
    main()
