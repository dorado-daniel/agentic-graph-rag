#!/usr/bin/env bash
set -euo pipefail

INGEST_URL="${INGEST_URL:-http://localhost:8001}"
DOCS_DIR="${1:-$(dirname "$0")/../sample_docs}"

for f in "$DOCS_DIR"/*.md; do
    [ -f "$f" ] || continue
    echo "Ingesting: $f"
    curl -s -X POST "$INGEST_URL/ingest" \
        -H "Content-Type: application/json" \
        -d "{\"path\": \"$(basename "$f")\", \"content\": $(python3 -c "import json,sys; print(json.dumps(open(sys.argv[1]).read()))" "$f")}" \
        | python3 -m json.tool
    echo ""
done

echo "Done."
