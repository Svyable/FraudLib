#!/usr/bin/env python3
# SPDX-License-Identifier: 0BSD
"""Project public domain Natural Earth outlines into docs/atlas-shapes.json.

python3 -I shapes.py PACKAGE_DIR OUT   PACKAGE_DIR holds countries-110m.json and countries-50m.json
                                       from the npm package world-atlas 2.0.2

Outlines come from the 1:110m file. Points for places too small to draw there come from
the 1:50m file or the short list below. The projection is Equal Earth (Savric, Patterson
and Jenny, 2018), which keeps areas in proportion.
"""
from hashlib import sha256
from math import asin, cos, pi, radians, sin, sqrt
from pathlib import Path
import json
import sys

PINS = {
    'countries-110m.json': '2516c915867c7baf18ddec727aec46c315541a07cfb3d79a6559b05d5e94eee8',
    'countries-50m.json': '04342cdc1e3016bcd7db1630de95684d67b79fe3c8c460321e87aef469502394',
}
WIDTH = 1000
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
M = sqrt(3) / 2
ALIAS = {
    'United States of America': 'US', 'Dem. Rep. Congo': 'CD', 'Dominican Rep.': 'DO', 'Falkland Is.': 'FK',
    'Greenland': 'GL', 'Fr. S. Antarctic Lands': 'TF', 'Timor-Leste': 'TL', "Côte d'Ivoire": 'CI', 'Central African Rep.': 'CF',
    'Congo': 'CG', 'Eq. Guinea': 'GQ', 'eSwatini': 'SZ', 'Solomon Is.': 'SB', 'Czechia': 'CZ', 'W. Sahara': 'EH',
    'Bosnia and Herz.': 'BA', 'Macedonia': 'MK', 'Trinidad and Tobago': 'TT', 'S. Sudan': 'SS', 'Kosovo': 'XK',
    'Anguilla': 'AI', 'Cayman Is.': 'KY', 'Comoros': 'KM', 'Cook Is.': 'CK', 'Faeroe Is.': 'FO', 'Fr. Polynesia': 'PF',
    'St. Vin. and Gren.': 'VC', 'St. Kitts and Nevis': 'KN', 'Brunei': 'BN', 'Macao': 'MO', 'Vanuatu': 'VU', 'Somaliland': '', 'N. Cyprus': '',
}
# Places the source lists apart that have no outline of their own in the 1:50m file.
EXTRA = {'GF': (-53.1, 4.0), 'RE': (55.5, -21.1), 'GP': (-61.5, 16.2), 'MQ': (-61.0, 14.6), 'Gaza Strip': (34.4, 31.4)}


def project(lon, lat):
    t = asin(M * sin(radians(lat)))
    t2 = t * t
    t6 = t2 ** 3
    x = radians(lon) * cos(t) / (M * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)))
    return x, t * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))


XMAX, YTOP, YLOW = project(180, 0)[0], project(0, 84)[1], project(0, -57)[1]
SCALE = WIDTH / (2 * XMAX)
HEIGHT = round((YTOP - YLOW) * SCALE)


def place(lon, lat):
    x, y = project(lon, lat)
    return round((x + XMAX) * SCALE, 1), round((YTOP - y) * SCALE, 1)


def rings(topo):
    """Yield (id, name, [outer ring in degrees, ...]) for each country."""
    sx, sy = topo['transform']['scale']
    tx, ty = topo['transform']['translate']
    arcs = []
    for arc in topo['arcs']:
        x = y = 0
        line = []
        for dx, dy in arc:
            x, y = x + dx, y + dy
            line.append((x * sx + tx, y * sy + ty))
        arcs.append(line)

    def ring(indexes):
        out = []
        for i in indexes:
            line = arcs[i] if i >= 0 else arcs[~i][::-1]
            out += line[1:] if out else line
        return out
    for g in topo['objects']['countries']['geometries']:
        polygons = g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']]
        yield g['properties']['name'], [part for p in polygons for part in cut(ring(p[0]))]


def clip(line, keep, at=180):
    """The part of a ring on one side of a meridian."""
    out = []
    for a, b in zip(line, line[1:] + line[:1]):
        if keep(a[0]):
            out.append(a)
        if keep(a[0]) != keep(b[0]):
            out.append((at, a[1] + (b[1] - a[1]) * (at - a[0]) / (b[0] - a[0])))
    return out


def cut(line):
    """Split a ring that crosses the 180th meridian, as Russia and Fiji do."""
    out, turn = [line[0]], 0
    for (x0, _), (x1, y1) in zip(line, line[1:]):
        turn += 360 if x1 - x0 < -180 else -360 if x1 - x0 > 180 else 0
        out.append((x1 + turn, y1))
    if max(x for x, _ in out) > 180:
        return [clip(out, lambda x: x <= 180), [(x - 360, y) for x, y in clip(out, lambda x: x > 180)]]
    if min(x for x, _ in out) < -180:
        return [clip(out, lambda x: x >= -180, -180), [(x + 360, y) for x, y in clip(out, lambda x: x < -180, -180)]]
    return [line]


def centre(line):
    """Signed area and centroid of a projected ring."""
    area = cx = cy = 0
    for (x0, y0), (x1, y1) in zip(line, line[1:] + line[:1]):
        k = x0 * y1 - x1 * y0
        area += k
        cx += (x0 + x1) * k
        cy += (y0 + y1) * k
    if not area:
        return 0, *line[0]
    return abs(area) / 2, cx / (3 * area), cy / (3 * area)


def path(line):
    out, last = [], None
    for x, y in line:
        p = round(x), round(y)
        if p == last:
            continue
        out.append(f'M{p[0]} {p[1]}' if last is None else f'l{p[0] - last[0]} {p[1] - last[1]}')
        last = p
    return ''.join(out) + 'z' if len(out) > 3 else ''


def main(folder, out, names):
    codes = {**names, **ALIAS}
    raw = {k: (Path(folder) / k).read_bytes() for k in PINS}
    assert {k: sha256(v).hexdigest() for k, v in raw.items()} == PINS, 'a map file differs from the pinned version'
    shapes, points = {}, {}
    for name, parts in rings(json.loads(raw['countries-110m.json'])):
        if name == 'Antarctica':
            continue
        # Drawn at twice the size in whole units, then scaled back by the page.
        d = ''.join(path([(2 * x, 2 * y) for x, y in (place(*p) for p in part)]) for part in parts)
        shapes[codes.get(name, '') or name] = d
    for name, parts in rings(json.loads(raw['countries-50m.json'])):
        code = codes.get(name)
        if code:
            _, x, y = max(centre([place(*p) for p in part]) for part in parts)
            points[code] = [round(x), round(y)]
    points.update({k: [round(v) for v in place(*p)] for k, p in EXTRA.items()})
    result = {
        'source': 'Natural Earth 1:110m and 1:50m, public domain, through the npm package world-atlas 2.0.2',
        'sha256': PINS,
        'projection': 'Equal Earth', 'width': WIDTH, 'height': HEIGHT, 'scale': 2,
        'shapes': dict(sorted(shapes.items())), 'points': dict(sorted(points.items())),
    }
    Path(out).write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print(len(shapes), 'outlines', len(points), 'points', HEIGHT, [n for n in shapes if len(n) != 2])


if __name__ == '__main__':
    here = Path(__file__).resolve().parents[2]
    import gzip
    data = json.loads(gzip.decompress((here / 'docs/observatory-data.gz').read_bytes()))
    main(sys.argv[1], sys.argv[2], {c['name']: c['country'] for c in data['global']['countries']})
