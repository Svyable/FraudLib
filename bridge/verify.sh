#!/usr/bin/env bash
# Run from any directory. Only the sibling checkout and Lean 4.36.0 are needed.
set -euo pipefail
cd "$(dirname "$0")"
library="${LIBLIB_ROOT:-../../LibLib}"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
export LEAN_PATH="$work"
mkdir -p "$work/LibLib" "$work/FraudLib"

lean --version | tee "$work/version"
grep -Fq 'version 4.36.0,' "$work/version"
python3 - "$library" <<'PY'
import hashlib, pathlib, sys
# Source bytes are pinned, including when using git archives without .git metadata.
pins = {
    pathlib.Path(sys.argv[1]) / "LibLib/Registry.lean":
        "bef4e80b8fecf1455c0df719086c061b8a0872a09f798d8f0ad2ff9974ca10ce",
    pathlib.Path("../FraudLib/CountConsistency.lean"):
        "ea6227c7220a443288f8a76563be8252172d8f7cf4ec6b8d619c0b628ab5943f",
    pathlib.Path("../FraudLib/IntentBoundary.lean"):
        "36283ceb00c20fbe06496958f161c3218b61a7d961f956c8aa878661f1d4c452",
}
for path, expected in pins.items():
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Dependency changed: {path}")
for path in [*pins, *sorted(pathlib.Path(".").glob("*.lean"))]:
    print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)
PY

args=(-DautoImplicit=false -DwarningAsError=true)
compile_module() {
  lean "${args[@]}" -R "$1" -o "$work/$2.olean" "$1/$2.lean"
}
compile_module "$library" LibLib/Registry
compile_module .. FraudLib/CountConsistency
compile_module .. FraudLib/IntentBoundary
compile_module . FindingLedger
compile_module . SharedCoverage
lean "${args[@]}" Audit.lean | tee "$work/audit"
python3 - "$work/audit" <<'PY'
import pathlib, re, sys
text = pathlib.Path(sys.argv[1]).read_text()
expected = re.findall(r'^#print axioms (\S+)$', pathlib.Path("Audit.lean").read_text(), re.M)
if len(set(expected)) != 32 or len(expected) != 32:
    raise SystemExit("Wrong audit list")
for name in expected:
    match = re.search("'" + re.escape(name) + r"' depends on axioms: \[([^\]]*)\]", text)
    if match:
        extra = {a.strip() for a in match[1].split(",")} - {"propext", "Classical.choice", "Quot.sound"}
        if extra:
            raise SystemExit(f"Unexpected axioms for {name}: {extra}")
    elif f"'{name}' does not depend on any axioms" not in text:
        raise SystemExit(f"Missing audit for {name}")
print(f"{len(expected)} named declarations passed the axiom audit")
PY

# Check each module separately, then the whole import closure from a fresh environment.
leanchecker --verbose FindingLedger
leanchecker --verbose SharedCoverage
leanchecker --fresh --verbose SharedCoverage
echo "Both target replays and fresh transitive replay passed."
