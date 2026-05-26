#!/usr/bin/env python3
import argparse
import json
from pathlib import Path


def load_jsonl(path: Path):
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def build_instance_lookup(results_path: Path):
    lookup = {}
    for row in load_jsonl(results_path):
        key = row.get("base_id") or row["instance_id"]
        if key not in lookup:
            lookup[key] = {
                "complexity_verdict": row.get("complexity_verdict"),
                "complexity_yaml": row.get("complexity_yaml"),
                "rubric_yaml": row.get("rubric_yaml"),
            }
            continue

        # Prefer any row that actually has the missing payload.
        for field in ("complexity_verdict", "complexity_yaml", "rubric_yaml"):
            if lookup[key].get(field) is None and row.get(field) is not None:
                lookup[key][field] = row[field]
    return lookup


def build_patch_eval_lookup(results_path: Path):
    lookup = {}
    for row in load_jsonl(results_path):
        if row.get("evaluation_verdict") is None:
            continue
        lookup[row["instance_id"]] = {
            "patch_eval_verdict": row.get("evaluation_verdict"),
            "patch_eval_yaml": row.get("evaluation_yaml"),
            "patch_eval_report": row.get("report"),
            "stage3_instance_id": row["instance_id"],
            "stage3_base_id": row.get("base_id"),
        }
    return lookup


def merge_source(
    source_name: str,
    source_path: Path,
    instance_lookup: dict,
    patch_eval_lookup: dict,
    out,
):
    counts = {
        "total": 0,
        "with_complexity": 0,
        "with_patch_eval": 0,
    }

    for row in load_jsonl(source_path):
        counts["total"] += 1

        original_instance_id = row["instance_id"]
        trajectory_key = row["trajectory_key"]
        compound_id = f"{original_instance_id}__{source_name}_{trajectory_key}"

        complexity = instance_lookup.get(
            original_instance_id,
            {
                "complexity_verdict": None,
                "complexity_yaml": None,
                "rubric_yaml": None,
            },
        )
        patch_eval = patch_eval_lookup.get(
            compound_id,
            {
                "patch_eval_verdict": None,
                "patch_eval_yaml": None,
                "patch_eval_report": None,
                "stage3_instance_id": None,
                "stage3_base_id": None,
            },
        )

        if complexity["complexity_verdict"] is not None:
            counts["with_complexity"] += 1
        if patch_eval["patch_eval_verdict"] is not None:
            counts["with_patch_eval"] += 1

        merged = {
            **row,
            "trajectory_source": source_name,
            "original_instance_id": original_instance_id,
            "trajectory_compound_id": compound_id,
            **complexity,
            **patch_eval,
        }
        out.write(json.dumps(merged) + "\n")

    return counts


def main():
    parser = argparse.ArgumentParser(
        description="Left join experiment complexity and patch-eval results onto replay-exported trajectories."
    )
    parser.add_argument("--cc-trajectories", type=Path, required=True)
    parser.add_argument("--oh-trajectories", type=Path, required=True)
    parser.add_argument("--results-jsonl", type=Path, required=True)
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()

    instance_lookup = build_instance_lookup(args.results_jsonl)
    patch_eval_lookup = build_patch_eval_lookup(args.results_jsonl)

    totals = {
        "total": 0,
        "with_complexity": 0,
        "with_patch_eval": 0,
    }

    with open(args.output, "w") as out:
        for source_name, source_path in (
            ("cc", args.cc_trajectories),
            ("oh", args.oh_trajectories),
        ):
            counts = merge_source(
                source_name,
                source_path,
                instance_lookup,
                patch_eval_lookup,
                out,
            )
            for key, value in counts.items():
                totals[key] += value

    print(f"Wrote {totals['total']} trajectories to {args.output}")
    print(f"  With complexity:  {totals['with_complexity']}")
    print(f"  With patch eval:  {totals['with_patch_eval']}")


if __name__ == "__main__":
    main()
