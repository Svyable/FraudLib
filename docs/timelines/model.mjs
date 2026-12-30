// SPDX-License-Identifier: 0BSD
// Preserve all catalog records. Only unambiguous keys contribute to elapsed time.
export function study(source, excluded) {
  const doiToPmid = new Map(), pmidToDoi = new Map()
  function add(map, key, value) {
    if (!map.has(key)) map.set(key,new Set())
    map.get(key).add(value)
  }
  const rows = source.rows.map(([id,,doi,pmid,noticeDOI,noticePMID,type,date,countries,fields,reasons]) =>
    ({id,doi,pmid,noticeDOI,noticePMID,type,date,countries,fields,reasons}))
  const held = new Set(excluded), groups = new Map()
  for (const r of rows) if (r.doi && r.pmid && !held.has(r.id) && r.pmid!==r.noticePMID) {
    add(doiToPmid,r.doi,r.pmid)
    add(pmidToDoi,r.pmid,r.doi)
  }
  const workIds = new Map()
  for (const [work,doi,,,events] of source.works)
    for (const [id] of events) if (doi) add(workIds,id+'|'+doi,work)
  const pointers = new Map()
  for (const [core,pid,application] of source.nih.wider) {
    const key=String(pid)
    if (!pointers.has(key)) pointers.set(key,[])
    pointers.get(key).push({core,application})
  }
  for (const r of rows) {
    const ids = pmidToDoi.get(r.pmid)
    const doi = r.doi || (ids?.size===1 ? [...ids][0] : '')
    const pmids = doiToPmid.get(doi)
    const ambiguous = ids?.size>1 || pmids?.size>1 ||
      (pmids && [...pmids].some(p=>pmidToDoi.get(p)?.size>1)) ||
      (ids && [...ids].some(d=>doiToPmid.get(d)?.size>1))
    r.hold = held.has(r.id) ? 'Role conflict' :
      (r.pmid && r.pmid===r.noticePMID) ? 'Same PMID in both roles' :
      ambiguous ? 'Identifier conflict' : !doi && !r.pmid ? 'No original key' : ''
    r.uncertain = r.reasons.includes('Date of Article and/or Notice Unknown')
    r.works = [...(workIds.get(r.id+'|'+r.doi)||[])]
    r.pointers = r.hold ? [] : pointers.get(r.pmid)||[]
    const key = r.hold ? 'Record '+r.id : doi || 'PMID '+r.pmid
    if (!groups.has(key)) groups.set(key,[])
    groups.get(key).push(r)
  }
  const histories = []
  for (const [key,events] of groups) {
    events.sort((a,b)=>a.date.localeCompare(b.date)||a.id-b.id)
    const first=events[0]
    const ties = new Set(events.map(e=>e.date)).size!==events.length
    const reason=first.hold || (events.some(e=>e.uncertain) ? 'Uncertain date' :
      ties ? 'Same-day records' : '')
    const days=events.length>1 && !reason ?
      (Date.parse(events.at(-1).date)-Date.parse(first.date))/86400000 : null
    histories.push({key,reason,days,events})
  }
  const selected = new Set(rows.flatMap(r=>r.pointers.map(p=>p.core)))
  const applications = source.nih.applications.filter(a=>selected.has(a.core))
    .map(({id,core,fy,usd,notice})=>({id,core,fy,usd,notice}))
  return {histories,applications}
}
