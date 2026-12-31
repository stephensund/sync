#!/usr/bin/env python3
"""Collect the current loadingbg AssetBundles into current_loadingbg/."""
from pathlib import Path

from collect_common import collect_snapshot

if __name__ == "__main__":
    raise SystemExit(
        collect_snapshot(
            Path("ClientAssets/JP/AssetBundles/loadingbg"),
            Path("current_loadingbg"),
        )
    )
