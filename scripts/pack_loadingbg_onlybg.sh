#!/usr/bin/env bash
set -euo pipefail

# Build two extra zips from JP loading backgrounds:
#   - loadingbg-onlybg.zip: the selected AssetBundles + the highest-resolution
#     Texture2D image embedded in each one (images/).
#   - BGs-PNG.zip: accumulated unique highest-resolution PNGs across versions.
#
# Bundle selection (mirrors what the user cares about):
#   - ALL files whose name starts with "login" (login, login_0101, login_261216,
#     loginbg_1031, login_doa/newyear/qiye/ryza, ...) -- discovered dynamically
#     from current_loadingbg / last_loadingbg so new login art is picked up
#     automatically without script changes.
#   - bg_1 .. bg_12 (fixed set, unchanged from before).
#
# For each selected file, current_loadingbg wins over last_loadingbg, so the
# archive always reflects the newest available snapshot. If a bundle is absent
# from both directories it is simply skipped (it may have been removed upstream).

OUT_ZIP="loadingbg-onlybg.zip"
STAGE_DIR="loadingbg-onlybg.tmp"
PYTHON_BIN="${PYTHON:-python}"

# --- select bundle names -----------------------------------------------------
declare -a NAMES=()
declare -A SEEN=()

add_name() {
  local n="$1"
  if [ -z "${SEEN[$n]+x}" ]; then
    SEEN[$n]=1
    NAMES+=("$n")
  fi
}

# 1) dynamic: every login* file from either snapshot
for dir in current_loadingbg last_loadingbg; do
  if [ -d "$dir" ]; then
    while IFS= read -r -d '' f; do
      add_name "$(basename "$f")"
    done < <(find "$dir" -maxdepth 1 -type f -name 'login*' -print0 2>/dev/null)
  fi
done

# 2) fixed: bg_1 .. bg_12
for i in $(seq 1 12); do
  add_name "bg_$i"
done

# deterministic order: login* first (sorted), then bg_1..bg_12
mapfile -t NAMES < <(printf '%s\n' "${NAMES[@]}" | LC_ALL=C sort -t_ -k1,1 -k2,2n)

if [ "${#NAMES[@]}" -eq 0 ]; then
  echo "[onlybg] ERROR: no bundles found in current_loadingbg/last_loadingbg" >&2
  exit 1
fi

rm -rf "$STAGE_DIR" "$OUT_ZIP"
mkdir -p "$STAGE_DIR"

copied=0
for name in "${NAMES[@]}"; do
  src=""
  if [ -f "current_loadingbg/$name" ]; then
    src="current_loadingbg/$name"
  elif [ -f "last_loadingbg/$name" ]; then
    src="last_loadingbg/$name"
  fi

  if [ -z "$src" ]; then
    echo "[onlybg] WARN: '$name' not found in current_loadingbg or last_loadingbg, skipping" >&2
    continue
  fi

  cp -p "$src" "$STAGE_DIR/$name"
  copied=$((copied + 1))
done

if [ "$copied" -eq 0 ]; then
  echo "[onlybg] ERROR: no bundles could be staged" >&2
  rm -rf "$STAGE_DIR"
  exit 1
fi

# Extract embedded Texture2D images using azlassets' own extractor.
# The extractor scans STAGE_DIR dynamically, so it matches whatever was staged.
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

# Keep selected bundles at archive root and put pictures under images/.
# Re-scan STAGE_DIR so the zip contains exactly the files that were staged.
mapfile -t STAGED < <(find "$STAGE_DIR" -maxdepth 1 -type f -printf '%f\n' | LC_ALL=C sort)
OUT_ZIP_PATH="$(pwd)/$OUT_ZIP"
( cd "$STAGE_DIR" && zip -q -r "$OUT_ZIP_PATH" "${STAGED[@]}" images )

# Accumulative archive: add new unique pictures on top of the previous release.
if ! "$PYTHON_BIN" scripts/collect_bgs_png.py "$STAGE_DIR" "BGs-PNG.zip"; then
  echo "[onlybg] ERROR: BGs-PNG accumulation failed" >&2
  rm -rf "$STAGE_DIR"
  exit 1
fi

rm -rf "$STAGE_DIR"

echo "[onlybg] Created $OUT_ZIP with $copied AssetBundles + $image_count PNG images"
unzip -l "$OUT_ZIP"
