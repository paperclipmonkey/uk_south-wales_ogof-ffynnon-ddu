"""The 3D view: Ogof Ffynnon Ddu in 3D beneath the ground surface.

    python3 -m tools.model3d      # writes site/3d/ (index.html, scene.json, terrain.bin, ...)

Reads the centreline and stations from data/OFDCPT.3d (SWCC's processed
centreline of the whole cave) and names from data/names.json. The
centreline also goes in as a graph, which the page finds routes through. The
ground is the Welsh Government's 1 m LiDAR terrain model (2020-22),
fetched once tile by tile and kept, averaged, in lidar/. The satellite
imagery is loaded by the page itself, from Esri.

With CHROMIUM set to a Chrome or Chromium binary it also saves a
preview.png.
"""
import argparse
import array
import datetime
import gzip
import heapq
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import urllib.parse
import urllib.request
import zlib

from tools.model3d.formats import read_3d, read_tiff

HERE = os.path.dirname(os.path.abspath(__file__))
SURVEY = 'data/OFDCPT.3d'
NAMES = 'data/names.json'
# OFDCPT.3d has full National Grid coordinates
SO = (0, 0)
SNAP = 15         # metres: an entrance further than this from the surveyed cave can't be routed to
# The Welsh Government's LiDAR tile catalogue: 1 km tiles, each with a link
# to its 1 m DTM as a GeoTIFF.
WFS = ('https://datamap.gov.wales/geoserver/ows?service=WFS&version=2.0.0&request=GetFeature'
       '&typeNames=geonode:welsh_government_lidar_tile_catalogue_2020_2023&outputFormat=application/json'
       '&bbox={e0},{n0},{e1},{n1},EPSG:27700')
UA = 'caves-wales-ofd 3D view'
MARGIN = 250      # metres of ground around the cave
STEP = 4          # metres between terrain samples in the model (a multiple of the 1 m LiDAR)
TILE = 1000       # the LiDAR tiles are 1 km squares


# -- the ground -----------------------------------------------------------------------

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    return urllib.request.urlopen(req, timeout=180).read()


def lidar(e0, n0, e1, n1, cache='lidar'):
    """Ground heights over a National Grid box, every STEP metres from the
    top-left corner, as (columns, rows, heights in centimetres, 0 where
    there is no LiDAR). Fetched from the Welsh Government the first time,
    1 km tile by tile, and kept averaged."""
    w, h = (e1 - e0) // STEP, (n1 - n0) // STEP
    f = os.path.join(cache, f'dtm-{e0}-{n0}-{e1}-{n1}-{STEP}m.u16.gz')
    if not os.path.exists(f):
        total, count = array.array('d', bytes(8 * w * h)), array.array('H', bytes(2 * w * h))
        tiles = json.loads(get(WFS.format(e0=e0, n0=n0, e1=e1, n1=n1)))['features']
        for k, t in enumerate(tiles):
            link = t['properties']['dtm_link']
            url = link if link.startswith('http') else 'https://' + urllib.parse.quote(link)
            print(f'fetching LiDAR tile {t["properties"]["british_gr"]} ({k + 1} of {len(tiles)})', file=sys.stderr)
            tw, th, v, (x0, y0), px = read_tiff(get(url))
            if px != 1.0:
                raise ValueError(f'unexpected LiDAR pixel size {px} m in {url}')
            x0, y0 = round(x0), round(y0)
            for r in range(th):
                j = (n1 - (y0 - r)) // STEP        # the model row this LiDAR row falls in
                if not 0 <= j < h:
                    continue
                row = r * tw
                for c in range(tw):
                    i = (x0 + c - e0) // STEP
                    z = v[row + c]
                    if 0 <= i < w and z > -1000:
                        total[j * w + i] += z
                        count[j * w + i] += 1
        out = array.array('H', (round(t / n * 100) if n else 0 for t, n in zip(total, count)))
        if sys.byteorder != 'little':
            out.byteswap()
        os.makedirs(cache, exist_ok=True)
        with gzip.open(f, 'wb') as g:
            g.write(out.tobytes())
    raw = array.array('H', gzip.open(f).read())
    if sys.byteorder != 'little':
        raw.byteswap()
    return w, h, raw


# -- National Grid to lat/long ----------------------------------------------------------

def grid_to_ll(e, n):
    """OSGB36 National Grid to WGS84 lat/long (degrees), by the Ordnance
    Survey's formulae and a Helmert shift: good to a few metres, and the
    caller corrects what is left with the entrance's OSTN15 position."""
    a, b, f0 = 6377563.396, 6356256.909, 0.9996012717
    lat0, lon0, e0, n0 = math.radians(49), math.radians(-2), 400000, -100000
    e2 = 1 - b * b / (a * a)
    nn = (a - b) / (a + b)
    lat, m = lat0, 0
    while abs(n - n0 - m) >= 1e-5:
        lat += (n - n0 - m) / (a * f0)
        m = b * f0 * ((1 + nn + 1.25 * nn ** 2 + 1.25 * nn ** 3) * (lat - lat0)
                      - (3 * nn + 3 * nn ** 2 + 21 / 8 * nn ** 3) * math.sin(lat - lat0) * math.cos(lat + lat0)
                      + (15 / 8 * nn ** 2 + 15 / 8 * nn ** 3) * math.sin(2 * (lat - lat0)) * math.cos(2 * (lat + lat0))
                      - 35 / 24 * nn ** 3 * math.sin(3 * (lat - lat0)) * math.cos(3 * (lat + lat0)))
    s, c, t = math.sin(lat), math.cos(lat), math.tan(lat)
    nu = a * f0 / math.sqrt(1 - e2 * s * s)
    rho = a * f0 * (1 - e2) / (1 - e2 * s * s) ** 1.5
    eta2 = nu / rho - 1
    de = e - e0
    lat = (lat - t / (2 * rho * nu) * de ** 2
           + t / (24 * rho * nu ** 3) * (5 + 3 * t * t + eta2 - 9 * t * t * eta2) * de ** 4
           - t / (720 * rho * nu ** 5) * (61 + 90 * t * t + 45 * t ** 4) * de ** 6)
    lon = (lon0 + de / (c * nu)
           - de ** 3 / (6 * c * nu ** 3) * (nu / rho + 2 * t * t)
           + de ** 5 / (120 * c * nu ** 5) * (5 + 28 * t * t + 24 * t ** 4)
           - de ** 7 / (5040 * c * nu ** 7) * (61 + 662 * t * t + 1320 * t ** 4 + 720 * t ** 6))
    # Airy 1830 to GRS80 through Cartesian coordinates
    s, c = math.sin(lat), math.cos(lat)
    nu = a / math.sqrt(1 - e2 * s * s)
    x, y, z = nu * c * math.cos(lon), nu * c * math.sin(lon), nu * (1 - e2) * s
    tx, ty, tz, sc = 446.448, -125.157, 542.060, -20.4894e-6
    rx, ry, rz = (math.radians(v / 3600) for v in (0.1502, 0.2470, 0.8421))
    x, y, z = (tx + (1 + sc) * x - rz * y + ry * z,
               ty + rz * x + (1 + sc) * y - rx * z,
               tz - ry * x + rx * y + (1 + sc) * z)
    a2, b2 = 6378137.0, 6356752.3141
    e2 = 1 - b2 * b2 / (a2 * a2)
    p = math.hypot(x, y)
    lat = math.atan2(z, p * (1 - e2))
    for _ in range(10):
        lat = math.atan2(z + e2 * a2 / math.sqrt(1 - e2 * math.sin(lat) ** 2) * math.sin(lat), p)
    return math.degrees(lat), math.degrees(math.atan2(y, x))


def mercator(lat, lon):
    """Web Mercator, as a fraction of the world (0..1 across and down)."""
    s = math.sin(math.radians(lat))
    return (lon + 180) / 360, 0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)


def fit_affine(pairs):
    """Least-squares (u, v) = A (1, x, y) over (x, y) -> (u, v) pairs."""
    m = [[0.0] * 3 for _ in range(3)]
    ru, rv = [0.0] * 3, [0.0] * 3
    for (x, y), (u, v) in pairs:
        r = (1.0, x, y)
        for i in range(3):
            ru[i] += r[i] * u
            rv[i] += r[i] * v
            for j in range(3):
                m[i][j] += r[i] * r[j]

    def solve(rhs):
        a = [row[:] + [rhs[i]] for i, row in enumerate(m)]
        for i in range(3):
            p = max(range(i, 3), key=lambda k: abs(a[k][i]))
            a[i], a[p] = a[p], a[i]
            for k in range(3):
                if k != i:
                    f = a[k][i] / a[i][i]
                    a[k] = [x - f * y for x, y in zip(a[k], a[i])]
        return [a[i][3] / a[i][i] for i in range(3)]
    return solve(ru) + solve(rv)


# -- the scene ------------------------------------------------------------------------

def grid_ref(e, n):
    """A National Grid reference with its letters, to the metre: SN 86357 15878."""
    e1, n1 = int(e // 100000), int(n // 100000)
    l1 = (19 - n1) - (19 - n1) % 5 + (e1 + 10) // 5
    l2 = (19 - n1) * 5 % 25 + e1 % 5
    letter = lambda i: chr(ord('A') + i + (i > 7))      # no I
    e, n = round(e), round(n)
    return f'{letter(l1)}{letter(l2)} {e % 100000:05d} {n % 100000:05d}'


def main_part(g, dry=False):
    """The nodes of the largest connected part of the graph (dry: without
    going through a sump)."""
    n = len(g['stn'])
    adj = [[] for _ in range(n)]
    e, wet = g['edges'], set(g.get('wet', ()))
    for k in range(0, len(e), 2):
        if dry and e[k] in wet and e[k + 1] in wet:
            continue
        adj[e[k]].append(e[k + 1])
        adj[e[k + 1]].append(e[k])
    seen, best = [False] * n, []
    for s in range(n):
        if seen[s]:
            continue
        part, todo, seen[s] = [], [s], True
        while todo:
            i = todo.pop()
            part.append(i)
            for j in adj[i]:
                if not seen[j]:
                    seen[j] = True
                    todo.append(j)
        if len(part) > len(best):
            best = part
    return best

def load_names():
    """data/names.json: entrances by station, places by station (the names
    on SWCC's drawn survey), and passage names by survey or by station code."""
    return json.load(open(NAMES, encoding='utf-8'))


PLACE_R, PLACE_DZ = 25, 15     # metres: how near a place a station takes its name
AVOID = 20                      # names.json's avoid: a leg to or from one of its stations counts as this many times as far


def namer(names, stations):
    """station name -> passage name, or None: by its top-level survey, else
    the nearest place on the drawn survey (within PLACE_R across and
    PLACE_DZ up or down), else by the pattern of its code."""
    surveys = names.get('surveys', {})
    codes = [(re.compile(k), v) for k, v in names.get('codes', {}).items()]
    where = {n: p for n, p, f in stations if n}
    cells = {}
    for t, k in names.get('places', {}).items():
        if k in where:
            p = where[k]
            cells.setdefault((p[0] // PLACE_R, p[1] // PLACE_R), []).append((t, p))
    near = {}

    def place(n):
        if n not in near:
            p, best = where.get(n), None
            if p:
                cx, cy = p[0] // PLACE_R, p[1] // PLACE_R
                for t, q in (x for i in (-1, 0, 1) for j in (-1, 0, 1) for x in cells.get((cx + i, cy + j), ())):
                    d = math.hypot(p[0] - q[0], p[1] - q[1])
                    if d <= PLACE_R and abs(p[2] - q[2]) <= PLACE_DZ and (best is None or d < best[0]):
                        best = (d, t)
            near[n] = best and best[1]
        return near[n]

    def name(n):
        t = surveys.get(n.split('.')[0])
        return t or place(n) or next((v for r, v in codes if r.search(n)), None)
    return name


def place_names(stations, name, at=None):
    """One label per passage name: a place at its own station (at: {name:
    station}), any other name at the station nearest the middle of all its
    stations."""
    at = at or {}
    where = {n: p for n, p, f in stations if n}
    by = {}
    for n, p, f in stations:
        t = n and name(n)
        if t and not f & 1:
            by.setdefault(t, []).append(p)
    out = []
    for t, ps in by.items():
        if at.get(t) in where:
            out.append((t, *where[at[t]]))
            continue
        mx, my = sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps)
        p = min(ps, key=lambda p: math.hypot(p[0] - mx, p[1] - my))
        out.append((t, *p))
    return out


def graph(legs, stations, name, rel, sumps=(), avoid=()):
    """The centreline as a graph for the page's routes. Stations at the same
    place are one node (the old .3d file has no equates, only shared
    positions). Each node has a station name and, where its survey has
    one, a passage name."""
    key = lambda p: (round(p[0] * 100), round(p[1] * 100), round(p[2] * 100))
    index, pos, edges = {}, [], set()

    def node(p):
        k = key(p)
        if k not in index:
            index[k] = len(index)
            pos.extend(rel(p))
        return index[k]
    for a, b, f in legs:
        if f & 7:                       # surface, duplicate, splay
            continue
        i, j = node(a), node(b)
        if i != j:
            edges.add((min(i, j), max(i, j)))
    stn, passage, survey = [''] * len(index), [-1] * len(index), [-1] * len(index)
    plist = sorted({t for n, p, f in stations if n and (t := name(n))})
    slist = sorted({n.split('.')[0] for n, p, f in stations if '.' in n})
    pidx, sidx = {t: i for i, t in enumerate(plist)}, {t: i for i, t in enumerate(slist)}
    for n, p, f in sorted(stations, key=lambda s: len(s[0])):
        i = index.get(key(p))
        if i is None or not n:
            continue
        if not stn[i]:
            stn[i] = n
            survey[i] = sidx.get(n.split('.')[0], -1)
        t = name(n)
        if t and passage[i] < 0:
            passage[i] = pidx[t]
    wet = sorted(i for i, n in enumerate(stn) if n.split('.')[0] in sumps)
    shun = sorted({index[key(p)] for n, p, f in stations if n in avoid and key(p) in index})
    return {'pos': pos, 'edges': [v for e in sorted(edges) for v in e], 'stn': stn,
            'passage': passage, 'passages': plist, 'survey': survey, 'surveys': slist, 'wet': wet, 'avoid': shun}


def ways(g, nm, at):
    """The usual ways through the cave (names.json: each a chain of places
    or entrances), as the nodes along them, the shortest dry way from each
    place in a chain to the next. The routes keep to them where they can."""
    pos = [g['pos'][i:i + 3] for i in range(0, len(g['pos']), 3)]
    adj = [[] for _ in pos]
    wet, shun = set(g['wet']), set(g.get('avoid', ()))
    e = g['edges']
    for k in range(0, len(e), 2):
        a, b = e[k], e[k + 1]
        if not (a in wet and b in wet):
            d = math.dist(pos[a], pos[b]) * (AVOID if a in shun or b in shun else 1)
            adj[a].append((b, d)); adj[b].append((a, d))
    station = {**nm.get('places', {}), **{t: k for k, t in nm.get('entrances', {}).items()}}

    def node(t):
        if station.get(t) not in at:
            print(f'no place {t!r} for a way', file=sys.stderr)
            return None
        p = at[station[t]]
        return min(range(len(pos)), key=lambda i: math.dist(pos[i], p))

    def path(a, b):
        dist, prev, q = {a: 0}, {}, [(0, a)]
        while q:
            d, u = heapq.heappop(q)
            if u == b:
                break
            if d > dist[u]:
                continue
            for v, c in adj[u]:
                if d + c < dist.get(v, math.inf):
                    dist[v], prev[v] = d + c, u
                    heapq.heappush(q, (d + c, v))
        if b not in dist:
            return []
        out = [b]
        while out[-1] != a:
            out.append(prev[out[-1]])
        return out
    on = set()
    for chain in nm.get('ways', []):
        ns = [node(t) for t in chain]
        for a, b in zip(ns, ns[1:]):
            if a is not None and b is not None:
                on.update(path(a, b))
    return sorted(on)


def build(out_dir, chromium=None):
    legs, stations = read_3d(SURVEY)
    cave = [p for a, b, f in legs if not f & 1 for p in (a, b)]
    xs, ys, zs = zip(*cave)

    # the ground: the cave's extent plus a margin, on a 100 m grid (so the
    # model's cells line up with the 1 m LiDAR tiles)
    e0 = int(math.floor((min(xs) + SO[0] - MARGIN) / 100) * 100)
    e1 = int(math.ceil((max(xs) + SO[0] + MARGIN) / 100) * 100)
    n0 = int(math.floor((min(ys) + SO[1] - MARGIN) / 100) * 100)
    n1 = int(math.ceil((max(ys) + SO[1] + MARGIN) / 100) * 100)
    tw, th, heights = lidar(e0, n0, e1, n1)
    # the scene's origin: the middle of the ground, in survey coordinates
    ox, oy = (e0 + e1) / 2 - SO[0], (n0 + n1) / 2 - SO[1]

    # georeference for the imagery: survey x, y (from the origin) to Web Mercator
    pairs = []
    for i in range(5):
        for j in range(5):
            x, y = e0 + (e1 - e0) * i / 4, n0 + (n1 - n0) * j / 4
            pairs.append(((x - SO[0] - ox, y - SO[1] - oy), mercator(*grid_to_ll(x, y))))
    merc = fit_affine(pairs)

    def r(v):
        return round(v, 2)

    def rel(p):
        return [r(p[0] - ox), r(p[1] - oy), r(p[2])]

    kinds = {'legs': [], 'duplicates': [], 'splays': [], 'surface': []}
    for a, b, f in legs:
        k = 'surface' if f & 1 else 'splays' if f & 4 else 'duplicates' if f & 2 else 'legs'
        kinds[k] += rel(a) + rel(b)

    nm = load_names()
    name = namer(nm, stations)
    g = graph(legs, stations, name, rel, set(nm.get('sumps', ())), {k for k in nm.get('avoid', {}) if not k.startswith('_')})
    g['way'] = ways(g, nm, {n: rel(p) for n, p, f in stations if n})
    names = [{'t': t, 'p': rel((x, y, z))} for t, x, y, z in place_names(stations, name, nm.get('places'))]
    # the sumps: each is a place at its dry end (where it meets the dry cave
    # nearest its middle), and places only beyond a sump aren't places to go
    gpos = lambda i: g['pos'][3 * i:3 * i + 3]
    dry, wet = set(main_part(g, dry=True)), set(g['wet'])
    edges = g['edges']
    ends = {i for k in range(0, len(edges), 2) for i, j in ((edges[k], edges[k + 1]), (edges[k + 1], edges[k]))
            if i in wet and j in dry and j not in wet}
    for n in names:
        i = min(range(len(g['stn'])), key=lambda i: math.dist(gpos(i), n['p']))
        if i in wet and ends:
            sv = g['stn'][i].split('.')[0]
            near = [j for j in ends if g['stn'][j].split('.')[0] == sv] or list(ends)
            n['p'] = gpos(min(near, key=lambda j: math.dist(gpos(j), n['p'])))
        elif i not in dry:
            n['apart'] = True
    # the entrances, in the order in names.json; those that join the
    # surveyed cave (in its largest connected part) can be routed to
    where = {n: p for n, p, f in stations}
    main = main_part(g)
    ents = []
    for k, t in nm.get('entrances', {}).items():
        if k not in where:
            print(f'no station {k!r} for the entrance {t!r}', file=sys.stderr)
            continue
        p = rel(where[k])
        i = min(main, key=lambda i: math.dist(gpos(i), p))
        e = {'t': t, 'p': p, 'entrance': True}
        if math.dist(gpos(i), p) > SNAP:
            e['apart'] = True
        ents.append(e)
    names = ents + names
    ent = where[next(iter(nm['entrances']))]

    length = sum(math.dist(a, b) for a, b, f in legs if not f & 7)
    hs = [v / 100 for v in heights if v]
    scene = {
        'title': 'Ogof Ffynnon Ddu',
        'subtitle': 'Penwyllt, Upper Swansea Valley',
        'built': datetime.date.today().isoformat(),
        'origin': [ox + SO[0], oy + SO[1]],
        'grid_ref': grid_ref(ent[0] + SO[0], ent[1] + SO[1]),
        'stats': {'length': round(length), 'depth': round(max(zs) - min(zs)),
                  'top': r(max(zs)), 'bottom': r(min(zs))},
        'terrain': {'file': 'terrain.bin', 'w': tw, 'h': th, 'step': STEP,
                    'x0': e0 - SO[0] - ox, 'y0': n1 - SO[1] - oy, 'min': min(hs), 'max': max(hs)},
        'merc': merc,
        'walls': {'pos': [], 'idx': []},
        'names': names,
        'graph': g,
        **kinds,
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, 'scene.json'), 'w') as f:
        json.dump(scene, f, separators=(',', ':'))
    with open(os.path.join(out_dir, 'terrain.bin'), 'wb') as f:
        f.write(heights.tobytes())
    shutil.copy(os.path.join(HERE, 'viewer.html'), os.path.join(out_dir, 'index.html'))
    offline(out_dir)
    print(f'3D view written to {out_dir}: {len(legs)} legs, {len(names)} names, '
          f'{length / 1000:.1f} km, ground {tw}x{th} at {STEP} m', file=sys.stderr)
    if chromium:
        preview(chromium, out_dir)


def offline(out_dir):
    """What the page needs to work with no signal: three.js and the font from
    vendor/ (rather than from the internet), the app's manifest and icons, and
    a service worker that keeps all of it, listed and versioned by content."""
    for d in ('vendor',):
        shutil.rmtree(os.path.join(out_dir, d), ignore_errors=True)
        shutil.copytree(os.path.join(HERE, d), os.path.join(out_dir, d))
    for f in os.listdir(os.path.join(HERE, 'static')):
        if f != 'sw.js':
            shutil.copy(os.path.join(HERE, 'static', f), os.path.join(out_dir, f))
    files = ['./']
    for root, dirs, names in os.walk(out_dir):
        dirs[:] = sorted(dirs)
        for n in sorted(names):
            # (not the drawn survey, where there is one: it's kept apart, as it's seen)
            if n in ('sw.js', 'preview.png', '.DS_Store') or n.endswith(('LICENSE', 'LICENSE.txt')) or os.path.relpath(root, out_dir).split(os.sep)[0] == 'drawn':
                continue
            files.append(os.path.relpath(os.path.join(root, n), out_dir).replace(os.sep, '/'))
    h = hashlib.sha256()
    for f in files[1:]:
        h.update(f.encode())
        h.update(open(os.path.join(out_dir, f), 'rb').read())
    sw = open(os.path.join(HERE, 'static', 'sw.js')).read()
    sw = sw.replace("'__VERSION__'", repr(h.hexdigest()[:12])).replace('__FILES__', json.dumps(files, indent=2))
    with open(os.path.join(out_dir, 'sw.js'), 'w') as f:
        f.write(sw)


def preview(chromium, out_dir, port=8765, size=(1200, 750)):
    """A still of the view for the index page, by headless Chrome."""
    import functools
    import http.server
    import threading

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Quiet, directory=out_dir))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    png = os.path.abspath(os.path.join(out_dir, 'preview.png'))
    chrome = [chromium, '--headless=new', '--no-sandbox', '--hide-scrollbars', f'--window-size={size[0]},{size[1]}']
    try:
        # Headless Chrome's screenshot is the whole window, which is taller
        # than the page by a toolbar's height: find out by how much, to crop.
        r = subprocess.run(chrome + ['--dump-dom', 'data:text/html,<script>document.write(innerHeight)</script>'],
                           capture_output=True, text=True, timeout=60)
        m = re.search(r'<body>(\d+)', r.stdout)
        # Now and then Chrome takes the shot before three.js has arrived from
        # the CDN, leaving only the loading screen (a small, plain PNG): retry.
        for _ in range(3):
            subprocess.run(chrome + ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
                                     '--virtual-time-budget=30000', f'--screenshot={png}',
                                     f'http://127.0.0.1:{port}/index.html?still'],
                           check=True, timeout=180, capture_output=True)
            if os.path.getsize(png) > 300_000:
                break
        else:
            print('the preview only shows the loading screen', file=sys.stderr)
        if m:
            crop_png(png, int(m.group(1)))
    except (subprocess.SubprocessError, OSError, ValueError) as e:
        print(f'no preview: {e}', file=sys.stderr)
    finally:
        srv.shutdown()


def crop_png(path, height):
    """Keep the top rows of an 8-bit PNG. Each row's filter refers only to
    the row above, so the rows can be cut without decoding them."""
    d = open(path, 'rb').read()
    i, chunks = 8, []
    while i < len(d):
        n = struct.unpack('>I', d[i:i + 4])[0]
        chunks.append((d[i + 4:i + 8], d[i + 8:i + 8 + n]))
        i += 12 + n
    ihdr = chunks[0][1]
    w, h, depth, colour = struct.unpack('>IIBB', ihdr[:10])
    if height >= h or depth != 8 or ihdr[12] != 0:
        return
    row = 1 + w * {0: 1, 2: 3, 4: 2, 6: 4}[colour]
    pixels = zlib.decompress(b''.join(c for t, c in chunks if t == b'IDAT'))[:row * height]

    def chunk(t, c):
        return struct.pack('>I', len(c)) + t + c + struct.pack('>I', zlib.crc32(t + c))
    out = d[:8] + chunk(b'IHDR', ihdr[:4] + struct.pack('>I', height) + ihdr[8:])
    out += b''.join(chunk(t, c) for t, c in chunks[1:] if t not in (b'IDAT', b'IEND'))
    out += chunk(b'IDAT', zlib.compress(pixels, 9)) + chunk(b'IEND', b'')
    open(path, 'wb').write(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', default='site/3d')
    args = ap.parse_args()
    build(args.out, os.environ.get('CHROMIUM'))


if __name__ == '__main__':
    main()
