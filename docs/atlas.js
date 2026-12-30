// SPDX-License-Identifier: 0BSD
// World map of journal notices. Reads atlas.json, which observatory/atlas/build.py writes from the snapshot it names.
(function () {
  const KINDS = ['Retraction', 'Expression of concern', 'Correction', 'Reinstatement']
  const PLURAL = ['Retractions', 'Expressions of concern', 'Corrections', 'Reinstatements']
  const LOWER = PLURAL.map(s => s.toLowerCase())
  const ONE = ['retraction', 'expression of concern', 'correction', 'reinstatement']
  const CUTS = [2, 4, 8, 16]
  const RAMP = ['#0f4a96', '#2370cd', '#519ced', '#84b9f3', '#cce3fd']
  const BANDS = ['under 2', '2 to 4', '4 to 8', '8 to 16', '16 or more']
  const REGIONS = {
    World: [0, 0, 1000, 435], Africa: [420, 105, 240, 265], Americas: [140, 0, 300, 435], Asia: [570, 25, 320, 260],
    Europe: [440, 5, 200, 125], Oceania: [780, 205, 220, 230],
  }
  const num = n => n.toLocaleString('en-US')
  const day = s => new Date(s + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' })
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c])

  // ---- numbers

  function decode(data) {
    const places = new Map()
    for (const [name, code, kinds, peaks] of data.places) {
      places.set(name, {
        name, code, peaks, series: kinds.map(flat => {
          const at = [], sum = [0]
          let i = 0
          for (let k = 0; k < flat.length; k += 2) {
            i += flat[k]
            at.push(i)
            sum.push(sum[sum.length - 1] + flat[k + 1])
          }
          return { at, sum }
        }),
      })
    }
    return { days: data.days, places, rates: data.rates, snapshot: data.snapshot }
  }
  // First position in a sorted list whose value is at least x.
  function lower(list, x) {
    let a = 0, b = list.length
    while (a < b) {
      const m = (a + b) >> 1
      if (list[m] < x) a = m + 1
      else b = m
    }
    return a
  }
  const span = (db, from, to) => [lower(db.days, from + '-01-01'), lower(db.days, to + 1 + '-01-01')]
  function total(db, place, kind, from, to) {
    if (kind === 4) return KINDS.reduce((n, _, k) => n + total(db, place, k, from, to), 0)
    const [a, b] = span(db, from, to), s = place.series[kind]
    return s.sum[lower(s.at, b)] - s.sum[lower(s.at, a)]
  }
  // Running total inside the chosen years: [date, that day's count, total so far].
  function running(db, place, kind, from, to) {
    const [a, b] = span(db, from, to), s = place.series[kind], i = lower(s.at, a), out = []
    for (let k = i; k < s.at.length && s.at[k] < b; k++) out.push([db.days[s.at[k]], s.sum[k + 1] - s.sum[k], s.sum[k + 1] - s.sum[i]])
    return out
  }
  const band = v => CUTS.filter(c => v >= c).length
  // Too uncertain to place: the 95% interval reaches three or more bands.
  const vague = r => band(r[4]) - band(r[3]) > 1
  function ticks(max) {
    if (max < 1) return [0, 1]
    const raw = max / 4, p = 10 ** Math.floor(Math.log10(raw)), step = Math.max(1, [1, 2, 2.5, 5, 10].map(m => m * p).find(s => s >= raw && Number.isInteger(s)) || 1)
    const out = []
    for (let v = 0; v < max + step; v += step) out.push(v)
    return out
  }
  const cell = v => /^[=+\-@]/.test(v) || /[",\n]/.test(v) ? '"' + (/^[=+\-@]/.test(v) ? "'" : '') + String(v).replace(/"/g, '""') + '"' : String(v)
  const csv = rows => rows.map(r => r.map(cell).join(',')).join('\n') + '\n'
  function dailyCsv(db, name, from, to) {
    const rows = [['place', 'type', 'date', 'notices', 'cumulative', 'source_revision']]
    KINDS.forEach((k, i) => { for (const r of running(db, db.places.get(name), i, from, to)) rows.push([name, k, ...r, db.snapshot.revision]) })
    return csv(rows)
  }
  // Records behind a selection, newest first.
  function records(rows, name, kind, from, to) {
    const lost = name === 'Not recorded'
    return rows.filter(r => {
      const y = +r[6].slice(0, 4)
      return y >= from && y <= to && (kind === 4 || r[5] === KINDS[kind]) &&
        (name === 'World' || r[7].some(c => lost ? c === 'Unknown' || c === 'U' : c === name))
    }).sort((a, b) => b[6].localeCompare(a[6]) || b[0] - a[0])
  }
  const model = { decode, total, running, band, vague, ticks, dailyCsv, records, csv, KINDS, REGIONS }
  if (typeof module === 'object' && module.exports) { module.exports = model; return }

  // ---- the map

  const get = url => fetch(url, { cache: 'no-cache' }).then(r => { if (!r.ok) throw Error(url + ' ' + r.status); return r.json() })
  const link = (url, text) => `<a href="${esc(url)}" rel="noopener">${esc(text)}</a>`
  const doiLink = (doi, text) => link('https://doi.org/' + encodeURIComponent(doi).replace(/%2F/g, '/'), text)

  function drawMap(box, db, shapes, state, pick) {
    const rate = state.measure === 'rate', view = REGIONS[state.region || 'World'], zoom = view[2] / 1000
    const wide = Math.min(box.clientWidth || 1000, 620 * view[2] / view[3]), px = view[2] / wide
    const items = []
    let most = 1
    for (const p of db.places.values()) {
      const at = shapes.points[p.code]
      if (!at) continue
      const r = db.rates[p.code]
      const n = rate ? null : total(db, p, state.kind, state.from, state.to)
      if (n > most) most = n
      items.push({ p, at, n, r })
    }
    const radius = n => n ? Math.max(2.2 * px, Math.min(34, wide * .034) * px * Math.sqrt(n / most) * (zoom < 1 ? 1.25 : 1)) : 0
    let svg = `<svg viewBox="${view.join(' ')}" style="max-width:${Math.round(620 * view[2] / view[3])}px" role="img" aria-label="${esc(state.label)}"><defs><pattern id="none" width="${7 * px}" height="${7 * px}" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="${7 * px}" height="${7 * px}" fill="#26343b"/><path d="M0 0V${7 * px}" stroke="#7d8a90" stroke-width="${2.4 * px}"/></pattern></defs><g transform="scale(${1 / shapes.scale})">`
    const rates = new Map(items.filter(x => x.r).map(x => [x.p.code, x.r]))
    for (const [code, path] of Object.entries(shapes.shapes)) {
      const r = rate && rates.get(code)
      svg += `<path class="land${r && vague(r) ? ' none' : ''}"${r && !vague(r) ? ` style="fill:${RAMP[band(r[2])]}"` : ''} d="${path}"/>`
    }
    svg += '</g>'
    if (rate) {
      // Places too small to have an outline still get a coloured point.
      for (const x of items) if (x.r && !shapes.shapes[x.p.code]) svg += `<circle class="spot${vague(x.r) ? ' none' : ''}" cx="${x.at[0]}" cy="${x.at[1]}" r="${5 * px}"${vague(x.r) ? '' : ` fill="${RAMP[band(x.r[2])]}"`}/>`
    } else {
      for (const x of items.filter(x => x.n).sort((a, b) => b.n - a.n)) svg += `<circle class="dot" cx="${x.at[0]}" cy="${x.at[1]}" r="${radius(x.n).toFixed(2)}"/>`
    }
    const chosen = items.find(x => x.p.name === state.place)
    if (chosen) svg += `<circle class="ring" cx="${chosen.at[0]}" cy="${chosen.at[1]}" r="${Math.max(9 * px, radius(chosen.n) + 4 * px)}"/>`
    box.innerHTML = svg + '</svg><div class="tip" hidden></div>'
    const node = box.firstChild, tip = box.lastChild
    const near = e => {
      const b = node.getBoundingClientRect(), k = view[2] / b.width
      const x = view[0] + (e.clientX - b.left) * k, y = view[1] + (e.clientY - b.top) * k
      let best = null, reach = 24 * k
      for (const i of items) {
        if (rate ? !i.r : !i.n) continue
        const d = Math.hypot(i.at[0] - x, i.at[1] - y) - (rate ? 0 : radius(i.n) * .6)
        if (d < reach) { reach = d; best = i }
      }
      return best
    }
    const text = i => `<b>${esc(i.p.name)}</b>` + (rate
      ? `${i.r[2].toFixed(1)} per 10,000 articles<br>95% interval ${i.r[3].toFixed(1)} to ${i.r[4].toFixed(1)}`
      : `${num(i.n)} ${state.kind === 4 ? (i.n === 1 ? 'notice' : 'notices') : i.n === 1 ? ONE[state.kind] : LOWER[state.kind]}`)
    node.onpointermove = e => {
      const i = near(e)
      tip.hidden = !i
      if (!i) return
      tip.innerHTML = text(i)
      const b = box.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top
      tip.style.transform = `translate(${Math.max(4, Math.min(x + 14, b.width - tip.offsetWidth - 6))}px,${y > b.height / 2 ? y - tip.offsetHeight - 12 : y + 16}px)`
    }
    node.onpointerleave = () => { tip.hidden = true }
    node.onclick = e => { const i = near(e); if (i) pick(i.p.name) }
    return { most, radius, px }
  }

  function sizeKey(most, radius, px) {
    const p = 10 ** Math.floor(Math.log10(most)), top = Math.floor(most / p) * p
    return [...new Set([top, Math.round(top / 10), Math.round(top / 100)])].filter(n => n >= 1).map(n => {
      const r = radius(n) / px
      return `<span><svg width="${2 * r + 2}" height="${2 * r + 2}" aria-hidden="true"><circle class="dot" cx="${r + 1}" cy="${r + 1}" r="${r}"/></svg>${num(n)}</span>`
    }).join('')
  }

  // ---- the home page map: one measure, and a click opens the full page

  const front = document.getElementById('front-map')
  if (front) {
    const start = () => Promise.all([get('atlas.json'), get('atlas-shapes.json')]).then(([raw, shapes]) => {
      const db = decode(raw), last = +db.snapshot.asOf.slice(0, 4)
      const n = total(db, db.places.get('World'), 0, 1700, last)
      const state = { measure: 'count', kind: 0, from: 1700, to: last, label: `World map of ${num(n)} retraction notices by country of affiliation. The full map page has the same data as a table.` }
      const draw = () => drawMap(front.querySelector('.map'), db, shapes, state, name => { location.href = 'atlas.html?place=' + encodeURIComponent(name) })
      draw()
      front.querySelector('[data-say]').innerHTML = `${num(n)} retraction notices recorded by ${day(db.snapshot.asOf.slice(0, 10))}, placed by the authors’ countries. A notice is a correction to the record. It is not a finding about anyone.`
      let w = innerWidth
      addEventListener('resize', () => { if (innerWidth !== w) { w = innerWidth; draw() } })
    }).catch(() => { front.querySelector('[data-say]').textContent = 'The map could not be loaded.' })
    if ('requestIdleCallback' in window) requestIdleCallback(start, { timeout: 1500 })
    else setTimeout(start, 200)
  }

  // ---- the full page

  const spoken = name => name === 'World' ? 'the whole world' : name
  const root = document.getElementById('atlas')
  if (!root) return
  const $ = s => root.querySelector(s)
  let db, shapes, rows = null, page = 0
  const state = { measure: 'count', kind: 0, place: 'World', region: 'World', from: 1980, to: 2026 }

  function chart(kind) {
    const place = db.places.get(state.place), pts = running(db, place, kind, state.from, state.to)
    const W = 520, H = 210, L = 58, R = 14, T = 12, B = 28
    const t0 = Date.UTC(state.from, 0, 1), end = db.snapshot.asOf.slice(0, 10)
    const t1 = Math.max(t0 + 864e5, Math.min(Date.UTC(state.to + 1, 0, 1), Date.parse(end)))
    const sum = pts.length ? pts[pts.length - 1][2] : 0, tick = ticks(sum), top = tick[tick.length - 1]
    const x = d => L + (W - L - R) * (Date.parse(d) - t0) / (t1 - t0), y = v => H - B - (H - T - B) * v / top
    let path = `M${L} ${y(0)}`
    for (const p of pts) path += `H${x(p[0]).toFixed(1)}V${y(p[2]).toFixed(1)}`
    path += `H${W - R}`
    const years = state.to - state.from, step = [1, 2, 5, 10, 20, 50, 100].find(s => years / s <= 6)
    let grid = tick.map(v => `<path class="grid-line" d="M${L} ${y(v)}H${W - R}"/><text class="axis" x="${L - 7}" y="${y(v) + 4}" text-anchor="end">${num(v)}</text>`).join('')
    for (let v = Math.ceil(state.from / step) * step; v <= state.to; v += step) {
      const at = x(v + '-01-01')
      if (at <= W - R - 10) grid += `<text class="axis" x="${at}" y="${H - 8}" text-anchor="middle">${v}</text>`
    }
    const fig = document.createElement('figure')
    fig.innerHTML = `<figcaption>${PLURAL[kind]}<span>${num(sum)} in total, ${state.from} to ${state.to}</span></figcaption><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Running total of ${LOWER[kind]} for ${esc(spoken(state.place))}, ${state.from} to ${state.to}, ending at ${num(sum)}. The same figures are in the table by year.">${grid}<path class="line" d="${path}"/><g class="hover" hidden><path class="cross"/><circle class="mark" r="5"/></g></svg><div class="tip" hidden></div>`
    const svg = fig.querySelector('svg'), hover = fig.querySelector('.hover'), tip = fig.querySelector('.tip')
    hover.style.display = 'none'
    svg.onpointermove = e => {
      if (!pts.length) return
      const b = svg.getBoundingClientRect(), at = (e.clientX - b.left) * W / b.width
      let a = 0, z = pts.length - 1
      while (a < z) { const m = (a + z + 1) >> 1; if (x(pts[m][0]) <= at) a = m; else z = m - 1 }
      const p = pts[a], px = x(p[0]), py = y(p[2])
      hover.style.display = ''
      hover.firstChild.setAttribute('d', `M${px} ${T}V${H - B}`)
      hover.lastChild.setAttribute('cx', px)
      hover.lastChild.setAttribute('cy', py)
      tip.hidden = false
      tip.innerHTML = `<b>${day(p[0])}</b>${num(p[1])} that day<br>${num(p[2])} so far`
      const f = fig.getBoundingClientRect(), left = b.left - f.left + px * b.width / W
      tip.style.transform = `translate(${Math.max(4, Math.min(left + 12, f.width - tip.offsetWidth - 6))}px,${b.top - f.top + 8}px)`
    }
    svg.onpointerleave = () => { hover.style.display = 'none'; tip.hidden = true }
    return fig
  }

  function rateText(place) {
    const r = db.rates[place.code || (place.name === 'World' ? 'World' : '')]
    if (!r) return place.name === 'Not recorded' ? '' : 'No rate is shown. OpenAlex lists fewer than 10,000 articles from 2010 to 2019 here, which is too few for a steady figure.'
    return `Of ${num(r[0])} articles published from 2010 to 2019, ${num(r[1])} are now marked retracted. That is <b>${r[2].toFixed(2)} per 10,000</b>, with a 95% interval from ${r[3].toFixed(2)} to ${r[4].toFixed(2)}. The interval covers chance alone.`
  }

  function side() {
    const place = db.places.get(state.place), name = place.name
    $('#place-name').textContent = name === 'World' ? 'The whole world' : name === 'Not recorded' ? 'Country not recorded' : name
    $('#facts').innerHTML = PLURAL.map((t, k) => `<div><dt>${t}</dt><dd>${num(total(db, place, k, state.from, state.to))}</dd></div>`).join('')
    $('#years').textContent = `Notices dated ${state.from} to ${state.to}.`
    $('#rate').innerHTML = rateText(place)
    $('#charts').replaceChildren(...KINDS.map((_, k) => chart(k)))
    const early = KINDS.reduce((n, _, k) => n + total(db, place, k, 1700, state.from - 1), 0)
    $('#early').textContent = early ? `${num(early)} earlier ${early === 1 ? 'notice is' : 'notices are'} outside these years.` : ''
    let html = ''
    for (let y = state.to; y >= state.from; y--) {
      const n = KINDS.map((_, k) => total(db, place, k, y, y))
      if (n.some(Boolean)) html += `<tr><th scope="row">${y}</th>${n.map(v => `<td class="n">${num(v)}</td>`).join('')}</tr>`
    }
    $('#by-year tbody').innerHTML = html
    const peaks = place.peaks.filter(p => +p[0].slice(0, 4) >= state.from && +p[0].slice(0, 4) <= state.to && p[1] > 1)
    $('#peaks').hidden = !peaks.length
    $('#peaks tbody').innerHTML = peaks.map(p => `<tr><th scope="row">${day(p[0])}</th><td class="n">${num(p[1])}</td><td>${esc(p[2])} (${num(p[3])})</td><td class="n">${num(p[4])}</td></tr>`).join('')
  }

  function table() {
    const rate = state.measure === 'rate'
    const list = [...db.places.values()].filter(p => p.name !== 'World')
    $('#places thead').innerHTML = rate
      ? '<tr><th scope="col">Country or territory</th><th scope="col" class="n">Articles</th><th scope="col" class="n">Marked retracted</th><th scope="col" class="n">Per 10,000</th><th scope="col">95% interval</th></tr>'
      : '<tr><th scope="col">Country or territory</th>' + PLURAL.map(t => `<th scope="col" class="n">${t}</th>`).join('') + '</tr>'
    $('#places tbody').innerHTML = list.map(p => {
      const head = `<th scope="row"><a href="?place=${encodeURIComponent(p.name)}" data-place="${esc(p.name)}">${esc(p.name === 'Not recorded' ? 'Country not recorded' : p.name)}</a></th>`
      if (!rate) return '<tr>' + head + KINDS.map((_, k) => `<td class="n">${num(total(db, p, k, state.from, state.to))}</td>`).join('') + '</tr>'
      const r = db.rates[p.code]
      return r ? `<tr>${head}<td class="n">${num(r[0])}</td><td class="n">${num(r[1])}</td><td class="n">${r[2].toFixed(2)}</td><td>${r[3].toFixed(2)} to ${r[4].toFixed(2)}</td></tr>` : ''
    }).join('')
  }

  function map() {
    const rate = state.measure === 'rate'
    const what = state.kind === 4 ? 'notices of all four types' : LOWER[state.kind]
    state.label = rate ? 'World map of articles from 2010 to 2019 now marked retracted, per 10,000 published. The table below has every value.'
      : `World map of ${what} dated ${state.from} to ${state.to}, by country of affiliation. The table below has every value.`
    const { most, radius, px } = drawMap($('.map'), db, shapes, state, name => { choose(name); say() })
    $('.key').innerHTML = rate
      ? '<span>Per 10,000 articles:</span>' + BANDS.map((t, i) => `<span><i style="background:${RAMP[i]}"></i>${t}</span>`).join('') +
        '<span><i style="background:repeating-linear-gradient(45deg,#7d8a90 0 2px,#26343b 2px 6px)"></i>interval too wide to place</span><span><i style="background:#26343b;border:1px solid #7d8a90"></i>under 10,000 articles</span>'
      : `<span>Area shows the number of ${what}:</span>` + sizeKey(most, radius, px)
    for (const b of root.querySelectorAll('.regions button')) b.setAttribute('aria-pressed', b.textContent === state.region)
    $('#range').hidden = rate
  }

  function url() {
    const q = new URLSearchParams()
    if (state.place !== 'World') q.set('place', state.place)
    if (state.measure === 'rate') q.set('show', 'rate')
    else if (state.kind) q.set('show', state.kind)
    if (state.from !== 1980) q.set('from', state.from)
    if (state.to !== +db.snapshot.asOf.slice(0, 4)) q.set('to', state.to)
    history.replaceState(null, '', location.pathname + (q + '' ? '?' + q : '') + location.hash)
  }
  function draw() {
    map()
    side()
    table()
    $('#country').value = state.place
    url()
    if (rows) { page = 0; list() }
  }
  function choose(name) {
    if (!db.places.has(name)) return
    state.place = name
    draw()
  }
  function say() {
    const n = total(db, db.places.get(state.place), 4, state.from, state.to)
    $('#say').textContent = `${state.place}: ${num(n)} notices from ${state.from} to ${state.to}.`
  }

  function list() {
    const kind = state.measure === 'rate' ? 0 : state.kind
    const hit = records(rows, state.place, kind, state.from, state.to), pages = Math.max(1, Math.ceil(hit.length / 20))
    page = Math.max(0, Math.min(page, pages - 1))
    $('#records').hidden = false
    $('#records-say').textContent = `${num(hit.length)} ${kind === 4 ? 'notices' : LOWER[kind]} for ${spoken(state.place)}. Page ${num(page + 1)} of ${num(pages)}, newest first.`
    $('#records tbody').innerHTML = hit.slice(page * 20, page * 20 + 20).map(r => `<tr><th scope="row"><time datetime="${r[6]}">${day(r[6])}</time></th><td>${esc(r[5])}</td><td>${esc(r[10])}${r[12] ? `<br><span class="when">${esc(r[12])}</span>` : ''}</td><td>${esc(r[7].join(', '))}</td><td>${
      [r[3] ? doiLink(r[3], 'Read the notice ↗') : r[4] ? link('https://pubmed.ncbi.nlm.nih.gov/' + +r[4] + '/', 'Notice in PubMed ↗') : 'No notice link recorded',
        r[1] && r[1] !== r[3] ? doiLink(r[1], 'Article ↗') : r[2] ? link('https://pubmed.ncbi.nlm.nih.gov/' + +r[2] + '/', 'Article in PubMed ↗') : ''].filter(Boolean).join('<br>')}</td></tr>`).join('')
    $('#newer').disabled = page === 0
    $('#older').disabled = page >= pages - 1
  }
  // Some servers unpack .gz files on the way.
  function unzip(buffer) {
    const bytes = new Uint8Array(buffer)
    return bytes[0] === 31 && bytes[1] === 139 ? new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).json()
      : JSON.parse(new TextDecoder().decode(bytes))
  }
  async function open() {
    const button = $('#open')
    button.disabled = true
    $('#records-say').textContent = 'Loading the records.'
    try {
      const res = await fetch('network.gz?v=2', { cache: 'no-cache' })
      if (!res.ok) throw Error(res.status)
      const feed = (await unzip(await res.arrayBuffer())).feeds.rw
      if (feed.revision !== db.snapshot.revision) throw Error('different snapshot')
      rows = feed.rows
      button.hidden = true
      list()
    } catch {
      button.disabled = false
      $('#records-say').textContent = 'The records could not be loaded. Check your connection and try again.'
    }
  }
  function save(name, text) {
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([text], { type: 'text/csv' }))
    a.download = name
    a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 1000)
  }

  Promise.all([get('atlas.json'), get('atlas-shapes.json')]).then(([raw, outline]) => {
    db = decode(raw)
    shapes = outline
    const last = state.to = +db.snapshot.asOf.slice(0, 4), first = +db.days[0].slice(0, 4), q = new URLSearchParams(location.search)
    const year = (v, d) => /^\d{4}$/.test(v || '') ? Math.max(first, Math.min(last, +v)) : d
    if (db.places.has(q.get('place'))) state.place = q.get('place')
    if (q.get('show') === 'rate') state.measure = 'rate'
    else if (/^[0-4]$/.test(q.get('show') || '')) state.kind = +q.get('show')
    state.from = year(q.get('from'), 1980)
    state.to = Math.max(state.from, year(q.get('to'), last))
    const names = [...db.places.keys()]
    $('#country').innerHTML = names.map(n => `<option value="${esc(n)}">${esc(n === 'World' ? 'The whole world' : n === 'Not recorded' ? 'Country not recorded' : n)}</option>`).join('')
    $('#show').value = state.measure === 'rate' ? 'rate' : String(state.kind)
    for (const id of ['from', 'to']) {
      const box = $('#' + id)
      box.min = first
      box.max = last
      box.value = state[id]
      box.onchange = () => {
        state[id] = year(box.value, state[id])
        if (state.from > state.to) state[id === 'from' ? 'to' : 'from'] = state[id]
        $('#from').value = state.from
        $('#to').value = state.to
        draw()
        say()
      }
    }
    $('#country').onchange = e => { choose(e.target.value); say() }
    $('#show').onchange = e => {
      state.measure = e.target.value === 'rate' ? 'rate' : 'count'
      if (state.measure === 'count') state.kind = +e.target.value
      draw()
      say()
    }
    $('#reset').onclick = () => {
      Object.assign(state, { measure: 'count', kind: 0, place: 'World', region: 'World', from: 1980, to: last })
      $('#show').value = '0'
      $('#from').value = 1980
      $('#to').value = last
      draw()
      say()
    }
    $('.regions').replaceChildren(...Object.keys(REGIONS).map(name => {
      const b = document.createElement('button')
      b.type = 'button'
      b.textContent = name
      b.onclick = () => { state.region = name; map() }
      return b
    }))
    $('#places tbody').onclick = e => {
      const a = e.target.closest('a[data-place]')
      if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return
      e.preventDefault()
      choose(a.dataset.place)
      say()
      $('#place-name').focus()
    }
    $('#open').onclick = open
    $('#newer').onclick = () => { page--; list() }
    $('#older').onclick = () => { page++; list() }
    $('#save-days').onclick = () => save(`fraudlib-notices-${state.place.toLowerCase().replace(/[^a-z]+/g, '-')}.csv`, dailyCsv(db, state.place, state.from, state.to))
    const s = db.snapshot
    document.getElementById('snapshot').innerHTML = `<dl><dt>Notices</dt><dd>${esc(s.source)}, ${num(s.allRecords)} records as of ${day(s.asOf.slice(0, 10))}. ${link(s.url, 'Exact source file ↗')}</dd><dt>Source revision</dt><dd><code>${esc(s.revision)}</code></dd><dt>SHA-256 of that file</dt><dd><code>${esc(s.sha256)}</code></dd><dt>SHA-256 of the copy this page reads</dt><dd><code>${esc(s.fileSha256)}</code> (<a href="network.gz">network.gz</a>)</dd></dl>`
    // Sizes depend on the box, so it needs a width before the first drawing.
    $('#body').hidden = false
    $('#wait').hidden = true
    draw()
    let w = innerWidth
    addEventListener('resize', () => { if (innerWidth !== w) { w = innerWidth; map() } })
  }).catch(() => { $('#wait').textContent = 'The map data could not be loaded. Every record is still in the files under “The exact data”.' })
})()
