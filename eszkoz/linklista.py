#!/usr/bin/env python3
"""Összegyűjti az app állandó linkjeit a frissito/linkek.json fájlba. Minden appváltozás és build.py után futtasd.

Playwright és Chrome kell hozzá. A honlapról olvasott szövegek, hírek és események linkjei nem kerülnek bele,
mert azok maguktól frissülnek.
"""
import json, pathlib, re, sys
from playwright.sync_api import sync_playwright
o = pathlib.Path(__file__).resolve().parent.parent
with sync_playwright() as p:
    b = p.chromium.launch(**({'executable_path': sys.argv[1]} if len(sys.argv) > 1 else {}))
    g = b.new_page(); g.route('**/adatok.json', lambda r: r.abort())  # a frissebb adat visszahozná a honlapszövegek linkjeit
    g.goto((o / 'proba.html').as_uri()); L = set()
    g.evaluate("LIVE={...LIVE,oldalak:{}}")
    grab = lambda: L.update(g.evaluate("[...document.querySelectorAll('a[href]')].flatMap(a=>[a.dataset.src||'',a.dataset.src?'':a.getAttribute('href')])"))
    for lang in 0, 1:
        if lang: g.click('#lang')
        for v in g.evaluate('NAMES'):
            g.evaluate("v=>location.hash=v", v); g.wait_for_timeout(60); grab()
            for x in g.evaluate("[...document.querySelectorAll('#thesisCourse option')].map(x=>x.value)"): g.select_option('#thesisCourse', x); grab()
    L |= set(g.evaluate("[...data.slice(0,DYN).map(d=>d[1]).filter(u=>typeof u==='string').map(u=>/^[a-z]+:/.test(u)?u:base+u+(u?'/':'')),...Object.values(EN),...Object.keys(EN_OUT),...Object.values(EN_OUT)]"))
    R = g.evaluate("JSON.stringify([LIVE.reszek.hirek,LIVE.reszek.hirek_en,LIVE.reszek.esemenyek])")
L = {u.split('#')[0] for u in L if u.startswith('https://') and 'www.google.com/maps' not in u}
B = 'https://kgk.uni-obuda.hu/'
L = sorted(u for u in L if not (u.startswith(B) and u != B and '"%s"' % u[len(B):].strip('/') in R) and u not in R)
(o / 'frissito/linkek.json').write_text(json.dumps(L, ensure_ascii=False, indent=0) + '\n')
print(len(L), 'link')
