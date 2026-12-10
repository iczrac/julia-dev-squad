#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v sag >/dev/null 2>&1; then
  echo "sag not found in PATH; skip index build (optional). Install: https://github.com/Zleap-AI/SAG-Wiki" >&2
  exit 0
fi

sag add skill-library
sag check
echo "SAG index rebuilt for skill-library"
