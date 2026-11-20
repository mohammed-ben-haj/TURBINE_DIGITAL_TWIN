#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 scripts_serve_h100_3d.py --port 8765
