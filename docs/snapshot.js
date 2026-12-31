// SPDX-License-Identifier: 0BSD
// Render the snapshot page exclusively from docs/snapshot.json.
// No aggregate is hard-coded here or in snapshot.html: if the manifest
// cannot be loaded, the page shows the failure instead of numbers.
'use strict';

function cell(text) {
  const td = document.createElement('td');
  td.textContent = text;
  return td;
}

function row(texts) {
  const tr = document.createElement('tr');
  for (const text of texts) tr.appendChild(cell(text));
  return tr;
}

function fmt(n) {
  return n.toLocaleString('en-US');
}

const MARK_LABELS = {
  both: 'both marks',
  first_only: 'first mark only',
  second_only: 'second mark only',
  neither: 'neither mark',
};

fetch('snapshot.json')
  .then((response) => {
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return response.json();
  })
  .then((manifest) => {
    document.getElementById('src-file').textContent =
      `${manifest.source.repository} · ${manifest.source.file}`;
    document.getElementById('src-commit').textContent = manifest.source.commit;
    document.getElementById('src-sha').textContent = manifest.source.sha256;
    document.getElementById('content-hash').textContent = manifest.content_hash;
    document.getElementById('verif-status').textContent = manifest.verification.status;

    const pairs = document.getElementById('pair-lists');
    for (const entry of manifest.aggregates.pair_lists) {
      pairs.appendChild(row([
        entry.name,
        fmt(entry.strata),
        fmt(entry.numerator_sum),
        fmt(entry.denominator_sum),
        `${entry.rate_fraction} = ${entry.rate_percent}%`,
        `(${fmt(entry.ratio_max.pair[0])}, ${fmt(entry.ratio_max.pair[1])}) · ${entry.ratio_max.theorem}`,
      ]));
    }

    const marks = document.getElementById('marks');
    const partition = manifest.aggregates.marks_partition;
    for (const c of partition.cells) {
      marks.appendChild(row([
        MARK_LABELS[c.key] || c.key,
        fmt(c.count),
        `${fmt(c.count)} / ${fmt(partition.total)} = ${c.percent}%`,
      ]));
    }

    const money = document.getElementById('money');
    for (const entry of manifest.aggregates.money_sums) {
      money.appendChild(row([
        entry.name,
        entry.components.map(fmt).join(' + '),
        fmt(entry.sum),
      ]));
    }
  })
  .catch(() => {
    document.getElementById('load-error').hidden = false;
  });
