#!/usr/bin/env bash
# Shared diff/full-zip logic for the loadingbg and gallerypic snapshots.
#
# Usage: bash scripts/diff_zip_common.sh <kind>
#   kind = "loadingbg" or "gallerypic"
#
# Writes:
#   diff_<kind>/              files added or changed this run
#   <kind>_diff.zip           (only when there are diffs)
#   <kind>_full.zip           merged snapshot: last_<kind> + current_<kind>
#   has_diff[_gallerypic].flag  "true"/"false" for the workflow step output
set -e

if [ -z "${1:-}" ]; then
  echo "usage: diff_zip_common.sh <loadingbg|gallerypic>" >&2
  exit 2
fi

KIND="$1"
CURRENT="current_${KIND}"
LAST="last_${KIND}"
DIFF_DIR="diff_${KIND}"
FULL_DIR="full_${KIND}"
FULL_ZIP="${KIND}_full.zip"
DIFF_ZIP="${KIND}_diff.zip"
if [ "$KIND" = "loadingbg" ]; then
  FLAG="has_diff.flag"
else
  FLAG="has_diff_${KIND}.flag"
fi

mkdir -p "$DIFF_DIR"

# 如果 CURRENT 不存在或为空，视为“本次无更新”
if [ ! -d "$CURRENT" ] || [ -z "$(ls -A "$CURRENT" 2>/dev/null)" ]; then
  echo "No $CURRENT found. Treating as no update."
  echo "false" > "$FLAG"

  # 兜底：如果已有 LAST，用它生成 full 包
  if [ -d "$LAST" ]; then
    zip -q -r "$FULL_ZIP" "$LAST"
  else
    echo "No $LAST either, nothing to package."
    if [ "$KIND" = "loadingbg" ]; then
      # loadingbg 历史行为：至少生成一个空 zip 供 Release 上传步骤使用
      touch "$FULL_ZIP"
    fi
  fi

  exit 0
fi

# 有 LAST 才做 diff 比较；首次运行（无 LAST）把所有 current 当成 diff
if [ -d "$LAST" ]; then
  for f in "$CURRENT"/*; do
    name=$(basename "$f")
    if [ ! -f "$LAST/$name" ] || ! cmp -s "$f" "$LAST/$name"; then
      cp "$f" "$DIFF_DIR/"
    fi
  done
else
  cp "$CURRENT"/* "$DIFF_DIR/" || true
fi

# 生成 full 包：合并 LAST + CURRENT（current 覆盖 last）
mkdir -p "$FULL_DIR"
if [ -d "$LAST" ]; then
  cp -r "$LAST"/* "$FULL_DIR/" 2>/dev/null || true
fi
cp -r "$CURRENT"/* "$FULL_DIR/" 2>/dev/null || true
zip -q -r "$FULL_ZIP" "$FULL_DIR"
rm -rf "$FULL_DIR"

if [ "$(ls -A "$DIFF_DIR" 2>/dev/null)" ]; then
  zip -q -r "$DIFF_ZIP" "$DIFF_DIR"
  echo "true" > "$FLAG"
else
  echo "false" > "$FLAG"
fi
