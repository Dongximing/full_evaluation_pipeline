#!/usr/bin/env python3
"""Move archive_N directories from an experiment into a separate directory.

Preserves the same internal structure:
  <dest>/output/<stage>/<instance_id>/archive_N/

Usage:
    python extract_archives.py <experiment_dir> <dest_dir> [--dry-run]

Example:
    python extract_archives.py \
        20260408_fi118k_acjv4_asjv11 \
        20260408_fi118k_acjv4_asjv11_archives \
        --dry-run
"""

import argparse
import shutil
from pathlib import Path


def find_archives(experiment_dir: Path) -> list[Path]:
    output_dir = experiment_dir / "output"
    return sorted(output_dir.glob("*/*/archive_*"))


def extract_archives(experiment_dir: Path, dest_dir: Path, *, dry_run: bool = False):
    archives = find_archives(experiment_dir)
    if not archives:
        print("No archive directories found.")
        return

    output_dir = experiment_dir / "output"
    instance_ids = {a.parent.name for a in archives}
    print(f"Found {len(archives)} archive directories across {len(instance_ids)} instances")

    if dry_run:
        for archive in archives[:10]:
            rel = archive.relative_to(experiment_dir)
            print(f"  would move: {rel}")
        if len(archives) > 10:
            print(f"  ... and {len(archives) - 10} more")
        return

    moved = 0
    for archive in archives:
        rel = archive.relative_to(experiment_dir)
        target = dest_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(archive), str(target))
        moved += 1

    print(f"Moved {moved} archive directories to {dest_dir}")

    for instance_dir in output_dir.glob("*/*/"):
        if instance_dir.is_dir() and not any(instance_dir.iterdir()):
            instance_dir.rmdir()


def main():
    parser = argparse.ArgumentParser(description="Extract archive directories from an experiment")
    parser.add_argument("experiment_dir", type=Path)
    parser.add_argument("dest_dir", type=Path)
    parser.add_argument("--dry-run", action="store_true", help="Preview without moving")
    args = parser.parse_args()

    extract_archives(args.experiment_dir, args.dest_dir, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
