#!/usr/bin/env python3
import argparse
import re
import shutil
from pathlib import Path

REQUIRED_FILES = ["rubric.yaml", "evaluation-output-patch.txt", "evaluation-patch.yaml"]


def next_archive_index(instance_dir):
    existing = [
        int(m.group(1))
        for d in instance_dir.iterdir()
        if d.is_dir() and (m := re.fullmatch(r"archive_(\d+)", d.name))
    ]
    return max(existing, default=-1) + 1


def archive_instance(instance_dir):
    archive_dir = instance_dir / f"archive_{next_archive_index(instance_dir)}"
    archive_dir.mkdir()
    for item in sorted(instance_dir.iterdir()):
        if item == archive_dir or re.fullmatch(r"archive_\d+", item.name):
            continue
        if item.name == "repo":
            shutil.rmtree(item)
            continue
        shutil.move(str(item), str(archive_dir / item.name))
    return archive_dir.name


def main():
    parser = argparse.ArgumentParser(
        description="Archive incomplete instance runs from a patch evaluator output."
    )
    parser.add_argument("instances_dir", type=Path, help="Path to the architecture_patch_evaluator instances directory")
    parser.add_argument("--dry-run", action="store_true", help="Print what would be archived without archiving")
    args = parser.parse_args()

    if not args.instances_dir.is_dir():
        raise SystemExit(f"Not found: {args.instances_dir}")

    archived = 0
    for instance_dir in sorted(args.instances_dir.iterdir()):
        if not instance_dir.is_dir():
            continue
        missing = [f for f in REQUIRED_FILES if not (instance_dir / f).exists()]
        if missing:
            if args.dry_run:
                idx = next_archive_index(instance_dir)
                print(f"Would archive: {instance_dir.name} -> archive_{idx}  (missing: {', '.join(missing)})")
            else:
                name = archive_instance(instance_dir)
                print(f"Archived: {instance_dir.name} -> {name}  (missing: {', '.join(missing)})")
            archived += 1

    print(f"\n{'Would archive' if args.dry_run else 'Archived'} {archived} incomplete instance(s)")


if __name__ == "__main__":
    main()
