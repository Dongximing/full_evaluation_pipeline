#!/usr/bin/env python3
import argparse
import json
from datetime import datetime
from pathlib import Path

JUDGE_NAME = "architecture_complexity_judge"


def load_instance_ids(jsonl_path: Path) -> list[str]:
    ids = []
    with open(jsonl_path) as f:
        for line in f:
            line = line.strip()
            if line:
                ids.append(json.loads(line)["instance_id"])
    return ids


def main():
    parser = argparse.ArgumentParser(
        description="Show progress of a complexity judge batch run."
    )
    parser.add_argument("dataset", type=Path, help="Path to the input JSONL dataset")
    parser.add_argument("--experiment-output-dir", type=Path, required=True, help="Path to the experiment output directory")
    parser.add_argument("--show-instances", action="store_true", help="List individual in-progress/errored instance IDs")
    args = parser.parse_args()

    instances_dir = args.experiment_output_dir / JUDGE_NAME
    instance_ids = load_instance_ids(args.dataset)
    total = len(instance_ids)

    completed = []
    in_progress = []
    failed = []
    not_started = []

    for instance_id in instance_ids:
        instance_dir = instances_dir / instance_id
        if not instance_dir.is_dir():
            not_started.append(instance_id)
        elif (instance_dir / "arch_understanding_complexity.yaml").exists():
            completed.append(instance_id)
        elif (instance_dir / "error.txt").exists():
            failed.append(instance_id)
        else:
            in_progress.append(instance_id)

    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Dataset:   {args.dataset} ({total} instances)")
    print(f"Output:    {instances_dir}")
    print()
    print(f"  Completed:      {len(completed):>4} / {total}  ({len(completed)/total*100:.1f}%)")
    print(f"  In progress:    {len(in_progress):>4} / {total}  ({len(in_progress)/total*100:.1f}%)")
    print(f"  Failed:         {len(failed):>4} / {total}  ({len(failed)/total*100:.1f}%)")
    print(f"  Not started:    {len(not_started):>4} / {total}  ({len(not_started)/total*100:.1f}%)")

    if args.show_instances:
        if in_progress:
            print(f"\nIn progress ({len(in_progress)}):")
            for instance_id in in_progress:
                print(f"  {instance_id}")
        if failed:
            print(f"\nFailed ({len(failed)}):")
            for instance_id in failed:
                print(f"  {instance_id}")


if __name__ == "__main__":
    main()
