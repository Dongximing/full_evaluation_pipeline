#!/usr/bin/env python3
import argparse
import json
from collections import Counter
from pathlib import Path

import yaml


def main():
    parser = argparse.ArgumentParser(
        description="Count preference verdicts across pairwise judge outputs."
    )
    parser.add_argument("instances_dir", type=Path, help="Path to the architecture_pairwise_judge instances directory")
    args = parser.parse_args()

    raw_counts = Counter()
    derandomized_counts = Counter()
    strength_counts = Counter()
    parse_errors = []

    for yaml_path in sorted(args.instances_dir.rglob("preference.yaml")):
        if any(part.startswith("archive_") for part in yaml_path.relative_to(args.instances_dir).parts):
            continue
        try:
            data = yaml.safe_load(yaml_path.read_text())
            preference = data["verdict"]["preference"]
            strength = data["verdict"]["strength"]
            raw_counts[preference] += 1
            strength_counts[strength] += 1

            assignment_path = yaml_path.parent / "assignment.json"
            if assignment_path.exists():
                assignment = json.loads(assignment_path.read_text())
                if preference == "A preferred":
                    derandomized_counts[f"{assignment['a']} preferred"] += 1
                elif preference == "B preferred":
                    derandomized_counts[f"{assignment['b']} preferred"] += 1
                else:
                    derandomized_counts["tie"] += 1

        except (yaml.YAMLError, KeyError, TypeError):
            parse_errors.append(yaml_path)
            continue

    raw_order = ["A preferred", "B preferred", "tie"]
    total = sum(raw_counts.values())

    print("=== Raw verdicts (as judged) ===")
    for label in raw_order:
        count = raw_counts.get(label, 0)
        pct = count / total * 100 if total else 0
        print(f"{label:>20}: {count:>4}  ({pct:.1f}%)")
    print(f"{'total':>20}: {total:>4}")

    if derandomized_counts:
        print("\n=== De-randomized verdicts (by model) ===")
        for label in sorted(derandomized_counts):
            count = derandomized_counts[label]
            pct = count / total * 100 if total else 0
            print(f"{label:>30}: {count:>4}  ({pct:.1f}%)")
        print(f"{'total':>30}: {total:>4}")

    print("\n=== Preference strength ===")
    strength_order = ["strong", "moderate", "marginal"]
    for label in strength_order:
        count = strength_counts.get(label, 0)
        pct = count / total * 100 if total else 0
        print(f"{label:>20}: {count:>4}  ({pct:.1f}%)")

    if parse_errors:
        print(f"\nSkipped {len(parse_errors)} malformed YAML files:")
        for p in parse_errors:
            print(f"  {p}")


if __name__ == "__main__":
    main()
