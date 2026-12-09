#!/usr/bin/env bash
# Empaqueta las dependencias de Python para Lambda (arm64, Python 3.12) sin necesitar Docker.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/build/layer/python"
rm -rf "$ROOT/build/layer"
mkdir -p "$OUT"
python3 -m pip install \
  --quiet \
  --requirement "$ROOT/backend/requirements.txt" \
  --target "$OUT" \
  --platform manylinux2014_aarch64 \
  --implementation cp \
  --python-version 3.12 \
  --only-binary=:all: \
  --upgrade
find "$OUT" -name "__pycache__" -type d -prune -exec rm -rf {} +
echo "Layer lista en build/layer ($(du -sh "$ROOT/build/layer" | cut -f1))"
