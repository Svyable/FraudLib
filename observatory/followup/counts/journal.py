"""Compare publisher HTML with the frozen preprint. Never import remote code."""
import hashlib, re, urllib.request, json
from pathlib import Path
from html.parser import HTMLParser

class Rows(HTMLParser):
    row = None
    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self.row = []
    def handle_data(self, data):
        if self.row is not None:
            self.row.append(data)
    def handle_endtag(self, tag):
        if tag == 'tr' and self.row is not None:
            cells = re.findall(r'\d+\.\d+', ' '.join(self.row))
            if len(cells) == 6:
                self.rows.append(cells)
            self.row = None

url = 'https://link.springer.com/article/10.1007/s10260-026-00861-0/tables/1'
with urllib.request.urlopen(url, timeout=15) as response:
    raw = response.read(4000000)
print(url, hashlib.sha256(raw).hexdigest())
parser = Rows()
parser.rows = []
parser.feed(raw.decode())
if len(parser.rows) != 12:
    raise ValueError('Journal grid unavailable or layout changed. Inspect manually.')
for i, row in enumerate(parser.rows):
    print(i+1, *row)

snapshot = json.loads(Path(__file__).with_name('publisher.json').read_text())
if url != snapshot['source'] or parser.rows != snapshot['rows']:
    raise ValueError('Publisher cells changed. Preserve the snapshot and review the new version.')
print('72 numerical values match the archived extraction.')
