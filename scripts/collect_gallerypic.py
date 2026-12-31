#!/usr/bin/env python3
"""Collect the current gallerypic AssetBundles into current_gallerypic/."""
from pathlib import Path

from collect_common import collect_snapshot

if __name__ == "__main__":
    raise SystemExit(
        collect_snapshot(
            Path("ClientAssets/JP/AssetBundles/gallerypic"),
            Path("current_gallerypic"),
        )
    )
