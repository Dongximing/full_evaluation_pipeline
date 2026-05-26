#!/usr/bin/env python3

import argparse
import json
from pathlib import Path

import yaml

VERDICT_LEVELS = ["trivial", "low", "moderate", "high", "expert"]


def load_records(jsonl_path: Path) -> list[dict]:
    records = []
    with open(jsonl_path) as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def get_verdict_label(experiment_output_dir: Path, instance_id: str) -> str | None:
    yaml_path = experiment_output_dir / "architecture_complexity_judge" / instance_id / "arch_understanding_complexity.yaml"
    if not yaml_path.exists():
        return None
    with open(yaml_path) as f:
        data = yaml.safe_load(f)
    return data["final_verdict"]["label"]


def main():
    parser = argparse.ArgumentParser(
        description="Filter a JSONL file by architectural complexity verdict."
    )
    parser.add_argument("input_jsonl", type=Path, help="Original JSONL file")
    parser.add_argument("--experiment-output-dir", type=Path, required=True,
                        help="Shared output directory (the same --experiment-output-dir passed to batch_evaluate.py)")
    parser.add_argument("--min-verdict", default="moderate", choices=VERDICT_LEVELS,
                        help="Minimum verdict level to keep (default: moderate)")
    parser.add_argument("--output", type=Path, default=None,
                        help="Output JSONL path (default: <input>_filtered.jsonl)")
    args = parser.parse_args()

    min_index = VERDICT_LEVELS.index(args.min_verdict)
    output_path = args.output or args.input_jsonl.with_stem(args.input_jsonl.stem + "_filtered")

    records = load_records(args.input_jsonl)
    kept = []
    skipped = []
    missing = []

    for record in records:
        instance_id = record["instance_id"]
        label = get_verdict_label(args.experiment_output_dir, instance_id)

        if label is None:
            missing.append(instance_id)
            continue

        if VERDICT_LEVELS.index(label) >= min_index:
            kept.append({**record, "complexity_verdict": label})
        else:
            skipped.append((instance_id, label))

    with open(output_path, "w") as f:
        for record in kept:
            f.write(json.dumps(record) + "\n")

    print(f"Total: {len(records)}")
    print(f"Kept (>= {args.min_verdict}): {len(kept)}")
    print(f"Filtered out: {len(skipped)}")
    if missing:
        print(f"Missing results: {len(missing)}")
        for m in missing:
            print(f"  - {m}")
    print(f"Output: {output_path}")


if __name__ == "__main__":
    main()
