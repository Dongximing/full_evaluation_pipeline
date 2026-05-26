#!/usr/bin/env python3
"""
THIS CAN BE USED ON EXPERIMENT DIRECTORIES COPIED FROM EVALUHUB!

Parse issue directories from an OpenHands experiment and emit a JSONL file.
 
Usage:
    python parse_instances.py <experiment_dir>
 
Output:
    <experiment_dir>/instances.jsonl
"""
 
import json
import sys
from pathlib import Path
 
 
def find_instances_dir(experiment_dir: Path) -> Path:
    """Locate the deepest OpenHands directory containing instance subdirs."""
    candidates = list(experiment_dir.glob("logs/run_evaluation/*/*/"))
    if not candidates:
        raise FileNotFoundError(
            f"No run_evaluation/<run>/<harness>/ directory found under {experiment_dir}"
        )
    if len(candidates) > 1:
        print(f"Warning: multiple candidate dirs found, using first: {candidates[0]}")
    return candidates[0]
 
 
def parse_instance(instance_dir: Path) -> dict:
    patch_path = instance_dir / "patch.diff"
    report_path = instance_dir / "report.json"
 
    patch = patch_path.read_text(encoding="utf-8") if patch_path.exists() else None
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else None
 
    return {
        "instance_id": instance_dir.name,
        "patch": patch,
        "report": report,
    }
 
 
def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <experiment_dir>")
        sys.exit(1)
 
    experiment_dir = Path(sys.argv[1]).resolve()
    if not experiment_dir.is_dir():
        print(f"Error: {experiment_dir} is not a directory")
        sys.exit(1)
 
    instances_dir = find_instances_dir(experiment_dir)
    instance_dirs = sorted(d for d in instances_dir.iterdir() if d.is_dir())
 
    if not instance_dirs:
        print(f"No instance directories found in {instances_dir}")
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