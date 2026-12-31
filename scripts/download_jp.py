#!/usr/bin/env python3
"""Download and extract JP assets with azlassets, including runtime patches.

Environment:
    SYNC_MODE: "cold" forces a full refresh, anything else does an incremental
    download. Defaults to "incremental".
"""
from __future__ import annotations

import os
import pathlib
import shutil
import sys

import azl
import azlassets.classes as cls
import azlassets.updater as updater


def patch_version_type_hash() -> None:
    vt = getattr(cls, "VersionType", None)
    if vt and getattr(vt, "__hash__", None) is None:
        vt.__hash__ = lambda self: hash(str(self))
        print("[patch] Patched VersionType.__hash__")


def patch_directory_deletion() -> None:
    for attr in ("remove_asset", "delete_asset_safe"):
        if hasattr(updater, attr):
            orig = getattr(updater, attr)

            def patched(f, orig):
                def wrapper(assetpath):
                    p = (
                        pathlib.Path(assetpath.full)
                        if hasattr(assetpath, "full")
                        else pathlib.Path(assetpath)
                    )
                    if p.is_dir():
                        shutil.rmtree(p)
                        print(f"[patch] Removed dir: {p}")
                    else:
                        f(assetpath)

                return wrapper

            setattr(updater, attr, patched(orig, orig))
            print(f"[patch] Patched updater.{attr} for directory deletion")
            break


def main() -> int:
    patch_version_type_hash()
    patch_directory_deletion()

    mode = os.environ.get("SYNC_MODE", "incremental")
    if mode == "cold":
        sys.argv = ["azl", "download", "JP", "--force-refresh"]
    else:
        sys.argv = ["azl", "download", "JP"]
    azl.main()
    print("[done] Download complete.")

    sys.argv = ["azl", "extract", "JP"]
    azl.main()
    print("[done] Extract complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
