# SPDX-License-Identifier: 0BSD
"""Independently replay the selected XML pairs without publishing source text."""
from collections import Counter
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

from hashlib import sha256
if __package__:
    from .links import _fetch
else:
    from links import _fetch


def replay(data):
    tally = Counter()
    for batch in data['batches']:
        raw = _fetch(batch['ids'])
        root = ElementTree.fromstring(raw)
        dois = {paper.findtext('MedlineCitation/PMID'): sorted({
            e.text.lower().strip() for e in paper.findall(
                './PubmedData/ArticleIdList/ArticleId[@IdType="doi"]') if e.text})
                for paper in root.findall('PubmedArticle')}
        refs = {}
        for citation in root.findall('./PubmedArticle/MedlineCitation'):
            pmid = citation.findtext('PMID')
            if pmid in refs or pmid not in batch['ids']:
                raise ValueError('Nonunique or unexpected PMID')
            refs[pmid] = [(node.findtext('PMID'), node.get('RefType'))
                          for node in citation.findall('./CommentsCorrectionsList/CommentsCorrections')]
        tally['identical XML batches'] += int(sha256(raw).hexdigest() == batch['sha256'])
        for a, n, kind, left, right, ad, nd in batch['pairs']:
            if a not in refs or n not in refs:
                tally['unavailable'] += 1
                continue
            actual = [sorted({ref for target, ref in refs[p] if target == q})
                      for p, q in [(a, n), (n, a)]]
            if actual != [left, right] or [dois[a], dois[n]] != [ad, nd]:
                print('Recheck', a, n, kind)
                tally['changed'] += 1
            else:
                tally['same directed fields'] += 1
    print(dict(tally))
    return tally


if __name__ == '__main__':
    if sys.argv[1:] != ['--fetch']:
        raise SystemExit('Pass --fetch to request the stored public PMID batches from NLM.')
    result = replay(json.loads(Path(__file__).with_name('relations.json').read_bytes()))
    if result['unavailable'] or result['changed']:
        raise SystemExit('Reconcile current and historical metadata before updating the snapshot.')
