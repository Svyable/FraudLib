#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
node --check docs/sensitivity.js
python3 -B observatory/sensitivity.py --write
python3 -B observatory/test_sensitivity.py
python3 -B observatory/economics/build.py
python3 -B observatory/economics/check.py docs/award-timing.json
python3 -B observatory/economics/render.py

# Cross-check the all-field catalog, the fixed reference set and the wider NIH index.
node --check docs/portfolio.js
node scripts/portfolio.cjs
node --test scripts/portfolio.test.cjs

# Build world profiles and reconcile both immutable PubMed releases.
python3 -B observatory/world/build.py
node --check docs/world.js
node --test scripts/world.test.cjs
