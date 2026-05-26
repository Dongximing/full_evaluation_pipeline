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
        description="Merge model patches with SWE-bench instance metadata for patch evaluation."
    )
    parser.add_argument("patches", type=Path, help="JSONL with instance_id, patch, report fields")
    parser.add_argument("instances", type=Path,
                        help="Complexity-filtered SWE-bench JSONL (output of filter_by_complexity.py) "
                             "with repo, base_commit, problem_statement")
    parser.add_argument("--output", "-o", type=Path, required=True, help="Output JSONL path")
    parser.add_argument("--filter-instances", type=Path,
                        help="Only include instance_ids present in this JSONL file")
    args = parser.parse_args()

    instances_by_id = {r["instance_id"]: r for r in load_jsonl(args.instances)}

    filter_ids = None
    if args.filter_instances:
        filter_ids = {r["instance_id"] for r in load_jsonl(args.filter_instances)}

    patches = load_jsonl(args.patches)

    REQUIRED_KEYS = {"instance_id", "patch", "report"}
    for i, record in enumerate(patches):
        missing = REQUIRED_KEYS - record.keys()
        if missing:
            raise ValueError(
                f"Line {i + 1} in {args.patches} missing required keys: {missing}. "
                f"Expected format: {{instance_id, patch, report}}"
            )

    merged = []
    skipped_no_patch = 0
    skipped_no_instance = 0
    skipped_not_in_filter = 0

    for record in patches:
        instance_id = record["instance_id"]

        if not record.get("patch"):
            skipped_no_patch += 1
            continue

        if instance_id not in instances_by_id:
            skipped_no_instance += 1
            continue

        if filter_ids is not None and instance_id not in filter_ids:
            skipped_not_in_filter += 1
            continue

        instance = instances_by_id[instance_id]
        entry = {
            "instance_id": instance_id,
            "repo": instance["repo"],
            "base_commit": instance["base_commit"],
            "patch": record["patch"],
            "problem_statement": instance["problem_statement"],
            "report": record["report"],
        }
        for key in instance:
            if key not in entry:
                entry[key] = instance[key]
        merged.append(entry)

    with open(args.output, "w") as f:
        for record in merged:
            f.write(json.dumps(record) + "\n")

    print(f"Patches input:        {len(patches)}")
    print(f"Merged output:        {len(merged)}")
    print(f"Skipped (no patch):   {skipped_no_patch}")
    print(f"Skipped (no instance):{skipped_no_instance}")
    if filter_ids is not None:
        print(f"Skipped (not in filter): {skipped_not_in_filter}")


if __name__ == "__main__":
    main()
