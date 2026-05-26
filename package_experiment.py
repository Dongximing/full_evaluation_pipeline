#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

import yaml


STAGE_DIRS = {
    "complexity": "architecture_complexity_judge",
    "rubric": "architecture_rubric_generator",
    "patch_eval": "architecture_patch_evaluator",
    "pairwise": "architecture_pairwise_judge",
}


def read_text_or_none(path: Path):
    if path.exists():
        return path.read_text()
    return None


def read_yaml_or_none(path: Path):
    if path.exists():
        return yaml.safe_load(path.read_text())
    return None


def read_json_or_none(path: Path):
    if path.exists():
        return json.loads(path.read_text())
    return None


def find_base_id(instance_id: str, complexity_dir: Path) -> str:
    if (complexity_dir / instance_id).is_dir():
        return instance_id
    parts = instance_id.rsplit("__", 1)
    if len(parts) == 2 and (complexity_dir / parts[0]).is_dir():
        return parts[0]
    return instance_id


def package_instance(instance_id: str, base_id: str, output_dir: Path) -> dict:
    complexity_dir = output_dir / STAGE_DIRS["complexity"] / base_id
    rubric_dir = output_dir / STAGE_DIRS["rubric"] / base_id
    patch_eval_dir = output_dir / STAGE_DIRS["patch_eval"] / instance_id

    instance_json = read_json_or_none(complexity_dir / "instance.json")
    if instance_json is None:
        instance_json = read_json_or_none(rubric_dir / "instance.json")
    if instance_json is None:
        instance_json = read_json_or_none(patch_eval_dir / "instance.json")

    record = {
        "instance_id": instance_id,
        "base_id": base_id if base_id != instance_id else None,
        "repo": instance_json["repo"] if instance_json else None,
        "base_commit": instance_json["base_commit"] if instance_json else None,
        "problem_statement": read_text_or_none(complexity_dir / "problem_statement.txt"),
        "gold_patch": read_text_or_none(complexity_dir / "patch.diff"),
    }

    complexity_yaml = read_yaml_or_none(complexity_dir / "arch_understanding_complexity.yaml")
    record["complexity_yaml"] = complexity_yaml
    record["complexity_verdict"] = complexity_yaml["final_verdict"]["label"] if complexity_yaml else None

    if rubric_dir.is_dir():
        record["rubric_yaml"] = read_yaml_or_none(rubric_dir / "rubric.yaml")
    else:
        record["rubric_yaml"] = None

    if patch_eval_dir.is_dir():
        record["model_patch"] = read_text_or_none(patch_eval_dir / "patch.diff")
        record["report"] = read_json_or_none(patch_eval_dir / "report.json")
        evaluation_yaml = read_yaml_or_none(patch_eval_dir / "evaluation-patch.yaml")
        record["evaluation_yaml"] = evaluation_yaml
        record["evaluation_verdict"] = evaluation_yaml.get("verdict", {}).get("classification") if evaluation_yaml else None
    else:
        record["model_patch"] = None
        record["report"] = None
        record["evaluation_yaml"] = None
        record["evaluation_verdict"] = None

    pairwise_dir = output_dir / STAGE_DIRS["pairwise"] / instance_id
    if pairwise_dir.is_dir():
        preference_yaml = read_yaml_or_none(pairwise_dir / "preference.yaml")
        record["preference_yaml"] = preference_yaml
        record["preference_verdict"] = preference_yaml.get("verdict", {}).get("preference") if preference_yaml else None
        record["preference_strength"] = preference_yaml.get("verdict", {}).get("strength") if preference_yaml else None
        record["assignment"] = read_json_or_none(pairwise_dir / "assignment.json")
    else:
        record["preference_yaml"] = None
        record["preference_verdict"] = None
        record["preference_strength"] = None
        record["assignment"] = None

    return record


def main():
    parser = argparse.ArgumentParser(
        description="Package an experiment's output directory into a single JSONL file."
    )
    parser.add_argument("output_dir", type=Path, help="Experiment output directory (contains architecture_complexity_judge/, etc.)")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output JSONL path")
    args = parser.parse_args()

    complexity_dir = args.output_dir / STAGE_DIRS["complexity"]
    patch_eval_dir = args.output_dir / STAGE_DIRS["patch_eval"]
    pairwise_dir = args.output_dir / STAGE_DIRS["pairwise"]

    instance_ids = set()
    for stage_dir in [complexity_dir, patch_eval_dir, pairwise_dir]:
        if stage_dir.is_dir():
            instance_ids.update(
                d.name for d in stage_dir.iterdir()
                if d.is_dir() and not d.name.startswith("archive_")
            )

    records = []
    for instance_id in sorted(instance_ids):
        base_id = find_base_id(instance_id, complexity_dir)
        records.append(package_instance(instance_id, base_id, args.output_dir))

    with open(args.output, "w") as f:
        for record in records:
            f.write(json.dumps(record) + "\n")

    has_rubric = sum(1 for r in records if r["rubric_yaml"] is not None)
    has_eval = sum(1 for r in records if r["evaluation_yaml"] is not None)
    has_pairwise = sum(1 for r in records if r["preference_yaml"] is not None)

    print(f"Packaged {len(records)} instances")
    print(f"  With complexity:  {sum(1 for r in records if r['complexity_yaml'] is not None)}")
    print(f"  With rubric:      {has_rubric}")
    print(f"  With evaluation:  {has_eval}")
    print(f"  With pairwise:    {has_pairwise}")


if __name__ == "__main__":
    main()
