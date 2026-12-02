#!/usr/bin/env bash
set -euo pipefail

# Build an extra zip containing exactly 13 JP loading backgrounds:
#   login + bg_1 .. bg_12
# For each file, current_loadingbg wins over last_loadingbg, so the
# archive always reflects the newest available snapshot.

OUT_ZIP="loadingbg-onlybg.zip"
STAGE_DIR="loadingbg-onlybg.tmp"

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
zip_inputs=()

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
  zip_inputs+=("$STAGE_DIR/$name")
done

if [ "$missing" -ne 0 ]; then
  echo "[onlybg] ERROR: cannot build $OUT_ZIP; only ${#zip_inputs[@]}/13 files were found." >&2
  rm -rf "$STAGE_DIR"
  exit 1
fi

if [ "${#zip_inputs[@]}" -ne 13 ]; then
  echo "[onlybg] ERROR: expected 13 files, got ${#zip_inputs[@]}." >&2
  rm -rf "$STAGE_DIR"
  exit 1
fi

# -j stores basenames only, so the archive root has exactly these 13 files.
zip -q -j "$OUT_ZIP" "${zip_inputs[@]}"
rm -rf "$STAGE_DIR"

echo "[onlybg] Created $OUT_ZIP with ${#zip_inputs[@]} files: ${FILES[*]}"
unzip -l "$OUT_ZIP"
