#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
node --check docs/sensitivity.js
python3 -B observatory/sensitivity.py --write
python3 -B observatory/test_sensitivity.py
python3 -B observatory/economics/build.py
python3 -B observatory/economics/check.py docs/award-timing.json
python3 -B observatory/economics/render.py
