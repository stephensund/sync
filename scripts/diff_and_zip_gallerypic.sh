#!/usr/bin/env bash
# gallerypic diff/full zips (shared implementation in diff_zip_common.sh).
set -e
exec bash "$(cd "$(dirname "$0")" && pwd)/diff_zip_common.sh" gallerypic
