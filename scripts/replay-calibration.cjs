// SPDX-License-Identifier: 0BSD
// Usage: node scripts/replay-calibration.cjs <export.json>
"use strict";
const fs = require("node:fs");
const assert = require("node:assert/strict");
const api = require("../docs/calibration/model.js");

function replay(receipt) {
  assert.equal(receipt.format,"FraudLib.calibration.v1");
  assert.ok(["voting","anytime","precision","review"].includes(receipt.mode));
  const expected = api[receipt.mode](receipt.input);
  const plain = JSON.parse(JSON.stringify(expected,(_,v)=>typeof v==="bigint"?v.toString():v));
  assert.deepEqual(receipt.output,plain,"Computed output differs from the saved calculation");
  return plain;
}
if (require.main === module) {
  if (process.argv.length !== 3) throw new Error("Supply one local JSON file.");
  const path = process.argv[2];
  if (fs.statSync(path).size > 2_000_000) throw new Error("Receipt exceeds 2 MB.");
  replay(JSON.parse(fs.readFileSync(path, "utf8")));
  console.log("Inputs reproduce the saved calculation. Source and authorship are unverified.");
}
module.exports = replay;
