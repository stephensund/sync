#!/usr/bin/env python3
"""Extract embedded Texture2D images from the selected loadingbg AssetBundles.

Usage:
    python scripts/extract_loadingbg_images.py <source_dir> <output_dir>

Every regular file directly under `source_dir` is treated as one AssetBundle
(pack_loadingbg_onlybg.sh selects all login* files plus bg_1..bg_12);
subdirectories such as images/ are ignored.
Extracted PNGs are written to `output_dir` with deterministic names:

    <basename>_<width>x<height>.png

For each AssetBundle only one PNG is kept. A 16:9 image is preferred when one
exists; among the candidates the one with the largest pixel area wins, and
SHA-256 breaks ties for deterministic output. If no 16:9 image exists, the
largest image overall is used.

The extraction routine is also imported by collect_bgs_png.py.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import sys
import tempfile
from importlib.resources import as_file, files
from pathlib import Path

from PIL import Image


def is_16_9(width: int, height: int) -> bool:
    """Return True when width:height is exactly 16:9 (integer math, no floats)."""
    return width * 9 == height * 16


def discover_bundles(source: Path) -> list[str]:
    """Return the names of all regular files directly under source (sorted)."""
    return sorted(p.name for p in source.iterdir() if p.is_file())


def ensure_default_config(root: Path) -> None:
    """Give azlassets a self-contained config so extraction does not depend on cwd."""
    config_dir = root / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    target = config_dir / "userconfig.toml"
    if target.exists():
        return
    with as_file(files("azlassets").joinpath("config/userconfig.toml")) as src:
        shutil.copy(src, target)


def extract_highest_res_images(source: Path, output: Path) -> dict[str, Path]:
    """Extract one highest-resolution PNG per AssetBundle.

    Bundles are discovered dynamically from ``source`` (every regular file),
    so newly added login/bg bundles are picked up without code changes.
    Returns a mapping of bundle name to the written PNG path.
    Raises ValueError if source has no bundle files.
    """
    source = Path(source).resolve()
    output = Path(output).resolve()
    names = discover_bundles(source)
    if not names:
        raise ValueError(f"no bundle files found in {source}")
    output.mkdir(parents=True, exist_ok=True)

    original_cwd = Path.cwd()
    written: dict[str, Path] = {}
    root = Path(tempfile.mkdtemp(prefix="onlybg_extract_"))

    try:
        ensure_default_config(root)

        ab_dir = root / "ClientAssets" / "JP" / "AssetBundles" / "loadingbg"
        ab_dir.mkdir(parents=True)
        for name in names:
            shutil.copy2(source / name, ab_dir / name)

        os.chdir(root)

        from azlassets.extractor import extract_from_path

        out_root = root / "ClientExtract" / "JP" / "single_extractions" / "loadingbg"

        for name in names:
            try:
                extract_from_path(str((ab_dir / name).absolute()))
            except Exception as exc:  # one bad bundle must not kill the whole release
                print(f"[onlybg] WARN: extraction failed for {name}: {exc}", file=sys.stderr)
                continue

            candidates: list[Path] = []
            single = out_root / f"{name}.png"
            if single.is_file():
                candidates.append(single)
            multi_dir = out_root / name
            if multi_dir.is_dir():
                candidates.extend(sorted(multi_dir.glob("*.png")))

            if not candidates:
                print(f"[onlybg] WARN: no image found in {name}", file=sys.stderr)
                continue

            # Ranking priority (lower sort key wins):
            #   1. 16:9 aspect ratio preferred (w*9 == h*16, exact integer test)
            #   2. larger pixel area
            #   3. SHA-256 for deterministic ties
            # When no candidate is 16:9, this falls back to the largest image.
            ranked: list[tuple[int, str, Path, int, int]] = []
            for candidate in candidates:
                digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
                with Image.open(candidate) as im:
                    width, height = im.size
                ranked.append((width * height, digest, candidate, width, height))

            ranked.sort(
                key=lambda item: (
                    0 if is_16_9(item[3], item[4]) else 1,  # 16:9 first
                    -item[0],                               # then pixel area
                    item[1],                                # then SHA-256
                )
            )
            _, _, best, width, height = ranked[0]
            target_name = f"{name}_{width}x{height}.png"
            target = output / target_name
            shutil.copy2(best, target)
            written[name] = target
            print(f"[onlybg] image {name}: {target_name} ({width}x{height})")
    finally:
        os.chdir(original_cwd)
        # UnityPy may keep a file handle open on Windows; leftover temp files are harmless.
        shutil.rmtree(root, ignore_errors=True)

    return written


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: extract_loadingbg_images.py <source_dir> <output_dir>", file=sys.stderr)
        return 2

    try:
        written = extract_highest_res_images(Path(sys.argv[1]), Path(sys.argv[2]))
    except ValueError as exc:
        print(f"[onlybg] ERROR: {exc}", file=sys.stderr)
        return 1

    if not written:
        print("[onlybg] ERROR: no images were extracted from the selected AssetBundles", file=sys.stderr)
        return 1

    print(f"[onlybg] extracted {len(written)} highest-resolution PNG images")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
