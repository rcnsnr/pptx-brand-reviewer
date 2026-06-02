#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/5] backend tests"
(
  cd apps/api
  uv run pytest -q
  PYTHONPATH=src uv run python -m compileall -q src tests
)

echo "[2/5] frontend checks"
(
  cd apps/web
  npm run typecheck
  npm run lint
  npm run build
)

echo "[3/5] tracked naming drift audit"
git grep -nEi 'zaigo|private case-study|onrender.com|brand_reviewer_demo_session' -- . && {
  echo 'Unexpected tracked drift found.' >&2
  exit 1
} || true

echo "[4/5] screenshot presence"
for path in docs/screenshots/login.png docs/screenshots/upload.png docs/screenshots/review.png; do
  [[ -f "$path" ]] || {
    echo "Missing screenshot: $path" >&2
    exit 1
  }
done

echo "[5/5] publish docs presence"
for path in README.md docs/PUBLISHING.md docs/REPO_METADATA.md; do
  [[ -f "$path" ]] || {
    echo "Missing publish artifact: $path" >&2
    exit 1
  }
done

echo "Public showcase audit: PASS"
