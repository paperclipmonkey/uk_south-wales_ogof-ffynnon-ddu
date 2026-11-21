"""The site: a landing page, the 3D view and route planner, and the data.

    python3 -m tools.site          # writes site/ (CHROMIUM set: with a preview image)
    python3 -m http.server -d site # then open http://localhost:8000

site/index.html  the landing page: what it is, ready-made routes, using it
                 underground, the data and the credits
site/3d/         the 3D view and route planner (cave-viewer, as caves.json configures it)
site/data/       SWCC's survey data, as downloaded

SWCC's survey is used with their permission, credited to them with a link
back to their page. GitHub Actions builds the site and publishes it to
GitHub Pages (.github/workflows/pages.yml). The 3D view needs cave-viewer
(pip install -r requirements.txt); the rest is plain Python.
"""
import datetime
import heapq
import html
import json
import math
import os
import shutil
import subprocess
import sys

from caveviewer.scene import AVOID

OUT = 'site'
LOCAL_DRAWN = 'local/drawn.json'     # the drawn survey's config: private, local only
SWCC = 'http://www.clipstone1.plus.com/survey3D.htm'     # (Brian Clipstone's site, not SWCC's own)
ACCESS = 'https://www.swcc.org.uk/joomla-swcc/caving/local-caves-access/2-uncategorised/79-access-to-ofd'
REPO = 'https://github.com/paperclipmonkey/uk_south-wales_ogof-ffynnon-ddu'
DATA = [
    ('OFDCPT.3d', 'The whole cave, processed by Survex', "Survex 3D file: SWCC's centreline survey of the cave, with sump and date information, as downloaded. Open it in Aven. The 3D view and the routes are made from it."),
]
# ready-made routes on the landing page: the through trips, then from the entrances
ROUTES = [('Top Entrance', 'OFD I Entrance'), ('OFD I Entrance', 'Top Entrance'), ('Top Entrance', 'Cwm Dwr Entrance'),
          ('Cwm Dwr Entrance', 'Top Entrance'), ('Cwm Dwr Entrance', 'OFD I Entrance'), ('OFD I Entrance', 'Cwm Dwr Entrance'),
          ('Top Entrance', 'Main Streamway'), ('Top Entrance', 'The Columns'), ('Top Entrance', 'Northern Lights'),
          ('Top Entrance', 'OFD III Aven'), ('Top Entrance', 'Crystal Canal'), ('OFD I Entrance', 'OFD I Sumps'), ('OFD I Entrance', 'Sump 4')]


def routes(scene):
    """The ready-made routes: (from, to, length, up, down, passages)."""
    g = scene['graph']
    pos = [g['pos'][i:i + 3] for i in range(0, len(g['pos']), 3)]
    adj, wet, shun = [[] for _ in pos], set(g.get('wet', ())), set(g.get('avoid', ()))
    for k in range(0, len(g['edges']), 2):
        a, b = g['edges'][k], g['edges'][k + 1]
        if a in wet and b in wet:        # routes don't dive
            continue
        d = math.dist(pos[a], pos[b]) * (AVOID if a in shun or b in shun else 1)   # (nor take names.json's avoid)
        adj[a].append((b, d))
        adj[b].append((a, d))
    node = {n['t']: min(range(len(pos)), key=lambda i: math.dist(pos[i], n['p'])) for n in scene['names'] if not n.get('apart')}
    # keeping to the usual ways, as the 3D view does: off them a passage counts as 1.6 times as far
    on = set(g.get('way', ()))
    off = 1.6 if on else 1

    def path(a, b):
        dist, prev, q = {a: 0}, {}, [(0, a)]
        while q:
            d, u = heapq.heappop(q)
            if u == b:
                break
            if d > dist[u]:
                continue
            for v, c in adj[u]:
                c = c if u in on and v in on else c * off
                if d + c < dist.get(v, math.inf):
                    dist[v], prev[v] = d + c, u
                    heapq.heappush(q, (d + c, v))
        out = [b]
        while out[-1] != a:
            out.append(prev[out[-1]])
        return out[::-1]

    res = []
    for fr, to in ROUTES:
        if fr not in node or to not in node:
            print(f'no place {fr!r} or {to!r}', file=sys.stderr)
            continue
        p = path(node[fr], node[to])
        zs = [pos[i][2] for i in p]
        length = sum(math.dist(pos[a], pos[b]) for a, b in zip(p, p[1:]))
        passages = []
        for i in p:
            t = g['passages'][g['passage'][i]] if g['passage'][i] >= 0 else None
            if t and (not passages or passages[-1] != t):
                passages.append(t)
        res.append((fr, to, length, sum(max(0, b - a) for a, b in zip(zs, zs[1:])),
                    sum(max(0, a - b) for a, b in zip(zs, zs[1:])), list(dict.fromkeys(passages))))
    return res


def page(scene, rts, preview):
    e = html.escape
    st = scene['stats']
    link = lambda fr, to: f"3d/#from={fr.replace(' ', '%20')}&amp;to={to.replace(' ', '%20')}"
    km = lambda m: f'{m / 1000:.1f} km' if m >= 1000 else f'{round(m)} m'
    cards = '\n'.join(f'''  <a class="card route" href="{link(fr, to)}">
    <div class="body"><h3>{e(fr)} &rarr; {e(to)}</h3>
    <p class="nums"><b>{km(L)}</b> &middot; up {round(up)} m, down {round(dn)} m</p>
    <p>{(lambda via: ('Through ' if len(via) <= 6 else 'Through ' + e(', '.join(via[:2])) + ' &hellip; ') + e(', '.join(via if len(via) <= 6 else via[-4:])) if via else '&nbsp;')([p for p in ps if p not in (fr, to)])}</p></div>
  </a>''' for fr, to, L, up, dn, ps in rts)
    sizes = {f: os.path.getsize(os.path.join('data', f)) for f, _, _ in DATA}
    data_rows = '\n'.join(f'<tr><td><a href="data/{f}">{f}</a></td><td>{e(t)}</td><td>{e(d)}</td><td class="n">{sizes[f] / 1e3:.0f} kB</td></tr>'
                          for f, t, d in DATA)
    hero = (f'<a class="hero" href="3d/"><img src="3d/preview.png" alt="Ogof Ffynnon Ddu in 3D beneath the ground surface"></a>'
            if preview else '')
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ogof Ffynnon Ddu route planner</title>
<meta name="description" content="Ogof Ffynnon Ddu, Penwyllt: the SWCC centreline survey in 3D beneath the ground, with turn-by-turn routes through the cave that work offline underground.">
<meta property="og:title" content="Ogof Ffynnon Ddu route planner">
<meta property="og:description" content="The survey in 3D beneath the ground, with turn-by-turn routes through the cave.">
{'<meta property="og:image" content="3d/preview.png">' if preview else ''}
<link rel="icon" href="3d/icon-192.png">
<link rel="stylesheet" href="3d/vendor/inter/inter.css">
<style>
  :root {{ --bg:#ffffff; --fg:#1a1d22; --muted:#5a6068; --line:#e2e5e9; --card:#fbfcfd; --accent:#2f6f7e; --gold:#b07a14; }}
  @media (prefers-color-scheme: dark) {{
    :root {{ --bg:#14171a; --fg:#e8eaed; --muted:#9aa3ad; --line:#2a2f35; --card:#1b1f23; --accent:#7fc3d3; --gold:#e3b456; }}
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--fg); font:16px/1.55 Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }}
  .wrap {{ max-width:1100px; margin:0 auto; padding:48px 24px 80px; }}
  header {{ border-bottom:2px solid var(--fg); padding-bottom:18px; margin-bottom:8px; }}
  h1 {{ font-size:44px; font-weight:600; margin:0 0 6px; letter-spacing:-.5px; }}
  .sub {{ color:var(--muted); margin:0; }}
  .meta {{ display:flex; flex-wrap:wrap; gap:28px; padding:16px 0 28px; border-bottom:1px solid var(--line); margin:0 0 32px; }}
  .meta div {{ min-width:110px; }}
  .meta dt {{ font-size:11px; letter-spacing:.09em; text-transform:uppercase; color:var(--muted); margin:0 0 3px; }}
  .meta dd {{ margin:0; font-size:17px; }}
  .hero {{ display:block; border-radius:12px; overflow:hidden; border:1px solid var(--line); background:#05070c; }}
  .hero img {{ display:block; width:100%; height:auto; }}
  .open {{ display:inline-block; margin:18px 0 0; padding:12px 20px; border-radius:10px; background:var(--accent); color:#fff;
    font-weight:600; text-decoration:none; }}
  .open:hover {{ filter:brightness(1.1); }}
  .open.alt {{ background:transparent; color:var(--accent); border:1px solid var(--accent); margin-left:10px; }}
  .open.alt span {{ color:var(--muted); font-weight:400; }}
  @media (max-width:640px) {{ .open.alt {{ margin-left:0; }} }}
  h2 {{ font-size:12px; letter-spacing:.11em; text-transform:uppercase; color:var(--muted); font-weight:600; margin:48px 0 16px; }}
  .grid {{ display:grid; gap:18px; grid-template-columns:repeat(auto-fill, minmax(300px, 1fr)); }}
  .card {{ border:1px solid var(--line); border-radius:10px; background:var(--card); display:block; color:inherit; text-decoration:none;
    transition:border-color .15s, transform .15s; }}
  .card:hover {{ border-color:var(--accent); transform:translateY(-2px); }}
  .card .body {{ padding:14px 16px 16px; }}
  .card h3 {{ margin:0 0 4px; font-size:17px; font-weight:600; }}
  .card p {{ margin:0; color:var(--muted); font-size:14px; }}
  .card p.nums {{ color:var(--fg); margin-bottom:4px; font-variant-numeric:tabular-nums; }}
  .card p.nums b {{ color:var(--gold); }}
  .feat {{ display:grid; gap:18px 28px; grid-template-columns:repeat(auto-fill, minmax(300px, 1fr)); }}
  .feat h3 {{ margin:0 0 4px; font-size:16px; }}
  .feat p {{ margin:0; color:var(--muted); font-size:15px; }}
  table {{ width:100%; border-collapse:collapse; font-size:15px; }}
  th, td {{ text-align:left; padding:9px 12px 9px 0; border-bottom:1px solid var(--line); vertical-align:top; }}
  th {{ font-size:11px; letter-spacing:.09em; text-transform:uppercase; color:var(--muted); font-weight:600; }}
  td.n {{ font-variant-numeric:tabular-nums; white-space:nowrap; color:var(--muted); }}
  a {{ color:var(--accent); }}
  .credits {{ color:var(--muted); font-size:14px; }}
  .credits li {{ margin:4px 0; }}
  .warn {{ border-left:3px solid var(--gold); padding:4px 0 4px 14px; color:var(--muted); font-size:15px; }}
  footer {{ margin-top:56px; padding-top:18px; border-top:1px solid var(--line); color:var(--muted); font-size:13px; }}
  @media (max-width:640px) {{ h1 {{ font-size:32px; }} .wrap {{ padding:28px 16px 60px; }} }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>Ogof Ffynnon Ddu</h1>
  <p class="sub">Penwyllt, Upper Swansea Valley &middot; the survey in 3D beneath the ground, with turn-by-turn routes through the cave</p>
</header>
<dl class="meta">
  <div><dt>Surveyed</dt><dd>{km(st['length'])}</dd></div>
  <div><dt>Vertical range</dt><dd>{st['depth']} m</dd></div>
  <div><dt>Top Entrance</dt><dd>{e(scene['grid_ref'])}</dd></div>
  <div><dt>Survey data</dt><dd>SWCC</dd></div>
  <div><dt>Built</dt><dd>{e(scene['built'])}</dd></div>
</dl>

{hero}
<a class="open" href="3d/">Open the 3D view and route planner &rarr;</a>
<a class="open alt" href="data/OFDCPT.3d" download>The survey <span>.3d for Aven, {sizes['OFDCPT.3d'] / 1e3:.0f} kB</span></a>
<p class="warn"><b>Access.</b> OFD needs a permit, and its keys come from SWCC. This site shows the survey, not the access arrangements: they change, and SWCC keep them up to date. Before a trip, see <a href="{ACCESS}">SWCC&rsquo;s Access to OFD page</a>.</p>

<h2>Through trips and routes from the entrances</h2>
<div class="grid">
{cards}
</div>
<p class="sub" style="margin-top:14px">Or pick any two places in the 3D view: <b>Routes</b>, under the title.</p>

<h2>Using it</h2>
<div class="feat">
  <div><h3>Turn by turn</h3><p>A way through the survey between any two places, keeping to the usual ways where they&rsquo;re known, step by step: each junction from above, which way to turn, up or down, where the ways not taken lead, steep drops and the passages entered.</p></div>
  <div><h3>The height of the way</h3><p>A profile of the whole route, and a curtain hung from it in 3D, so the climbs and drops show from any angle.</p></div>
  <div><h3>Underground, offline</h3><p>Open it once with a signal and it's saved on the phone (the chip under the title says <i>Works offline</i>). Add it to the home screen as an app. It only draws when something changes, to save battery.</p></div>
  <div><h3>On a phone</h3><p>The route is a sheet to pull up or down. Swipe the step card to move on. Tap the compass for compass mode: the survey turns as you do. Lost? <i>I'm somewhere else</i> re-routes from where you are.</p></div>
  <div><h3>On paper</h3><p>Print the route as a card: a plan with the steps numbered, the profile, and every junction with its directions. Take it with you.</p></div>
  <div><h3>In 3D</h3><p>The cave beneath the Welsh Government's LiDAR ground and satellite imagery. Scroll on through the passages, double-click to look somewhere, drag the compass to turn and tilt.</p></div>
</div>
<p class="warn">The routes haven&rsquo;t all been checked underground: they mostly take the shortest way through the survey.</p>

<h2>The data</h2>
<table>
<tr><th>File</th><th>What</th><th></th><th>Size</th></tr>
{data_rows}
</table>
<p class="sub" style="margin-top:12px">From <a href="{SWCC}">Brian Clipstone's OFD Survex page</a>, used with South Wales Caving Club's permission. The survey is SWCC's copyright; the code that makes this site is on <a href="{REPO}">GitHub</a>.</p>

<h2>Credits</h2>
<ul class="credits">
  <li><b>Survey:</b> Ogof Ffynnon Ddu centreline survey, &copy; South Wales Caving Club and the cavers who surveyed the cave, used with permission, <a href="{SWCC}">clipstone1.plus.com</a>.</li>
  <li><b>Ground:</b> Welsh Government LiDAR 2020&ndash;22, &copy; Welsh Government, <a href="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/">Open Government Licence v3</a>.</li>
  <li><b>Imagery:</b> &copy; Esri, Maxar, Earthstar Geographics and the GIS User Community.</li>
  <li><b>Software:</b> <a href="https://threejs.org/">three.js</a> (MIT) and the <a href="https://rsms.me/inter/">Inter</a> font (SIL Open Font Licence). The 3D view started as the one made for the <a href="https://github.com/CaveSurveying/uk_mendips_swildons-hole">Swildons Hole survey</a>.</li>
</ul>
<footer>Built {e(scene['built'])} from <a href="{REPO}">{REPO.split('github.com/')[1]}</a>.</footer>
</div>
</body>
</html>
'''


def main():
    os.makedirs(OUT, exist_ok=True)
    # the 3D view and route planner: cave-viewer's. The drawn survey is private: only a local
    # build with local/drawn.json has it, in a config of its own (caves.local.json, gitignored)
    config = 'caves.json'
    if os.path.exists(LOCAL_DRAWN):
        c = json.load(open(config))
        c['caves'][0]['drawn'] = json.load(open(LOCAL_DRAWN))
        config = 'caves.local.json'
        with open(config, 'w') as f:
            json.dump(c, f, indent=2)
        print('local build, with the drawn survey: never publish it', file=sys.stderr)
    else:
        shutil.rmtree(os.path.join(OUT, '3d', 'drawn'), ignore_errors=True)     # (left by a local build)
    subprocess.run([sys.executable, '-m', 'caveviewer', 'build', config, '--out', OUT, '--steps', 'survey,model,drawn'], check=True)
    os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
    for f, _, _ in DATA:
        shutil.copy(os.path.join('data', f), os.path.join(OUT, 'data', f))
    scene = json.load(open(os.path.join(OUT, '3d', 'scene.json')))
    rts = routes(scene)
    preview = os.path.exists(os.path.join(OUT, '3d', 'preview.png'))
    with open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page(scene, rts, preview))
    print(f'site written to {OUT}/: {len(rts)} routes, preview {"yes" if preview else "no (set CHROMIUM)"}', file=sys.stderr)


if __name__ == '__main__':
    main()
