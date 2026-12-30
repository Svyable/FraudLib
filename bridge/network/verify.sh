#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
lib="${LIBLIB_ROOT:-../../../LibLib}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
export LEAN_PATH="$tmp"
mkdir -p "$tmp/LibLib"
lean --version
sha256sum "$lib/LibLib/Registry.lean" Funding.lean Journals.lean Audit.lean
args=(-DautoImplicit=false -DwarningAsError=true)
lean "${args[@]}" -R "$lib" -o "$tmp/LibLib/Registry.olean" "$lib/LibLib/Registry.lean"
lean "${args[@]}" -o "$tmp/Funding.olean" Funding.lean
lean "${args[@]}" -o "$tmp/Journals.olean" Journals.lean
lean "${args[@]}" Audit.lean | tee "$tmp/out"
python3 - "$tmp/out" <<'PY'
import sys,re,pathlib
log=pathlib.Path(sys.argv[1]).read_text()
names=re.findall(r'^#print axioms (\S+)$',pathlib.Path('Audit.lean').read_text(),re.M)
assert len(set(names))==len(names)==24
for n in names:
    found=re.search("'"+re.escape(n)+r"' depends on axioms: \[([^\]]*)\]",log)
    if found:
        assert {a.strip() for a in found[1].split(',')}<={'propext','Classical.choice','Quot.sound'}
    else:assert "'"+n+"' does not depend on any axioms" in log,n
print('24 exact axioms checks passed')
PY
leanchecker --verbose Funding
leanchecker --verbose Journals
leanchecker --fresh --verbose Journals
