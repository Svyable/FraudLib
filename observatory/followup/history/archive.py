"""Read only the first two members of a pinned public AACT snapshot, with CRC checks."""
import hashlib
import re
import struct
import time
import zlib
from pathlib import Path
from urllib.request import Request, urlopen

URL = ('https://huggingface.co/datasets/Nason/clinicaltrials-database/resolve/'
       'a13dd6121c91b549e207b106118d5ca4fe8cf5b0/20261116_export_ctgov.zip')
SIZE = 2570738325
SNAPSHOT = '2026-11-16'
END = 49010000
BLOCK = 4000000
MEMBERS = [('baseline_counts.txt', 0, 2310306, 3845889036),
           ('baseline_measurements.txt', 2310383, 46692231, 3332934843)]


def chunks(folder, download):
    for i, start in enumerate(range(0, END+1, BLOCK)):
        path = folder / f'range-{i:02d}.deflate'
        stop = min(start + BLOCK - 1, END)
        if download and not path.exists():
            req = Request(URL, headers={'Range': f'bytes={start}-{stop}'})
            with urlopen(req, timeout=120) as res:
                if res.status != 206 or res.headers.get('Content-Range') != f'bytes {start}-{stop}/{SIZE}':
                    raise ValueError('Expected partial content')
                data = res.read()
                if len(data) != stop-start+1:
                    raise ValueError('Incomplete range')
                path.write_bytes(data)
            time.sleep(1)
        b = path.read_bytes()
        if len(b) != stop-start+1:
            raise ValueError('Incorrect range length')
        yield b, dict(start=start, end=stop, sha256=hashlib.sha256(b).hexdigest())


def extract(folder, ids, download=False):
    parts, receipts = zip(*chunks(Path(folder), download))
    archive = b''.join(parts)
    found = {k: {'counts': {}, 'values': {}} for k in ids}
    for name, offset, length, crc in MEMBERS:
        h = struct.unpack_from('<4s5H3L2H', archive, offset)
        if (h[0] != b'PK\x03\x04' or h[3] != 8 or h[6] != crc or h[7] != length or
                archive[offset+30:offset+30+h[-2]].decode() != name):
            raise ValueError('Unexpected archive metadata')
        i = offset + 30 + sum(h[-2:])
        stream = zlib.decompressobj(-15)
        checksum = size = 0
        remainder = b''
        header = None
        for n in range(i, i+length, 262144):
            b = stream.decompress(archive[n:min(n+262144,i+length)])
            size += len(b)
            checksum = zlib.crc32(b, checksum)
            lines = (remainder + b).split(b'\n')
            remainder = lines.pop()
            if header is None:
                header = lines.pop(0).decode().split('|')
            for line in lines:
                if name == 'baseline_measurements.txt' and b'|Age, Continuous|' not in line:
                    continue
                fields = line.split(b'|', 2)
                if len(fields) < 3 or not re.fullmatch(b'NCT[0-9]{8}', fields[1]):
                    continue
                key = fields[1].decode()
                if key not in found:
                    continue
                cols = line.decode().rstrip('\r').split('|')
                if len(cols) != len(header):
                    raise ValueError('Ambiguous archive row')
                row = dict(zip(header, cols))
                group = row['ctgov_group_code']
                data = found[key]
                if name == 'baseline_counts.txt':
                    if row['units'] != 'Participants' or row['scope'] != 'overall':
                        continue
                    if group in data['counts']:
                        raise ValueError('Duplicate denominator')
                    data['counts'][group] = int(row['count'])
                elif row['title'] == 'Age, Continuous' and row['param_type'] == 'MEAN' and row['units'].lower() in ('year', 'years'):
                    if group in data['values']:
                        raise ValueError('Duplicate mean')
                    data['values'][group] = [row['param_value'], row['dispersion_type'], row['dispersion_value']]
        if not stream.eof or size != h[8] or checksum != crc or remainder.strip():
            raise ValueError('Incomplete or corrupted archive member')
    return found, dict(url=URL, snapshot=SNAPSHOT, ranges=receipts)
