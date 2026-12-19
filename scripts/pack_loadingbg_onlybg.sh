#!/usr/bin/env bash
set -euo pipefail

# Build an extra zip containing exactly 13 JP loading backgrounds:
#   login + bg_1 .. bg_12
# plus the unique PNG images embedded inside each AssetBundle (images/).
# For each file, current_loadingbg wins over last_loadingbg, so the
# archive always reflects the newest available snapshot.

OUT_ZIP="loadingbg-onlybg.zip"
STAGE_DIR="loadingbg-onlybg.tmp"
PYTHON_BIN="${PYTHON:-python}"

FILES=(
  login
  bg_1
  bg_2
  bg_3
  bg_4
  bg_5
  bg_6
  bg_7
  bg_8
  bg_9
  bg_10
  bg_11
  bg_12
)

rm -rf "$STAGE_DIR" "$OUT_ZIP"
mkdir -p "$STAGE_DIR"

missing=0
copied=0

for name in "${FILES[@]}"; do
  src=""
  if [ -f "current_loadingbg/$name" ]; then
    src="current_loadingbg/$name"
  elif [ -f "last_loadingbg/$name" ]; then
    src="last_loadingbg/$name"
  fi

  if [ -z "$src" ]; then
    echo "[onlybg] ERROR: missing required file '$name' in current_loadingbg and last_loadingbg" >&2
    missing=1
    continue
  fi

  cp -p "$src" "$STAGE_DIR/$name"
  copied=$((copied + 1))
done

if [ "$missing" -ne 0 ]; then
  echo "[onlybg] ERROR: cannot build $OUT_ZIP; only $copied/13 bundles were found." >&2
  rm -rf "$STAGE_DIR"
  exit 1
fi

if [ "$copied" -ne 13 ]; then
  echo "[onlybg] ERROR: expected 13 bundles, got $copied." >&2
  rm -rf "$STAGE_DIR"
  exit 1
fi

# Extract embedded Texture2D images using azlassets' own extractor.
if ! "$PYTHON_BIN" scripts/extract_loadingbg_images.py "$STAGE_DIR" "$STAGE_DIR/images"; then
  echo "[onlybg] ERROR: embedded image extraction failed" >&2
  rm -rf "$STAGE_DIR"
  exit 1
fi

image_count=$(find "$STAGE_DIR/images" -type f -name '*.png' | wc -l)
if [ "$image_count" -eq 0 ]; then
  echo "[onlybg] ERROR: no PNG images were extracted" >&2
  rm -rf "$STAGE_DIR"
  exit 1
fi

# Keep 13 bundles at archive root and put pictures under images/.
OUT_ZIP_PATH="$(pwd)/$OUT_ZIP"
( cd "$STAGE_DIR" && zip -q -r "$OUT_ZIP_PATH" "${FILES[@]}" images )

# Accumulative archive: add new unique pictures on top of the previous release.
if ! "$PYTHON_BIN" scripts/collect_bgs_png.py "$STAGE_DIR" "BGs-PNG.zip"; then
  echo "[onlybg] ERROR: BGs-PNG accumulation failed" >&2
  rm -rf "$STAGE_DIR"
  exit 1
fi

rm -rf "$STAGE_DIR"

echo "[onlybg] Created $OUT_ZIP with 13 AssetBundles + $image_count PNG images"
unzip -l "$OUT_ZIP"
