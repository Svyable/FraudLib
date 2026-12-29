"""Read-only, paginated ClinicalTrials.gov capture. Keep the output outside the repo."""
import gzip
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = 'https://clinicaltrials.gov/api/v2/'
START, END = '2023-01-01', '2025-12-31'
FIELDS = ('NCTId,LocationCountry,StudyType,OverallStatus,ResultsFirstPostDate,'
          'HasResults,BaselineCharacteristicsModule')


def query(token=None):
    params = {'query.term': 'AREA[StudyType]INTERVENTIONAL AND '
              f'AREA[ResultsFirstPostDate]RANGE[{START},{END}]',
              'filter.overallStatus': 'COMPLETED', 'filter.advanced': 'AREA[HasResults]true',
              'fields': FIELDS, 'sort': 'ResultsFirstPostDate:asc',
              'pageSize': 500, 'countTotal': 'true'}
    if token:
        params['pageToken'] = token
    return BASE + 'studies?' + urlencode(params)


def read(url):
    for attempt in range(5):
        time.sleep(1 if attempt == 0 else 2 ** attempt)
        try:
            req = Request(url, headers={'Accept-Encoding': 'gzip',
                                        'User-Agent': 'FraudLib-registry-audit/1.0'})
            with urlopen(req, timeout=90) as res:
                data = res.read()
                if res.headers.get('Content-Encoding') == 'gzip':
                    data = gzip.decompress(data)
                return data, res.headers.get('Date')
        except (HTTPError, URLError, TimeoutError, EOFError) as err:
            if attempt == 4 or (isinstance(err, HTTPError) and err.code < 500
                                and err.code not in (408, 429)):
                raise


def sha(data):
    return hashlib.sha256(data).hexdigest()


def capture(folder):
    if folder.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError('Use a new private directory outside this repository')
    os.umask(0o077)
    folder.mkdir()
    version = json.loads(read(BASE + 'version')[0])
    pages, seen = [], set()
    token = None
    while True:
        url = query(token)
        body, date = read(url)
        page = json.loads(body)
        count = page['totalCount'] if not pages else page.get('totalCount', total)
        if not pages:
            total = count
        if not page['studies'] or count != total:
            raise ValueError('Inconsistent total or empty page')
        for row in page['studies']:
            key = row['protocolSection']['identificationModule']['nctId']
            if key in seen:
                raise ValueError('Duplicate trial')
            seen.add(key)
        name = f'page-{len(pages)+1:03d}.json.gz'
        (folder / name).write_bytes(gzip.compress(body, compresslevel=2, mtime=0))
        pages.append(dict(name=name, date=date, url=url, rows=len(page['studies']),
                          sha256=sha(body)))
        print(date, name, len(seen), '/', total, flush=True)
        token = page.get('nextPageToken')
        if not token:
            break
    if len(seen) != total or version != json.loads(read(BASE + 'version')[0]):
        raise ValueError('Incomplete capture or source version changed')
    manifest = dict(source='ClinicalTrials.gov', version=version, total=total, pages=pages)
    (folder / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')


if __name__ == '__main__':
    capture(Path(sys.argv[1]))
