// Draws every view of docs/measures.js with a small stand-in for the browser's document.
const { test } = require('node:test'), a = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path')
const root = path.join(__dirname, '../..'), file = path.join(root, 'docs/measures.js')
const data = JSON.parse(fs.readFileSync(path.join(root, 'docs/measures.json')))
const lib = require(file)

class Node {
  constructor(tag) { this.tag = tag; this.attrs = {}; this.children = []; this.style = {}; this.dataset = {}; this.hidden = false }
  setAttribute(k, v) { this.attrs[k] = String(v); if (k === 'hidden') this.hidden = true; if (k === 'data-measure') this.dataset.measure = v }
  append(...x) { this.children.push(...x) }
  replaceChildren(...x) { this.children = x }
  get textContent() { return this.children.map(c => c instanceof Node ? c.textContent : String(c)).join('') }
  set textContent(v) { this.children = [v] }
  find(f, out = []) { for (const c of this.children) if (c instanceof Node) { if (f(c)) out.push(c); c.find(f, out) } return out }
}
async function open(search) {
  const parts = { 'm-tabs': new Node('div'), 'm-view': new Node('div'), 'm-source': new Node('p') }
  const seen = {}
  const context = { console, URL, URLSearchParams, Object, location: { href: 'https://example.org/contributors.html' + search, search }, history: { replaceState: (x, y, u) => { seen.url = String(u) } },
    document: { getElementById: id => parts[id], createElement: t => new Node(t), querySelectorAll: () => parts['m-tabs'].children, activeElement: null },
    fetch: async () => ({ ok: true, json: async () => structuredClone(data) }) }
  vm.runInNewContext(fs.readFileSync(file, 'utf8'), context)
  await new Promise(r => setTimeout(r, 30))
  return { parts, seen }
}
test('every view draws from its link', async () => {
  for (const view of Object.keys(lib.VIEWS)) {
    for (const by of lib.BY[view] || ['']) {
      const { parts, seen } = await open('?measure=' + view + (by ? '&by=' + by : ''))
      const text = parts['m-view'].textContent
      a.ok(text.length > 400, view + by)
      a.doesNotMatch(text, /undefined|NaN|\[object|null/, view + ' ' + by)
      a.equal(new URL(seen.url).searchParams.get('measure'), view)
      if (lib.BY[view]) a.match(text, /Not yet measurable/)
    }
  }
})
test('unknown links fall back safely', async () => {
  const { parts } = await open('?measure=__proto__&by=constructor&show=toString')
  a.match(parts['m-view'].textContent, /How much has been read/)
})
test('the finding filter keeps its place in the link', async () => {
  const { parts, seen } = await open('?measure=findings&show=retire')
  a.equal(parts['m-view'].find(x => x.tag === 'details').length, data.findings.findings.filter(x => x.decision === 'retire').length)
  a.equal(new URL(seen.url).searchParams.get('show'), 'retire')
})
test('intervals agree with the builder', () => {
  const x = data.measures.speed.all, i = lib.wilson(x.stated, x.read)
  a.ok(Math.abs(i[0] - x.interval[0]) < 1e-4 && Math.abs(i[1] - x.interval[1]) < 1e-4)
})
test('assumptions change the share and missing shares sort last', () => {
  const m = data.measures, all = lib.rowsFor(m, 'speed', 'country', 'main'), one = lib.rowsFor(m, 'speed', 'country', 'single')
  a.ok(all.some((r, i) => r.share.value !== (one[i].share && one[i].share.value)))
  for (const sort of ['high', 'low']) {
    const s = lib.order(lib.rowsFor(m, 'coverage', 'institution', 'main'), sort).map(r => r.share === null)
    a.deepEqual(s, s.slice().sort())
  }
})
test('downloads cannot start a formula', () => {
  const out = lib.csv([{ name: '=1+1', count: 1, share: null, facts: [['A', 'x,"y"']] }])
  a.equal(out.split('\n')[1], "'=1+1,1,,,,\"x,\"\"y\"\"\"")
})
