// SPDX-License-Identifier: 0BSD
'use strict';
const FraudIdentities = (() => {
  function identifier(value) {
    const id = String(value || '').trim().replace(/^https?:\/\/orcid\.org\//i, '').toUpperCase();
    if (!/^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$/.test(id)) return '';
    const n = [...id.replaceAll('-','').slice(0,15)].reduce((s,x)=>(s+Number(x))*2,0);
    return id[18] === '0123456789X'[(12-n%11)%11] ? id : '';
  }
  const endpoint = id => 'https://pub.orcid.org/v3.0/' + id + '/record';
  const doi = x => String(x || '').trim().toLowerCase().replace(/^(?:https?:\/\/(?:dx\.)?doi\.org\/|doi:\s*)/, '');
  const ror = x => String(x || '').trim().toLowerCase().replace(/^https?:\/\/ror\.org\//, '');
  function date(d) {
    const y = String(d?.year?.value || ''), m = String(d?.month?.value || ''), day = String(d?.day?.value || '');
    if (!/^[12]\d{3}$/.test(y)) return null;
    if (!/^(0?[1-9]|1[012])$/.test(m)) return y;
    const ym = y+'-'+m.padStart(2,'0');
    if (!/^\d\d?$/.test(day) || +day < 1 || +day > new Date(Date.UTC(+y,+m,0)).getUTCDate()) return ym;
    return ym+'-'+day.padStart(2,'0');
  }
  function project(id, data, articles, directory) {
    if (!id || id !== identifier(id)) throw Error('Invalid ORCID.');
    const key = data?.['orcid-identifier'];
    const state = !data ? 'unavailable' : key?.path === id && key.host === 'orcid.org' &&
      ['https://orcid.org/'+id,'http://orcid.org/'+id].includes(key.uri) &&
      !data.history?.['deactivation-date'] && !data['deprecated-date'] && !data.deprecated
      ? 'verified' : 'mismatch';
    const out = {orcid:id,verified:state==='verified',state,url:endpoint(id),affiliations:[],
      articles:articles.map(a=>({...a,listed:null}))};
    if (!out.verified) return out;
    const activity = data['activities-summary'] || {};
    if (Array.isArray(activity.works?.group)) {
      const works = new Set();
      for (const group of activity.works.group) {
        for (const item of group['work-summary'] || []) {
          if (String(item.visibility).toUpperCase() !== 'PUBLIC') continue;
          for (const ref of item['external-ids']?.['external-id'] || []) {
            if (String(ref['external-id-type']).toLowerCase() === 'doi' && String(ref['external-id-relationship']).toLowerCase() === 'self') {
              const value = doi(ref['external-id-value']);
              if (value) works.add(value);
            }
          }
        }
      }
      for (const a of out.articles) a.listed = works.has(doi(a.doi));
    }
    for (const type of ['employment','education']) {
      for (const group of activity[type+'s']?.['affiliation-group'] || []) {
        for (const item of group.summaries || []) {
          const entry = item[type+'-summary'];
          if (String(entry?.visibility).toUpperCase() !== 'PUBLIC') continue;
          const org = entry.organization?.['disambiguated-organization'];
          if (String(org?.['disambiguation-source']).toUpperCase() !== 'ROR') continue;
          const key = ror(org['disambiguated-organization-identifier']);
          if (!directory.has(key)) continue;
          const start = date(entry['start-date']), end = date(entry['end-date']);
          if (start && end && start.slice(0,end.length) > end.slice(0,start.length)) continue;
          const put = entry['put-code'];
          if (!Number.isSafeInteger(put) || put <= 0) continue;
          out.affiliations.push({ror:key,type,start,end,
            source:'https://pub.orcid.org/v3.0/'+id+'/'+type+'/'+put});
        }
      }
    }
    out.affiliations.sort((a,b)=>String(b.start||'').localeCompare(a.start||''));
    return out;
  }
  const add = (p,tag,text) => {
    const child = document.createElement(tag);
    child.textContent = text;
    p.append(child);
    return child;
  };
  function link(p,url,title) {
    if (!/^https:\/\/[^\s]+$/.test(url)) return;
    const a = add(p, 'a', title);
    a.href = url;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
  }
  async function json(path) {
    const r = await fetch(path,{credentials:'omit',cache:'no-cache'});
    if (!r.ok) throw Error('Unavailable');
    const bytes = new Uint8Array(await r.arrayBuffer());
    return bytes[0] === 31 && bytes[1] === 139
      ? new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).json()
      : JSON.parse(new TextDecoder().decode(bytes));
  }
  async function mount(root) {
    root.replaceChildren();
    add(root,'h2','Verify a researcher identifier');
    const summary = add(root,'p','Loading publisher records…');
    summary.dataset.idSummary = '';
    let snap;
    try { snap = await json('identities.json'); }
    catch { summary.textContent = 'The identity snapshot is unavailable. Reload to retry.'; return; }
    const checked = snap.people.filter(x=>x.verified);
    const count = checked.flatMap(x=>x.articles).filter(a=>a.listed).length;
    summary.textContent = snap.people.length + ' distinct publisher-authenticated iDs from two eLife training papers. ' +
      checked.length + ' matched public ORCID records and ' + count + ' author positions also had the article DOI in ORCID on ' + snap.checked + '.';
    add(root,'p','These examples illustrate identity checks. They have no connection to the editorial review list. A matching record does not establish who controls an account or responsibility for a paper.');
    const label = add(root,'label','ORCID iD ');
    const field = add(label,'input','');
    field.dataset.idOrcid = '';
    field.placeholder = '0000-0000-0000-000X';
    field.autocomplete = 'off';
    const selector = add(root,'select','');
    selector.setAttribute('aria-label','Choose a local example');
    const examples = snap.people.slice().sort((a,b)=>Number(b.verified)-Number(a.verified) ||
      b.articles.length-a.articles.length || b.affiliations.length-a.affiliations.length);
    for (const x of examples) add(selector,'option',x.orcid).value = x.orcid;
    function button(label) {
      const b = add(root,'button',label);
      b.type = 'button';
      return b;
    }
    const local = button('Open example');
    local.dataset.idExample = '';
    const live = button('Check public ORCID record');
    add(root,'p','Opening an example stays on this site. A live check sends only the entered iD to pub.orcid.org. The result stays in this tab.');
    const result = add(root,'div','');
    result.dataset.idResult = '';
    result.setAttribute('role','status');
    let generation = 0, registry = null;
    function display(x,when,labels) {
      result.replaceChildren();
      link(result,'https://orcid.org/'+x.orcid,x.orcid);
      const verdict = x.verified ? 'Exact public ORCID record' :
        x.state === 'mismatch' ? 'Returned record does not match or is inactive' : 'Registry unavailable. Identity unresolved';
      add(result,'p', verdict+' · '+when);
      const place = (el,key) => {
        const a = add(el,'a',(labels[key] || key) + ' · ' + key);
        a.href = 'world.html#org/' + encodeURIComponent(key);
      };
      if (x.articles.length) add(result,'h3','Publisher affiliations at publication');
      for (const a of x.articles) {
        const el = add(result,'p',a.year + ' · Author position ' + a.position + ' · ');
        link(el,a.source,a.doi);
        el.append(a.listed === true ? ' · DOI also listed on ORCID' :
          a.listed === false ? ' · No exact public DOI match' : ' · DOI check unavailable');
        for (const r of a.rors) { el.append(' · '); place(el,r); }
      }
      if (!x.verified) return;
      add(result,'h3','Historical affiliations');
      add(result,'p','Public ORCID entries with an explicit identifier in ROR v'+snap.version+'. Check who supplied each assertion. Missing end dates leave current status unknown.');
      if (!x.affiliations.length) add(result,'p','No eligible public entries with an exact ROR match.');
      for (const a of x.affiliations) {
        const p = add(result,'p',(a.start || 'Start unknown')+' to '+(a.end || 'end unknown')+' · ');
        place(p,a.ror);
        p.append(' · ');
        link(p,a.source,a.type+' record');
      }
    }
    local.onclick = () => {
      generation++;
      const row = examples.find(p=>p.orcid === selector.value);
      field.value = row.orcid;
      display(row,snap.checked,snap.labels);
    };
    field.oninput = selector.onchange = () => { generation++; result.replaceChildren(); };
    live.onclick = async () => {
      const id = identifier(field.value), token = ++generation;
      result.replaceChildren();
      if (!id) { result.textContent = 'Check the ORCID format and check digit.'; return; }
      result.textContent = 'Checking the registry and ROR directory…';
      try {
        const res = await fetch(endpoint(id),{headers:{Accept:'application/vnd.orcid+json'},redirect:'error',
          credentials:'omit',cache:'no-store',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(25000)});
        if (!res.ok) throw Error('Unavailable');
        const data = await res.json();
        if (generation !== token) return;
        if (!registry) registry = new Map((await json('organizations.gz')).records.map(r=>[r[0],r[1]]));
        const x = project(id,data,examples.find(x=>x.orcid===id)?.articles||[],registry);
        const labels = Object.fromEntries(x.affiliations.map(a=>[a.ror, registry.get(a.ror)]));
        if (generation === token) display(x,new Date().toISOString().slice(0,10),{...snap.labels,...labels});
      } catch {
        if (generation !== token) return;
        result.textContent = 'The live check could not complete. Identity unresolved. ';
        link(result,'https://orcid.org/'+id,'Check directly at ORCID');
      }
    };
    root.dataset.idReady = '';
    local.dataset.idReady = '';
  }
  return {identifier,endpoint,project,mount};
})();
if (typeof module !== 'undefined') module.exports = FraudIdentities;
