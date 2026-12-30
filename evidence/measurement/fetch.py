"""Download pinned public JATS versions without executing markup. Caches stay local."""
import concurrent.futures as cf
import hashlib
from pathlib import Path
import re
import sys
import time
import urllib.request
from lxml import etree as ET

HERE = Path(__file__).resolve().parent
IDS = HERE / "frame.tsv"

def url(pid):
    assert re.fullmatch(r"PMC[0-9]+",pid)
    return f"https://pmc-oa-opendata.s3.amazonaws.com/{pid}.1/{pid}.1.xml"

def parse(raw, pid):
    tree=ET.fromstring(raw,ET.XMLParser(load_dtd=False,resolve_entities=False,no_network=True))
    if not any((e.text or "").removeprefix("PMC")==pid[3:] for e in tree.xpath(
            './front/article-meta/article-id[@pub-id-type="pmc" or @pub-id-type="pmcid"]')):
        raise ValueError("article ID mismatch")
    return tree

def get(cache, pid, digest):
    out=cache/(pid+".xml")
    if not out.exists():
        with urllib.request.urlopen(url(pid),timeout=25) as f:
            raw=f.read(12_000_001)
        if len(raw)>12_000_000:
            raise ValueError("size limit")
        parse(raw,pid)
        out.write_bytes(raw)
    else:
        raw=out.read_bytes()
    sha=hashlib.sha256(raw).hexdigest()
    if digest and digest!=sha:
        raise ValueError("version drift")
    return sha

def main(dest):
    cache=Path(dest)
    cache.mkdir(exist_ok=True,parents=True)
    rows=[s.partition("\t") for s in IDS.read_text().splitlines()]
    def worker(row):
        pid,_,sha=row
        if sha.startswith("missing"):
            return pid,sha
        for attempt in range(2):
            try:
                return pid,get(cache,pid,sha)
            except Exception as exc:
                reason=str(getattr(exc,"code",type(exc).__name__))
                if reason in ("403","404","ValueError"):
                    break
                time.sleep(2)
        return pid,"missing-"+reason
    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        for pid,sha in pool.map(worker,rows):
            print(pid,sha,sep="\t",flush=True)

if __name__=="__main__":
    main(sys.argv[1])
