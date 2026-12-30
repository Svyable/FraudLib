// SPDX-License-Identifier: 0BSD
'use strict';
globalThis.FraudAccountability = (() => {
  const documents = [
    ['00py81415','training','2019-03-25','Reported measure',
      'Duke reported mandatory research conduct training for research personnel in its medical school. Campus-wide rollout was still underway.',
      'https://today.duke.edu/2019/03/duke-and-us-government-reach-settlement'],
    ['00py81415','oversight','2019-08-07','Announcement',
      'Duke announced a research vice president to lead a university-wide research office.',
      'https://today.duke.edu/2019/08/carin-named-new-vice-president-research-university-wide-responsibilities'],
    ['056d84691','plan','2016-10-31','Plan',
      'Karolinska Institutet published its board’s direction to implement a plan following the Heckscher inquiry.',
      'https://news.ki.se/after-the-heckscher-inquiry-kis-action-plan'],
    ['056d84691','reporting','2025-08-15','Reported measure',
      'Karolinska Institutet describes a scientific ombudsman and more accessible anonymous reporting. The date marks a page update.',
      'https://news.ki.se/news-archive/the-macchiarini-case-timeline/the-macchiarini-case-has-changed-ki'],
    ['00f54p054','committee','2022-12-02','Announcement',
      'Stanford announced a special committee to assess questions about published research.',
      'https://news.stanford.edu/stories/2022/12/statement-stanford-board-chair-jerry-yang'],
    ['00f54p054','review','2023-07-19','Review release',
      'Stanford published the outcome. The panel did not find personal misconduct by the president. The statement also identifies issues requiring correction.',
      'https://boardoftrustees.stanford.edu/news/board-trustees-statement-release-report-and-announcements']
  ];
  function day(s) {
    const ms = Date.parse(s);
    return /^\d{4}-\d{2}-\d{2}$/.test(s) && Number.isFinite(ms)
      && new Date(ms).toISOString().slice(0,10) === s ? ms / 86400000 : null;
  }
  function lag(start, end) {
    const b = day(end);
    if (b === null) return null;
    if (/^\d{4}$/.test(start)) {
      const first = day(start+'-01-01'), last = day(start+'-12-31');
      if (first === null || last === null || first > b) return null;
      return [Math.max(0,b-last), b-first];
    }
    const a = day(start);
    return a !== null && a <= b ? [b-a,b-a] : null;
  }
  function median(values) {
    const v = values.slice().sort((a,b)=>a-b);
    return v.length ? (v[Math.floor(v.length/2)] + v[Math.floor((v.length-1)/2)])/2 : null;
  }
  const doiURL = key => 'https://doi.org/'+key.split('/').map(encodeURIComponent).join('/');
  function profiles({registry,catalog,dates}) {
    if (!dates || dates.revision !== catalog.revision) throw Error('Missing or mixed date sources');
    const byID = new Map();
    function ensure(key) {
      if (!byID.has(key)) byID.set(key,{key,records:[]});
      return byID.get(key);
    }
    const seen = new Set();
    for (const [doi,work,orgs,events] of catalog.rows) {
      for (const [id,kind,when,notice,journal,pmid,np] of events) {
        if (seen.has(id) || !Object.hasOwn(dates.dates,id)) throw Error('Duplicate or unverified event');
        seen.add(id);
        const rec = {id:'rw-'+id, label:kind+' · '+(when || 'Date uncertain')+' · '+doi,
          url:doiURL(notice), doi, work, kind, when, notice, journal, pmid, np,
          published:dates.dates[id] || null};
        for (const key of new Set(orgs)) ensure(key).records.push(rec);
      }
    }
    for (const [key,id,when,kind,text,url] of documents) {
      ensure(key).records.push({id:'public-'+id, label:kind+' · '+when+' · '+text,
        url, when, kind, text});
    }
    for (const [id,name,locations] of registry.records) {
      const profile = byID.get(id);
      if (!profile) continue;
      profile.name = name;
      profile.locations = locations.map(r=>r[0]).join(' / ');
    }
    const items = [...byID.values()];
    for (const x of items) {
      if (!x.name) throw Error('Missing ROR record');
      x.records.sort((a,b)=>String(b.when).localeCompare(String(a.when)) || a.id.localeCompare(b.id));
    }
    return items.sort((a,b)=>a.name.localeCompare(b.name));
  }
  function monitor(data) {
    return profiles(data).map(({key,name,records})=>({key,name,records:records.map(r=>{
      // Date enrichment can be offline on a particular build. A missing enrichment is not a new event.
      const {published,...item} = r;
      return item;
    })}));
  }
  function summarize(records) {
    const notices = records.filter(r=>r.doi);
    const disclosures = records.filter(r=>r.text);
    const corrections = notices.filter(r=>r.kind === 'Correction');
    const valid = corrections.map(r=>lag(r.published,r.when)).filter(Boolean);
    return {
      notices:notices.length, works:new Set(notices.map(r=>r.doi)).size,
      reinstated:notices.filter(r=>r.kind === 'Reinstatement').length,
      dual:notices.filter(r=>r.pmid && r.np && r.pmid !== r.np).length,
      disclosures:disclosures.length, implemented:disclosures.filter(r=>r.kind === 'Reported measure').length,
      corrections:corrections.length, timed:valid.length,
      median:valid.length ? [median(valid.map(v=>v[0])),median(valid.map(v=>v[1]))] : null
    };
  }
  const days = value => !value ? 'unavailable' :
    (value[0] === value[1] ? value[0] : value.join('–'))+' days';
  const fold = s => String(s).toLowerCase().normalize('NFKD').replace(/\p{M}/gu,'').trim();
  function render(el,data) {
    const items = profiles(data);
    el.replaceChildren();
    function add(parent,tag,text) {
      const n = document.createElement(tag);
      n.textContent = text;
      parent.append(n);
      return n;
    }
    function link(parent,url,text) {
      const n = add(parent,'a',text);
      n.href = url;
      n.target = '_blank';
      n.rel = 'noopener noreferrer';
      parent.append(' ');
    }
    add(el,'h2','Corrections and public responses');
    add(el,'p',items.length.toLocaleString('en-US')+' organizations with linked records · '+
      data.catalog.rows.length.toLocaleString('en-US')+' selected articles · OpenAlex check '+data.catalog.checked+
      ' · '+data.catalog.failed+' failed batches.');
    add(el,'p','A publication date starts the correction clock. It does not tell us when an institution learned of a problem. Affiliations can overlap. No responsibility or eligibility follows from these records.');
    const search = add(add(el,'label','Institution, ROR or DOI '),'input','');
    search.type = 'search';
    const filter = add(add(el,'label','Evidence '),'select','');
    for (const [v,t] of [['responses','Public responses'],['all','All linked institutions'],['Correction','Correction'],['Reinstatement','Reinstatement']]) {
      add(filter,'option',t).value = v;
    }
    const count = add(el,'p','');
    count.setAttribute('role','status');
    const choices = add(el,'div','');
    const panel = add(el,'div','');
    const method = add(el,'details','');
    add(method,'summary','What the dates and coverage mean');
    add(method,'p','Intervals use calendar days from catalog publication to each correction notice. We omit missing and reversed dates. Year-only dates bound the delay from December 31 to January 1 of that publication year, with a zero lower limit. Median bounds use each endpoint separately. Different notices can refer to the same article.');
    add(method,'p','Public response counts cover a hand-reviewed sample of documents from three institutions. Dates refer to publications or page updates. Announced plans are separate from measures the institution reports putting in place. These measures have no independent effectiveness assessment. They are separate from the papers listed here.');
    add(method,'p','Distinct article and notice PMIDs measure index coverage only. Missing documents do not imply silence. Check the publisher and the office concerned for later updates.');
    link(method,'https://gitlab.com/crossref/retraction-watch-data/-/commit/'+data.catalog.revision,'Retraction Watch via Crossref');
    link(method,'world.html','Directory and coverage');
    link(method,'accountability.json','Date evidence');
    function profile(x) {
      panel.replaceChildren();
      add(panel,'h3',x.name+' · '+x.locations);
      link(panel,'https://ror.org/'+x.key,'ROR '+x.key);
      link(panel,'world.html#org/'+x.key,'Affiliation records');
      link(panel,'monitor.html#watch/'+x.key,'Watch changes');
      link(panel,'monitor.html#references/'+x.key,'Grant references');
      const m = summarize(x.records);
      add(panel,'p','Median publication to correction · '+days(m.median)+' · '+m.timed+' of '+m.corrections+' corrections timed.');
      add(panel,'p',m.works+' article DOIs · '+m.notices+' editorial notices · '+m.reinstated+' reinstatements · '+m.dual+' notices with distinct article and notice PMIDs.');
      add(panel,'h4','Institutional disclosures');
      add(panel,'p',m.disclosures ? m.disclosures+' sampled documents · '+m.implemented+' reporting measures in place. Each date is a disclosure or update. These documents are independent of the article sample.' :
        'Public response documents have not been reviewed for this organization.');
      for (const r of x.records.filter(r=>r.text)) {
        const p = add(panel,'p','');
        link(p,r.url,r.when+' · '+r.kind);
        p.append(r.text);
      }
      add(panel,'h4','Publication history');
      for (const r of x.records.filter(r=>r.doi)) {
        const box = add(panel,'p',r.kind+' · '+(r.when || 'Date uncertain')+' · '+r.journal+' ');
        if (r.kind === 'Correction') box.append('Published '+(r.published || 'date unknown')+' · delay '+days(lag(r.published,r.when))+' ');
        link(box,doiURL(r.doi),r.doi);
        link(box,r.url,'Notice');
        link(box,'https://openalex.org/'+r.work,'Affiliation');
        link(box,'network.html#notice-'+r.id.slice(3),'Catalog');
      }
    }
    function show() {
      const q = fold(search.value).replace(/^https?:\/\/(?:ror|doi)\.org\//,'');
      const match = items.filter(x=>(filter.value === 'all' ||
        x.records.some(r=>filter.value === 'responses' ? r.text : r.kind === filter.value)) &&
        (fold(x.name+' '+x.key).includes(q) || x.records.some(r=>r.doi && (r.doi.includes(q) || r.notice.includes(q)))));
      count.textContent = match.length ? match.length+' matching profiles. Select an institution to review all its sampled records.' :
        'No match in this selection. Check the directory for wider coverage.';
      choices.replaceChildren();
      panel.replaceChildren();
      let n = 0;
      function page() {
        for (const x of match.slice(n,n+12)) {
          const b = add(choices,'button',x.name+' · '+x.key);
          b.type = 'button';
          b.onclick = ()=>{profile(x);panel.tabIndex=-1;panel.focus()};
          choices.append(' ');
        }
        n += 12;
        if (n < match.length) {
          const b = add(choices,'button','Show more institutions');
          b.type = 'button';
          b.onclick = ()=>{b.remove();page()};
        }
      }
      page();
      if (match.length) profile(match[0]);
    }
    search.oninput = ()=>{filter.value='all';show()};
    filter.onchange = show;
    show();
  }
  return {render,monitor,profiles,summarize,lag};
})();
if (typeof module !== 'undefined') module.exports = globalThis.FraudAccountability;
