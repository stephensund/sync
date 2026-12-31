#!/usr/bin/env python3
"""Shared snapshot collection logic for loadingbg / gallerypic.

Both collect_loadingbg.py and collect_gallerypic.py are thin wrappers around
``collect_snapshot``: they copy the files extracted by azlassets this run into
the ``current_*`` directory consumed by the rest of the workflow.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path


def collect_snapshot(source: Path, dest: Path) -> int:
    """Copy all regular files from ``source`` into ``dest`` (clearing ``dest``).

    A missing ``source`` directory simply means "no updates this run" (azlassets
    only creates it when something was extracted in incremental mode), so it is
    reported and treated as success with an empty snapshot.
    """
    dest.mkdir(parents=True, exist_ok=True)

    if not source.exists():
        print(f"[collect] {source} not found (no updates this run)")
        return 0

    for f in dest.iterdir():
        if f.is_file():
            f.unlink()

    count = 0
    for f in source.iterdir():
        if f.is_file():
            shutil.copy2(f, dest / f.name)
            count += 1

    print(f"[collect] Collected {count} files from {source} to {dest}")
    return 0


if __name__ == "__main__":
    # Guard against accidental direct execution; wrappers pass explicit paths.
    print("usage: import collect_snapshot(source, dest) instead", file=sys.stderr)
    raise SystemExit(2)
