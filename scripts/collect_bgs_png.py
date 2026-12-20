#!/usr/bin/env python3
"""Accumulate unique highest-resolution BGs/login PNGs into BGs-PNG.zip.

Usage:
    python scripts/collect_bgs_png.py <source_dir> <output_zip> [release_tag]

The existing BGs-PNG.zip is fetched from the GitHub Release (default tag
``jp-loadingbg-latest``), new images are added, and the archive is rewritten.

Each image is named:

    <basename>_<width>x<height>_<sha256[:10]>.png

The content hash in the filename is what makes accumulation safe: when a new
game version replaces a login/bg bundle, the new picture gets a new filename
instead of overwriting the old one. Identical pictures already have the same
hash name and are skipped. Bundles are discovered dynamically from source_dir,
so newly added login* art is collected automatically.

For local verification only, set BGS_PNG_EXISTING_ZIP to a local archive to
use instead of downloading from the Release.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from extract_loadingbg_images import extract_highest_res_images

DEFAULT_TAG = "jp-loadingbg-latest"
ASSET_NAME = "BGs-PNG.zip"


def download_existing_zip(tag: str, dest: Path) -> bool:
    """Download the current archive. Return False when it does not exist yet."""
    repo = os.environ.get("GITHUB_REPOSITORY", "stephensund/sync")
    url = f"https://github.com/{repo}/releases/download/{tag}/{ASSET_NAME}"
    try:
        with urllib.request.urlopen(url, timeout=120) as response, dest.open("wb") as out:
            shutil.copyfileobj(response, out)
        return True
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return False
        raise
    except urllib.error.URLError as exc:
        raise RuntimeError(f"failed to download existing {ASSET_NAME}: {exc}") from exc


def main() -> int:
    if len(sys.argv) not in (3, 4):
        print("usage: collect_bgs_png.py <source_dir> <output_zip> [release_tag]", file=sys.stderr)
        return 2

    source = Path(sys.argv[1]).resolve()
    output_zip = Path(sys.argv[2]).resolve()
    tag = sys.argv[3] if len(sys.argv) == 4 else DEFAULT_TAG

    tmp = Path(tempfile.mkdtemp(prefix="bgs_png_"))
    try:
        accum = tmp / "accum"
        accum.mkdir()

        local_existing = os.environ.get("BGS_PNG_EXISTING_ZIP")
        old_zip: Path | None
        if local_existing and Path(local_existing).is_file():
            old_zip = Path(local_existing)
            print(f"[bgs-png] using local existing archive: {old_zip}")
        else:
            candidate = tmp / "existing.zip"
            if download_existing_zip(tag, candidate):
                old_zip = candidate
                print("[bgs-png] loaded existing archive from Release")
            else:
                old_zip = None
                print("[bgs-png] no existing archive found; starting fresh")

        if old_zip is not None:
            with zipfile.ZipFile(old_zip) as archive:
                archive.extractall(accum)
            print(f"[bgs-png] existing images: {len(list(accum.glob('*.png')))}")

        written = extract_highest_res_images(source, tmp / "new")
        if not written:
            print("[bgs-png] ERROR: no new images were extracted", file=sys.stderr)
            return 1

        added = 0
        for _bundle_name, path in written.items():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()[:10]
            target = accum / f"{path.stem}_{digest}.png"
            if target.exists():
                continue
            shutil.copy2(path, target)
            added += 1
            print(f"[bgs-png] added {target.name}")

        total = len(list(accum.glob("*.png")))
        output_zip.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output_zip, "w", zipfile.ZIP_DEFLATED) as archive:
            for image in sorted(accum.glob("*.png")):
                archive.write(image, image.name)

        print(f"[bgs-png] wrote {output_zip.name}: {total} images total, {added} added")
    except Exception as exc:
        print(f"[bgs-png] ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
