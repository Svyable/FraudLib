// SPDX-License-Identifier: 0BSD
import { readPdf, readLink, ReadError } from './reader.mjs';
const { analyse, parseLink } = globalThis.PaperCheck;
const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };
const plural = (n, one, many = one + 's') => `${n} ${n === 1 ? one : many}`;
let run = 0, report = null;

const EXAMPLE = [{ label: 'Results', text: `Of the people assigned to the new program, 45 of 120 (37.5%) finished every session. In the comparison group, 31 of 118 (29.3%) did. Scores were higher in the program group, t(236) = 2.41, p = .017. The effect did not depend on age, F(2, 232) = 1.12, p = .003. The odds of finishing were higher in the program group (odds ratio 1.68, 95% CI 1.02 to 2.91). Most participants said they would join again (88/120; 73.3%).` }];

function card(r) {
  const quote = el('blockquote', {}, r.before && '… ' + r.before, el('mark', { textContent: r.quote }), r.after && r.after + ' …');
  const box = el('article', { className: 'finding' }, el('p', { className: 'where', textContent: r.label }), el('h3', { textContent: r.title }), quote, el('p', { textContent: r.detail }));
  if (r.crosses) box.append(el('p', { textContent: 'The printed and recalculated values fall on different sides of 0.05.' }));
  if (r.reasons) box.append(el('p', { className: 'why' }, el('strong', { textContent: 'Before you conclude anything: ' }), r.reasons.join(' ')));
  box.dataset.status = r.status;
  return box;
}

function show(doc, name) {
  const a = analyse(doc.sections), out = $('results');
  out.replaceChildren();
  report = { paper: doc.title || name, source: doc.source || '', checked: new Date().toISOString(), tool: 'https://svyable.github.io/FraudLib/paper/', results: a.results.map(({ label, status, title, detail, quote, reasons }) => ({ where: label, status, title, detail, quote, reasons })) };
  const total = a.results.length;
  const head = a.characters < 400 && !total ? 'No readable text was found'
    : !total ? 'Nothing here could be recalculated'
    : a.mismatches ? `${plural(a.mismatches, 'result')} of ${total} ${a.mismatches === 1 ? 'needs' : 'need'} a second look`
    : `${total === 1 ? 'The one result' : `All ${total} results`} we could recalculate ${total === 1 ? 'adds' : 'add'} up`;
  const h = el('h2', { textContent: head, tabIndex: -1 });
  out.append(h);
  if (doc.title || name) out.append(el('p', { className: 'paper', textContent: doc.title || name }));
  if (doc.partial) out.append(el('p', { textContent: doc.partial }));
  if (a.characters < 400 && !total) out.append(el('p', { textContent: 'The PDF may be a scan. Run text recognition on it first, or paste the results section below.' }));
  else if (!total) out.append(el('p', { textContent: 'The paper may print its results in a form this page does not read yet. This says nothing about whether the results are right.' }));
  else out.append(el('p', { textContent: a.mismatches ? 'A mismatch is a question for the authors. It can come from a typing error, rounding or a detail this page missed, and it cannot show intent.' : 'This covers only the results listed here. It does not show that the study is sound.' }));
  const pick = s => a.results.filter(r => r.status === s);
  out.append(...pick('mismatch').map(card));
  if (a.notes) out.append(el('h3', { className: 'group', textContent: `${plural(a.notes, 'result')} with a likely explanation` }), ...pick('note').map(card));
  if (a.matches) {
    const list = el('ul');
    for (const r of pick('match')) list.append(el('li', {}, el('q', { textContent: r.quote }), ` ${r.detail} `, el('span', { className: 'where', textContent: r.label })));
    out.append(el('details', {}, el('summary', { textContent: `${plural(a.matches, 'result')} that ${a.matches === 1 ? 'adds' : 'add'} up` }), list));
  }
  if (total) {
    const save = el('button', { type: 'button', className: 'quiet-button', textContent: 'Save these results' });
    save.onclick = () => { const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' })); el('a', { href: url, download: 'paper-check.json' }).click(); setTimeout(() => URL.revokeObjectURL(url), 1000); };
    out.append(save);
  }
  h.focus({ preventScroll: true });
  h.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
}

async function check(load, name) {
  const mine = ++run, status = $('status');
  $('results').replaceChildren();
  status.className = ''; status.textContent = 'Reading the paper…';
  try {
    const doc = await load((n, of) => { if (mine === run) status.textContent = `Reading page ${n} of ${of}…`; });
    if (mine !== run) return;
    status.textContent = '';
    show(doc, name);
  } catch (e) {
    if (mine !== run) return;
    status.className = 'problem';
    status.textContent = e instanceof ReadError ? e.message : 'Something went wrong while reading this paper. Try the PDF, or paste the results section.';
    if (!(e instanceof ReadError)) console.error(e);
  }
}

function openFile(file) {
  if (!file) return;
  if (file.size > 80e6) { $('status').className = 'problem'; $('status').textContent = 'This file is larger than 80 MB. Try a smaller copy.'; return; }
  check(async p => readPdf(new Uint8Array(await file.arrayBuffer()), p), file.name);
}
$('file').onchange = e => { openFile(e.target.files[0]); e.target.value = ''; };
const drop = $('drop');
for (const t of ['dragenter', 'dragover']) drop.addEventListener(t, e => { e.preventDefault(); drop.classList.add('over'); });
for (const t of ['dragleave', 'drop']) drop.addEventListener(t, e => { e.preventDefault(); drop.classList.remove('over'); });
drop.addEventListener('drop', e => openFile(e.dataTransfer.files[0]));
$('link-form').onsubmit = e => {
  e.preventDefault();
  const link = parseLink($('link').value);
  if (!link) { $('status').className = 'problem'; $('status').textContent = 'Enter a DOI, a PubMed or PMC number, or a link that starts with https://.'; return; }
  check(p => readLink(link, p), link.id);
};
$('text-form').onsubmit = e => { e.preventDefault(); const text = $('text').value; if (text.trim()) check(async () => ({ sections: [{ label: 'Pasted text', text }] }), ''); };
$('example').onclick = () => check(async () => ({ sections: EXAMPLE, title: 'An invented study' }), '');
