#!/usr/bin/env python3
import argparse
import json
from collections import Counter
from pathlib import Path


COMPLEXITY_ORDER = ["trivial", "low", "moderate", "high", "expert"]
EVAL_ORDER = ["High", "High with concerns", "Acceptable", "Low"]


def load_records(path: Path) -> list[dict]:
    records = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def is_resolved(record: dict) -> bool:
    report = record.get("report")
    if not report or report == {}:
        return False
    instance_id = record["instance_id"]
    if instance_id in report:
        return report[instance_id].get("resolved", False)
    return report.get("resolved", False)


def print_counter(counter: Counter, order: list[str], total: int, indent: str = "  "):
    for label in order:
        count = counter.get(label, 0)
        pct = count / total * 100 if total else 0
        print(f"{indent}{label:>20}: {count:>4}  ({pct:.1f}%)")
    print(f"{indent}{'total':>20}: {total:>4}")


def main():
    parser = argparse.ArgumentParser(description="Overview of a packaged experiment.")
    parser.add_argument("packaged_jsonl", type=Path, help="Path to experiment_packaged.jsonl")
    args = parser.parse_args()

    records = load_records(args.packaged_jsonl)
    total = len(records)

    print(f"Experiment: {args.packaged_jsonl}")
    print(f"Total instances: {total}")
    print()

    # Complexity verdict counts
    complexity_counts = Counter(r["complexity_verdict"] for r in records)
    print("=== Complexity Verdicts ===")
    print_counter(complexity_counts, COMPLEXITY_ORDER, total)
    print()

    # Resolved counts
    has_eval = [r for r in records if r.get("evaluation_yaml") is not None]
    resolved = [r for r in has_eval if is_resolved(r)]
    unresolved = [r for r in has_eval if not is_resolved(r)]
    no_eval = total - len(has_eval)

    print("=== Resolution Status (evaluated instances only) ===")
    print(f"  {'Evaluated':>20}: {len(has_eval):>4}")
    print(f"  {'Resolved':>20}: {len(resolved):>4}  ({len(resolved)/len(has_eval)*100:.1f}%)" if has_eval else "")
    print(f"  {'Unresolved':>20}: {len(unresolved):>4}  ({len(unresolved)/len(has_eval)*100:.1f}%)" if has_eval else "")
    print(f"  {'Not evaluated':>20}: {no_eval:>4}")
    print()

    # Evaluation verdict counts (all evaluated)
    eval_counts = Counter(r["evaluation_verdict"] for r in has_eval)
    print("=== Evaluation Verdicts (all evaluated) ===")
    print_counter(eval_counts, EVAL_ORDER, len(has_eval))
    print()

    # Evaluation verdict counts (resolved only)
    eval_resolved_counts = Counter(r["evaluation_verdict"] for r in resolved)
    print("=== Evaluation Verdicts (resolved only) ===")
    print_counter(eval_resolved_counts, EVAL_ORDER, len(resolved))
    print()

    # Evaluation verdict counts (unresolved only)
    eval_unresolved_counts = Counter(r["evaluation_verdict"] for r in unresolved)
    print("=== Evaluation Verdicts (unresolved only) ===")
    print_counter(eval_unresolved_counts, EVAL_ORDER, len(unresolved))
    print()

    # Evaluation verdicts grouped by complexity
    print("=== Evaluation Verdicts by Complexity (all evaluated) ===")
    for complexity in COMPLEXITY_ORDER:
        subset = [r for r in has_eval if r["complexity_verdict"] == complexity]
        if not subset:
            continue
        counts = Counter(r["evaluation_verdict"] for r in subset)
        print(f"\n  {complexity} ({len(subset)} instances):")
        for label in EVAL_ORDER:
            count = counts.get(label, 0)
            pct = count / len(subset) * 100 if subset else 0
            print(f"    {label:>20}: {count:>4}  ({pct:.1f}%)")
    print()

    # Evaluation verdicts grouped by complexity (resolved only)
    print("=== Evaluation Verdicts by Complexity (resolved only) ===")
    for complexity in COMPLEXITY_ORDER:
        subset = [r for r in resolved if r["complexity_verdict"] == complexity]
        if not subset:
            continue
        counts = Counter(r["evaluation_verdict"] for r in subset)
        print(f"\n  {complexity} ({len(subset)} instances):")
        for label in EVAL_ORDER:
            count = counts.get(label, 0)
            pct = count / len(subset) * 100 if subset else 0
            print(f"    {label:>20}: {count:>4}  ({pct:.1f}%)")


if __name__ == "__main__":
    main()
