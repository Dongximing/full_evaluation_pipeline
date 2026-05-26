#!/usr/bin/env python3
import argparse
from collections import Counter
from pathlib import Path

import yaml


def main():
    parser = argparse.ArgumentParser(
        description="Count final verdict values across complexity judge outputs."
    )
    parser.add_argument("instances_dir", type=Path, help="Path to the architecture_complexity_judge instances directory")
    args = parser.parse_args()

    counts = Counter()
    for yaml_path in sorted(args.instances_dir.rglob("arch_understanding_complexity.yaml")):
        data = yaml.safe_load(yaml_path.read_text())
        counts[data["final_verdict"]["label"]] += 1

    order = ["trivial", "low", "moderate", "high", "expert"]
    total = sum(counts.values())
    for label in order:
        count = counts.get(label, 0)
        print(f"{label:>10}: {count:>4}  ({count/total*100:.1f}%)")
    print(f"{'total':>10}: {total:>4}")


if __name__ == "__main__":
    main()
