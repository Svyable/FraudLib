"""Read a Wayback CDX JSON response and check local replay bytes, offline."""
import base64
import hashlib
import json
import sys
from pathlib import Path


def inspect(rows, folder):
    for row in rows[1:]:
        r = dict(zip(rows[0], row, strict=True))
        stamp = r["timestamp"]
        if len(stamp) != 14 or not stamp.isascii() or not stamp.isdigit():
            raise ValueError("invalid capture timestamp")
        asset = r["mimetype"].startswith("image/")
        url = ("https://web.archive.org/web/" + stamp +
               ("im_" if asset else "") + "/" + r["original"])
        item = dict(url=url, status=r["statuscode"], digest=r["digest"])
        path = folder / stamp
        if r["statuscode"] != "200":
            item["state"] = "non-200"
        elif not path.is_file():
            item["state"] = "index only"
        else:
            data = path.read_bytes()
            item["sha256"] = hashlib.sha256(data).hexdigest()
            if asset:
                # Wayback uses base32 SHA-1 for CDX payload identifiers.
                digest = base64.b32encode(hashlib.sha1(data).digest()).decode()
                item["state"] = "match" if digest == r["digest"] else "mismatch"
            else:
                item["state"] = "replay only (HTML may be rewritten)"
        yield item


if __name__ == "__main__":
    items = list(inspect(json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2])))
    print(json.dumps(items, indent=2))
    sys.exit(any(i["state"] == "mismatch" for i in items))
