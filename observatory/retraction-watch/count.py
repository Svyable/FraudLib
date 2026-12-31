# Recompute counts.json from a downloaded retraction_watch.csv:
#   python3 count.py retraction_watch.csv
# The input is the Crossref / Retraction Watch snapshot pinned in sources.json.
import csv, hashlib, json, sys, collections

path = sys.argv[1]
h = hashlib.sha256()
with open(path, 'rb') as f:
    for chunk in iter(lambda: f.read(1 << 20), b''):
        h.update(chunk)

n = 0
nature = collections.Counter()
nature_by_retracted = collections.Counter()
distinct_records = set()
distinct_orig_doi = set()
distinct_ret_doi = set()
paywalled = collections.Counter()
years = collections.Counter()
with open(path, newline='', encoding='utf-8', errors='replace') as f:
    r = csv.DictReader(f)
    fields = r.fieldnames
    for row in r:
        n += 1
        distinct_records.add(row['Record ID'])
        nat = (row['RetractionNature'] or '').strip()
        nature[nat] += 1
        if row['OriginalPaperDOI']:
            distinct_orig_doi.add(row['OriginalPaperDOI'].strip().lower())
        if row['RetractionDOI']:
            distinct_ret_doi.add(row['RetractionDOI'].strip().lower())
        paywalled[(row['Paywalled'] or '').strip()] += 1

out = {
    'file': 'retraction_watch.csv',
    'sha256': h.hexdigest(),
    'rows': n,
    'distinct_record_ids': len(distinct_records),
    'distinct_original_paper_dois': len(distinct_orig_doi),
    'distinct_notice_dois': len(distinct_ret_doi),
    'by_retraction_nature': dict(nature.most_common()),
    'paywalled_values': dict(paywalled.most_common()),
    'columns': fields,
}
print(json.dumps(out, indent=1))
