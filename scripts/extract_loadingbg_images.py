#!/usr/bin/env python3
"""Extract embedded Texture2D images from the 13 selected loadingbg AssetBundles.

Usage:
    python scripts/extract_loadingbg_images.py <source_dir> <output_dir>

`source_dir` must contain the 13 AssetBundle files (login, bg_1..bg_12).
Extracted PNGs are written to `output_dir` with deterministic names:

    <basename>_<width>x<height>.png

Images with identical SHA-256 inside the same AssetBundle are deduplicated,
so the zip will not carry byte-for-byte copies of the same picture.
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

NAMES = ["login"] + [f"bg_{i}" for i in range(1, 13)]


def ensure_default_config(root: Path) -> None:
    """Give azlassets a self-contained config so extraction does not depend on cwd."""
    config_dir = root / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    target = config_dir / "userconfig.toml"
    if target.exists():
        return
    with as_file(files("azlassets").joinpath("config/userconfig.toml")) as src:
        shutil.copy(src, target)


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: extract_loadingbg_images.py <source_dir> <output_dir>", file=sys.stderr)
        return 2

    source = Path(sys.argv[1]).resolve()
    output = Path(sys.argv[2]).resolve()
    output.mkdir(parents=True, exist_ok=True)

    missing = [name for name in NAMES if not (source / name).is_file()]
    if missing:
        print(f"[onlybg] ERROR: source missing: {', '.join(missing)}", file=sys.stderr)
        return 1

    original_cwd = Path.cwd()
    total_written = 0
    root = Path(tempfile.mkdtemp(prefix="onlybg_extract_"))

    try:
        ensure_default_config(root)

        ab_dir = root / "ClientAssets" / "JP" / "AssetBundles" / "loadingbg"
        ab_dir.mkdir(parents=True)
        for name in NAMES:
            shutil.copy2(source / name, ab_dir / name)

        os.chdir(root)

        from azlassets.extractor import extract_from_path

        out_root = root / "ClientExtract" / "JP" / "single_extractions" / "loadingbg"

        for name in NAMES:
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

            seen_hashes: set[str] = set()
            used_names: set[str] = set()

            for candidate in candidates:
                digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
                if digest in seen_hashes:
                    continue
                seen_hashes.add(digest)

                with Image.open(candidate) as im:
                    width, height = im.size

                base = f"{name}_{width}x{height}"
                target_name = base + ".png"
                suffix = 2
                while target_name in used_names:
                    target_name = f"{base}_{suffix}.png"
                    suffix += 1
                used_names.add(target_name)

                shutil.copy2(candidate, output / target_name)
                total_written += 1
                print(f"[onlybg] image {name}: {target_name} ({width}x{height})")
    finally:
        os.chdir(original_cwd)
        # UnityPy may keep a file handle open on Windows; leftover temp files are harmless.
        shutil.rmtree(root, ignore_errors=True)

    if total_written == 0:
        print("[onlybg] ERROR: no images were extracted from the 13 AssetBundles", file=sys.stderr)
        return 1

    print(f"[onlybg] extracted {total_written} unique PNG images -> {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
