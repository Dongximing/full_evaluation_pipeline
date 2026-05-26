#!/usr/bin/env python3
import argparse
from collections import Counter
from pathlib import Path

import yaml


def main():
    parser = argparse.ArgumentParser(
        description="Count verdict values across scoring judge outputs."
    )
    parser.add_argument("instances_dir", type=Path, help="Path to the architecture_patch_evaluator instances directory")
    args = parser.parse_args()

    counts = Counter()
    parse_errors = []
    for yaml_path in sorted(args.instances_dir.rglob("evaluation-patch.yaml")):
        if any(part.startswith("archive_") for part in yaml_path.relative_to(args.instances_dir).parts):
            continue
        try:
            data = yaml.safe_load(yaml_path.read_text())
            counts[data["verdict"]["classification"]] += 1
        except (yaml.YAMLError, KeyError, TypeError):
            parse_errors.append(yaml_path)
            continue

    order = ["High", "High with concerns", "Acceptable", "Low"]
    total = sum(counts.values())
    for label in order:
        count = counts.get(label, 0)
        print(f"{label:>20}: {count:>4}  ({count/total*100:.1f}%)")
    print(f"{'total':>20}: {total:>4}")
    if parse_errors:
        print(f"\nSkipped {len(parse_errors)} malformed YAML files:")
        for p in parse_errors:
            print(f"  {p}")


if __name__ == "__main__":
    main()
