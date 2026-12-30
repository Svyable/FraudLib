// SPDX-License-Identifier: 0BSD
// Optional conveniences. Every page reads fully without this file.
(function () {
  const today = new Date().toISOString().slice(0, 10)
  for (const n of document.querySelectorAll('[data-today]')) n.textContent = today
  for (const box of document.querySelectorAll('pre[data-copy]')) {
    const button = document.createElement('button')
    const say = document.createElement('span')
    button.type = 'button'
    button.className = 'copy'
    button.textContent = 'Copy ' + box.dataset.copy
    say.setAttribute('role', 'status')
    say.style.marginLeft = '10px'
    button.onclick = async () => {
      try {
        await navigator.clipboard.writeText(box.textContent)
        say.textContent = 'Copied'
      } catch {
        const range = document.createRange()
        range.selectNodeContents(box)
        getSelection().removeAllRanges()
        getSelection().addRange(range)
        say.textContent = 'Selected. Press copy on your device.'
      }
    }
    box.after(button, say)
  }
  // Opening a link to an answer or entry inside a closed block shows it.
  const reveal = () => {
    const node = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)))
    const block = node && node.closest('details')
    if (block && !block.open) { block.open = true; node.scrollIntoView() }
  }
  addEventListener('hashchange', reveal)
  reveal()
  const find = document.getElementById('find')
  if (find) {
    const entries = [...document.querySelectorAll('.entry')].map(node => [node, (node.id + ' ' + node.textContent + ' ' + (node.dataset.keys || '')).toLowerCase()])
    const q = document.getElementById('q')
    find.hidden = false
    q.oninput = () => {
      const words = q.value.toLowerCase().replace('https://doi.org/', '').split(/\s+/).filter(Boolean)
      let n = 0
      for (const [node, text] of entries) {
        node.hidden = !words.every(w => text.includes(w))
        if (!node.hidden) n++
      }
      document.getElementById('found').textContent = words.length ? n + ' of ' + entries.length + ' entries' : ''
    }
    addEventListener('hashchange', () => { if (q.value) { q.value = ''; q.oninput(); reveal() } })
  }
  const live = document.getElementById('live')
  if (!live) return
  fetch('data/manifest.json').then(r => r.ok ? r.json() : Promise.reject()).then(m => {
    const rows = m.files.map(f => {
      const row = document.createElement('tr')
      for (const value of [f.id, f.path, f.bytes.toLocaleString('en-US'), f.sha256]) {
        const cell = document.createElement('td')
        cell.textContent = value
        row.append(cell)
      }
      return row
    })
    live.querySelector('tbody').replaceChildren(...rows)
    document.getElementById('live-from').textContent =
      'Site built ' + m.built + ' from commit ' + m.commit + '.'
    live.hidden = false
  }).catch(() => {})
})()
