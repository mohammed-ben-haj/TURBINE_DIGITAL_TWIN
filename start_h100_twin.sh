#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 serve_h100_3d.py --port 8765
