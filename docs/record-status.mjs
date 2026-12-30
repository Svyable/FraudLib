// SPDX-License-Identifier: 0BSD
// Source-observation resolver, matching FraudLib.EditorialStatus. No network calls.
export const statuses = Object.freeze([
  "correction", "retraction", "concern", "removal", "reinstatement", "noAssertion", "other"
]);
const nonempty = x => typeof x === "string" && x.trim().length > 0;
function validateKey(key) {
  if (!key || !nonempty(key.source) || !nonempty(key.recordId))
    throw new TypeError("Each key requires a nonempty source and source-record ID.");
}
function validateObservation(o) {
  validateKey(o);
  if (!Number.isSafeInteger(o.ordinal) || o.ordinal < 0)
    throw new TypeError("Observation ordinal must be a nonnegative safe integer.");
  if (typeof o.digest !== "string" || !/^[a-f0-9]{64}$/.test(o.digest))
    throw new TypeError("Digest must be a 64-character lowercase SHA-256 hex string.");
  if (!statuses.includes(o.status))
    throw new TypeError("Use a supported assertion tag, or explicitly use other.");
}
const sameKey = (a,b) => a.source === b.source && a.recordId === b.recordId;

/** Resolve only one source-record key; preserve all matching input rows.
 * Ordinals must be assigned by a trusted ingestion ledger, not editable dates.
 * This client validates digest syntax, not the digest's actual archived content.
 */
export function resolveStatus(observations, key) {
  validateKey(key);
  if (!Array.isArray(observations)) throw new TypeError("History must be an array.");
  observations.forEach(validateObservation);
  const history = observations.filter(o => sameKey(o,key)).map(o => ({
    source:o.source, recordId:o.recordId, ordinal:o.ordinal, digest:o.digest, status:o.status
  }));
  if (history.length === 0)
    return {kind:"unknown", ordinal:null, statuses:[], current:[], history:[]};
  let ordinal = 0;
  for (const o of history) if (o.ordinal > ordinal) ordinal = o.ordinal;
  const current = history.filter(o => o.ordinal === ordinal);
  const present = statuses.filter(s => current.some(o => o.status === s));
  return {kind:present.length === 1 ? "single" : "conflict", ordinal,
    statuses:present, current, history};
}
