#!/usr/bin/env python3
import argparse
import json
from collections import defaultdict
from pathlib import Path

import yaml

JUDGE_NAME = "architecture_complexity_judge"
VERDICT_ORDER = ["trivial", "low", "moderate", "high", "expert"]


def main():
    parser = argparse.ArgumentParser(
        description="Show relationship between patch statistics and complexity verdicts."
    )
    parser.add_argument("dataset", type=Path, help="Path to the input JSONL dataset")
    parser.add_argument("--experiment-output-dir", type=Path, required=True, help="Path to the experiment output directory")
    args = parser.parse_args()

    output_dir = args.experiment_output_dir / JUDGE_NAME

    records = {}
    with open(args.dataset) as f:
        for line in f:
            r = json.loads(line)
            records[r["instance_id"]] = r["patch"]

    rows = []
    for instance_id, patch in records.items():
        verdict_path = output_dir / instance_id / "arch_understanding_complexity.yaml"
        if not verdict_path.exists():
            continue
        verdict_data = yaml.safe_load(verdict_path.read_text())
        verdict = verdict_data["final_verdict"]["label"]

        lines = patch.split("\n")
        additions = sum(1 for l in lines if l.startswith("+") and not l.startswith("+++"))
        deletions = sum(1 for l in lines if l.startswith("-") and not l.startswith("---"))
        files_changed = sum(1 for l in lines if l.startswith("diff --git"))
        total_chars = len(patch)

        rows.append((instance_id, verdict, additions, deletions, files_changed, total_chars))

    rows.sort(key=lambda r: (VERDICT_ORDER.index(r[1]), r[0]))

    print(f"{'Instance':45s} {'Verdict':10s} {'Adds':>6s} {'Dels':>6s} {'Files':>5s} {'Chars':>8s}")
    print("-" * 86)
    for inst, v, a, d, fc, tc in rows:
        print(f"{inst:45s} {v:10s} {a:6d} {d:6d} {fc:5d} {tc:8d}")

    stats = defaultdict(lambda: {"adds": [], "dels": [], "files": [], "chars": [], "total_lines": []})
    for _, v, a, d, fc, tc in rows:
        stats[v]["adds"].append(a)
        stats[v]["dels"].append(d)
        stats[v]["files"].append(fc)
        stats[v]["chars"].append(tc)
        stats[v]["total_lines"].append(a + d)

    print()
    print(f"{'Verdict':10s} {'N':>3s} {'Avg Adds':>10s} {'Avg Dels':>10s} {'Avg Lines':>10s} {'Avg Files':>10s} {'Avg Chars':>10s}")
    print("-" * 67)
    for v in VERDICT_ORDER:
        if v not in stats:
            continue
        s = stats[v]
        n = len(s["adds"])
        print(f"{v:10s} {n:3d} {sum(s['adds'])/n:10.1f} {sum(s['dels'])/n:10.1f} {sum(s['total_lines'])/n:10.1f} {sum(s['files'])/n:10.1f} {sum(s['chars'])/n:10.1f}")


if __name__ == "__main__":
    main()
