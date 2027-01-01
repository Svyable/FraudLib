// SPDX-License-Identifier: 0BSD
// Turn a PDF or an open-access article into plain text sections.
const API = 'https://www.ebi.ac.uk/europepmc/webservices/rest/';
const PAGE_LIMIT = 500;
export class ReadError extends Error {}

/** Read a PDF on this device. Large gaps become cell separators. */
export async function readPdf(data, progress = () => {}) {
  const pdfjs = await import('../vendor/pdfjs/pdf.min.mjs');
  pdfjs.GlobalWorkerOptions.workerSrc = new URL('../vendor/pdfjs/pdf.worker.min.mjs', import.meta.url).href;
  let doc;
  try { doc = await pdfjs.getDocument({ data, isEvalSupported: false, disableFontFace: true, verbosity: 0 }).promise; }
  catch (e) {
    throw new ReadError(e?.name === 'PasswordException' ? 'This PDF is locked with a password. Save an unlocked copy and try again.' : 'This file could not be read as a PDF.');
  }
  const sections = [], pages = Math.min(doc.numPages, PAGE_LIMIT);
  for (let n = 1; n <= pages; n++) {
    progress(n, pages);
    const page = await doc.getPage(n);
    const { items } = await page.getTextContent();
    let text = '', last = null;
    for (const item of items) {
      if (!item.str) { if (item.hasEOL) text += ' '; continue; }
      const size = Math.hypot(item.transform[2], item.transform[3]) || item.height || 10;
      const [x, y] = [item.transform[4], item.transform[5]];
      if (last) {
        const sameLine = Math.abs(y - last.y) < 0.6 * Math.max(size, last.size);
        const gap = x - last.end;
        if (sameLine && gap > 1.6 * last.size) text += ' | ';
        else if (!sameLine || gap > 0.12 * last.size) text += ' ';
        // A small raised number after a digit is a footnote mark, not part of the count.
        if (sameLine && size < 0.9 * last.size && y > last.y + 0.15 * last.size && /^\s*\d/.test(item.str) && /\d\s*$/.test(text)) text += ' ^';
      }
      text += item.str;
      if (item.str.trim()) last = { y, size, end: x + item.width };
      if (item.hasEOL) text += ' ';
    }
    sections.push({ label: `Page ${n}`, text });
    page.cleanup();
  }
  const total = doc.numPages;
  await doc.destroy();
  return { sections, title: '', partial: total > pages ? `Only the first ${pages} of ${total} pages were read.` : '' };
}

/** Read article XML, keeping table cells apart and dropping citation marks. */
export function readArticle(xml) {
  const doc = new DOMParser().parseFromString(xml, 'text/xml');
  if (doc.querySelector('parsererror') || !doc.querySelector('article')) throw new ReadError('The article text could not be read.');
  const skip = new Set(['ref-list', 'tex-math', 'graphic', 'supplementary-material', 'object-id']);
  const flat = node => {
    let out = '';
    for (const c of node.childNodes) {
      if (c.nodeType === 3) { out += c.data; continue; }
      if (c.nodeType !== 1 || skip.has(c.localName)) continue;
      if (c.localName === 'xref' && /bibr|fn/.test(c.getAttribute('ref-type') || '')) { out += ' '; continue; }
      if (c.localName === 'sup') {
        const t = flat(c);
        out += /[χΧX]\s*$/u.test(out) ? t : /^\s*\d/.test(t) ? ' ^' + t : ' ' + t;
        continue;
      }
      const t = flat(c);
      out += /^(td|th)$/.test(c.localName) ? t + ' | ' : /^(p|tr|title|sec|label|caption|list-item|break|disp-formula)$/.test(c.localName) ? ' ' + t + ' \n' : t;
    }
    return out;
  };
  const clean = n => flat(n).replace(/\s+/g, ' ').trim();
  const sections = [];
  const add = (label, text) => { if (text.trim()) sections.push({ label, text }); };
  for (const a of doc.querySelectorAll('article > front abstract')) add('Abstract', flat(a));
  const walk = (node, label) => {
    let text = '';
    for (const c of node.children) {
      if (c.localName === 'sec') { add(label, text); text = ''; const t = [...c.children].find(x => x.localName === 'title'); walk(c, t ? clean(t) || label : label); }
      else if (c.localName === 'table-wrap') { const l = [...c.children].find(x => x.localName === 'label'); add(l ? clean(l) : 'Table', flat(c)); }
      else if (c.localName !== 'title') text += ' ' + flat(c);
    }
    add(label, text);
  };
  for (const part of doc.querySelectorAll('article > body, article > floats-group')) walk(part, 'Main text');
  const title = doc.querySelector('article > front article-title');
  return { sections, title: title ? clean(title) : '', partial: '' };
}

async function get(url) {
  try { return await fetch(url, { credentials: 'omit', referrerPolicy: 'no-referrer' }); }
  catch { throw new ReadError('blocked'); }
}

/** Open a parsed link. Only open-access articles and readable PDFs can be fetched. */
export async function readLink(link, progress) {
  const download = 'Download the PDF from the journal, then choose the file here.';
  if (link.type === 'url') {
    let res;
    try { res = await get(link.id); } catch { throw new ReadError(`That website does not let other pages read its files. ${download}`); }
    if (!res.ok) throw new ReadError(`That website returned an error (${res.status}). ${download}`);
    const data = new Uint8Array(await res.arrayBuffer());
    if (String.fromCharCode(...data.slice(0, 5)) !== '%PDF-') throw new ReadError(`That link opens a web page, not a PDF. ${download}`);
    return { ...await readPdf(data, progress), source: link.id };
  }
  let id = link.id;
  try {
    if (link.type !== 'pmcid') {
      const query = link.type === 'doi' ? `DOI:"${link.id}"` : `EXT_ID:${link.id} AND SRC:MED`;
      const res = await get(`${API}search?${new URLSearchParams({ query, format: 'json', resultType: 'lite' })}`);
      if (!res.ok) throw new ReadError('blocked');
      const hit = (await res.json()).resultList?.result?.[0];
      if (!hit) throw new ReadError(`Europe PMC has no record of ${link.id}. ${download}`);
      if (!hit.pmcid) throw new ReadError(`Europe PMC has no open copy of this paper. ${download}`);
      id = hit.pmcid;
    }
    const res = await get(`${API}${id}/fullTextXML`);
    if (res.status === 404) throw new ReadError(`Europe PMC has no open copy of ${id}. ${download}`);
    if (!res.ok) throw new ReadError('blocked');
    return { ...readArticle(await res.text()), source: `https://europepmc.org/article/PMC/${id.slice(3)}` };
  } catch (e) {
    if (e.message === 'blocked') throw new ReadError(`Europe PMC did not respond. Try again in a minute, or choose the PDF instead.`);
    throw e;
  }
}
