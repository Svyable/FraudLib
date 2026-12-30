#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
node --check docs/identities.js
node observatory/identities/build.cjs
node --test observatory/identities/test.cjs
python3 -B observatory/accountability/build.py
node scripts/accountability.test.cjs
python3 -B observatory/monitor/test_grants.py
python3 -B observatory/monitor/grants.py
node --check docs/monitor.js
node --test scripts/exposure.test.cjs observatory/monitor/test.cjs
node - <<'JS'
const fs=require('node:fs'), z=require('node:zlib')
const db=JSON.parse(z.gunzipSync(fs.readFileSync('docs/network.gz')))
fs.writeFileSync('docs/monitor-seed.gz',z.gzipSync(JSON.stringify([...new Set(db.feeds.rw.rows.map(r=>r[1]))])))
JS
