"""One-off cleanup for the Markdown paper collection on disk.

`list_markdown_papers` already hides duplicates, so this script is optional
housekeeping: it moves the losing variants out of the collection so the files on
disk match what the API serves. Nothing is deleted - duplicates are moved into a
quarantine directory, keeping the collection auditable per the project rules.

    uv run python -m app.scripts.dedupe_markdown_papers            # dry run
    uv run python -m app.scripts.dedupe_markdown_papers --apply
"""

import argparse
import shutil
from pathlib import Path

from app.core.config import settings
from app.services.second_brain.markdown_papers import deduplicate, scan_markdown_paper

DEFAULT_QUARANTINE = Path("storage/second-brain/duplicate-paper-md")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="move duplicates instead of only reporting them")
    parser.add_argument("--quarantine", type=Path, default=DEFAULT_QUARANTINE)
    args = parser.parse_args()

    root = settings.second_brain_paper_md_dir.resolve()
    scanned = [scan_markdown_paper(root, path) for path in root.rglob("*.md") if path.is_file()]
    groups = deduplicate(scanned)
    duplicates = [(keep, dropped) for keep, dropped in groups if dropped]

    for keep, dropped in duplicates:
        print(f"keep {keep.relative_path}")
        for duplicate in dropped:
            print(f"  duplicate {duplicate.relative_path}")
            if args.apply:
                destination = args.quarantine.resolve() / duplicate.relative_path
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(root / duplicate.relative_path, destination)

    dropped_count = sum(len(dropped) for _, dropped in duplicates)
    action = "moved" if args.apply else "would move"
    print(f"\n{len(scanned)} files, {len(groups)} distinct papers, {action} {dropped_count} duplicates")
    if not args.apply:
        print("re-run with --apply to move them to " + str(args.quarantine))


if __name__ == "__main__":
    main()
