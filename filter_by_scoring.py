#!/usr/bin/env python3

import argparse
import json
from pathlib import Path

import yaml

VERDICT_LEVELS = ["Low", "Acceptable", "High with concerns", "High"]


def load_records(jsonl_path: Path) -> list[dict]:
    records = []
    with open(jsonl_path) as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def get_verdict_classification(experiment_output_dir: Path, instance_id: str) -> str | None:
    yaml_path = experiment_output_dir / "architecture_patch_evaluator" / instance_id / "evaluation-patch.yaml"
    if not yaml_path.exists():
        return None
    with open(yaml_path) as f:
        data = yaml.safe_load(f)
    return data["verdict"]["classification"]


def main():
    parser = argparse.ArgumentParser(
        description="Filter a JSONL file by architecture scoring verdict."
    )
    parser.add_argument("input_jsonl", type=Path, help="Input JSONL file")
    parser.add_argument("--experiment-output-dir", type=Path, required=True,
                        help="Shared output directory (the same --experiment-output-dir passed to batch_evaluate.py)")
    parser.add_argument("--min-verdict", default="Acceptable", choices=VERDICT_LEVELS,
                        help="Minimum verdict level to keep (default: Acceptable)")
    parser.add_argument("--output", type=Path, default=None,
                        help="Output JSONL path (default: <input>_filtered_scoring.jsonl)")
    args = parser.parse_args()

    min_index = VERDICT_LEVELS.index(args.min_verdict)
    output_path = args.output or args.input_jsonl.with_stem(args.input_jsonl.stem + "_filtered_scoring")

    records = load_records(args.input_jsonl)
    kept = []
    skipped = []
    missing = []

    for record in records:
        instance_id = record["instance_id"]
        classification = get_verdict_classification(args.experiment_output_dir, instance_id)

        if classification is None:
            missing.append(instance_id)
            continue

        if VERDICT_LEVELS.index(classification) >= min_index:
            kept.append({**record, "scoring_verdict": classification})
        else:
            skipped.append((instance_id, classification))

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
