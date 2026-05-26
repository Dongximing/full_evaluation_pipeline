#!/usr/bin/env python3
import argparse
import json
from pathlib import Path


def load_jsonl(path: Path) -> list[dict]:
    records = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def main():
    parser = argparse.ArgumentParser(
        description="Merge two sets of model patches with instance metadata for pairwise preference evaluation."
    )
    parser.add_argument("baseline_patches", type=Path,
                        help="JSONL with instance_id, patch, report fields (baseline model)")
    parser.add_argument("candidate_patches", type=Path,
                        help="JSONL with instance_id, patch, report fields (candidate model)")
    parser.add_argument("instances", type=Path,
                        help="Complexity-filtered SWE-bench JSONL (output of filter_by_complexity.py) "
                             "with repo, base_commit, problem_statement")
    parser.add_argument("--output", "-o", type=Path, required=True, help="Output JSONL path")
    parser.add_argument("--baseline-label", default="baseline",
                        help="Label for the baseline model (default: baseline)")
    parser.add_argument("--candidate-label", default="candidate",
                        help="Label for the candidate model (default: candidate)")
    parser.add_argument("--filter-instances", type=Path,
                        help="Only include instance_ids present in this JSONL file")
    args = parser.parse_args()

    instances_by_id = {r["instance_id"]: r for r in load_jsonl(args.instances)}
    baseline_by_id = {r["instance_id"]: r for r in load_jsonl(args.baseline_patches)}
    candidate_by_id = {r["instance_id"]: r for r in load_jsonl(args.candidate_patches)}

    filter_ids = None
    if args.filter_instances:
        filter_ids = {r["instance_id"] for r in load_jsonl(args.filter_instances)}

    all_ids = set(baseline_by_id) & set(candidate_by_id) & set(instances_by_id)

    merged = []
    skipped_no_baseline_patch = 0
    skipped_no_candidate_patch = 0
    skipped_not_in_filter = 0

    for instance_id in sorted(all_ids):
        baseline = baseline_by_id[instance_id]
        candidate = candidate_by_id[instance_id]

        if not baseline.get("patch"):
            skipped_no_baseline_patch += 1
            continue

        if not candidate.get("patch"):
            skipped_no_candidate_patch += 1
            continue

        if filter_ids is not None and instance_id not in filter_ids:
            skipped_not_in_filter += 1
            continue

        instance = instances_by_id[instance_id]
        entry = {
            "instance_id": instance_id,
            "repo": instance["repo"],
            "base_commit": instance["base_commit"],
            "problem_statement": instance["problem_statement"],
            "patch_a": baseline["patch"],
            "patch_b": candidate["patch"],
            "report_a": baseline["report"],
            "report_b": candidate["report"],
            "model_a": args.baseline_label,
            "model_b": args.candidate_label,
        }
        merged.append(entry)

    with open(args.output, "w") as f:
        for record in merged:
            f.write(json.dumps(record) + "\n")

    print(f"Baseline patches:           {len(baseline_by_id)}")
    print(f"Candidate patches:          {len(candidate_by_id)}")
    print(f"Instances:                  {len(instances_by_id)}")
    print(f"Common instance IDs:        {len(all_ids)}")
    print(f"Merged output:              {len(merged)}")
    print(f"Skipped (no baseline patch):{skipped_no_baseline_patch}")
    print(f"Skipped (no candidate patch):{skipped_no_candidate_patch}")
    if filter_ids is not None:
        print(f"Skipped (not in filter):    {skipped_not_in_filter}")


if __name__ == "__main__":
    main()
