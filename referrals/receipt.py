"""Public proof inventory. No mailbox access, identifiers or delivery capability."""
from hashlib import sha256
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MODULE = "observatory/followup/Dispersion.lean"
AUDIT = "observatory/followup/verify.sh"
INPUTS = (MODULE, AUDIT, "lean-toolchain", ".github/workflows/lean.yml", "referrals/receipt.py")
CLOSED = ("high₁", "high₂", "low₁", "low₂", "nested", "thirdArm")


def inventory(root=ROOT):
    files = {name: (root / name).read_bytes() for name in INPUTS}
    source, audit = files[MODULE].decode(), files[AUDIT].decode()
    if "leanchecker --fresh --verbose Dispersion" not in audit.splitlines():
        raise ValueError("missing replay")
    if re.findall(r"^import (.*)$", source, re.M) != ["Init"]:
        raise ValueError("review the dependency boundary")
    digest = sha256(b"FraudLib/replay/v1\0")
    for path, content in files.items():
        digest.update(path.encode() + b"\0" + sha256(content).digest())
    for key in CLOSED:
        name = "FraudLib.Dispersion." + key
        if source.count("\ntheorem " + key + " : ¬ Explains\n") != 1:
            raise ValueError("missing closed example " + name)
        if audit.splitlines().count("#print axioms " + name) != 1:
            raise ValueError("missing exact audit " + name)
    return digest.hexdigest(), ["FraudLib.Dispersion." + key for key in CLOSED]


if __name__ == "__main__":
    revision, = sys.argv[1:]
    if not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("exact revision required")
    digest, names = inventory()
    print("FL-REPLAY-V1", revision, digest, *names)
    print("Conditional arithmetic only. No source authentication or decision about conduct.")
