#!/usr/bin/env bash
# loadingbg diff/full zips (shared implementation in diff_zip_common.sh).
set -e
exec bash "$(cd "$(dirname "$0")" && pwd)/diff_zip_common.sh" loadingbg
