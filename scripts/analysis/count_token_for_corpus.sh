#!/bin/bash
set -euo pipefail

ROOT_DATA_DIR="${1:?Usage: count_token_for_corpus.sh ROOT_DATA_DIR [CSV_FILE]}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CSV_FILE="${2:-$SCRIPT_DIR/token_counts.csv}"

# Discover decade folders (e.g. 1920-1930) in the data dir
decades=$(ls -d "$ROOT_DATA_DIR"/*/ 2>/dev/null \
    | xargs -n1 basename \
    | grep -E '^[0-9]{4}-[0-9]{4}$' \
    | sort)

for decade in $decades; do
    echo "=== Processing decade: $decade ==="
    python "$SCRIPT_DIR/token_count_analysis.py" \
        --root-data-dir "$ROOT_DATA_DIR" \
        --decade-folders "$decade" \
        --subdir clean_complete \
        --csv-file "$CSV_FILE"
done
