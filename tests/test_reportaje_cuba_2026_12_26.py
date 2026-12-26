from pathlib import Path
from bs4 import BeautifulSoup
import json
R=Path(__file__).resolve().parents[1]; D=R/'docs'
slug='/2026/12/26/navidad-frente-a-cuba-buques-estados-unidos-que-sabemos/'
a=BeautifulSoup((D / slug.strip('/') / 'index.html').read_text(),'lxml')
assert 'Navidad frente a Cuba' in a.h1.get_text()
assert len([img for img in a.select('figure img') if img.get('src','').startswith('/img/d26-reportaje-cuba-')])==5
for img in a.select('figure img'):
    p=img.get('src','')
    if p.startswith('/img/d26-reportaje-cuba-'):
        f=img.find_parent('figure'); assert img.get('alt') and f.select_one('figcaption .credito a[href]') and (D/p.lstrip('/')).stat().st_size>10000
assert a.select_one('a[href="https://x.com/scottsanfilippo/status/2136136981440573652"]')
assert not a.select('video, iframe[src*="youtube"], source[src*="cuba-reportaje"]')
assert not list((D/'videos/2026-12-26').glob('cuba-reportaje*'))
for src in (D/'index.html',D/'seccion/cuba/index.html',D/'edicion/2026-12-26/index.html'):
    s=BeautifulSoup(src.read_text(),'lxml');assert s.select_one(f'a[href="{slug}"]'),src
assert slug in {x['u'] for x in json.loads((D/'buscar.json').read_text())}
assert slug in (D/'sitemap.xml').read_text()
print('Reportaje Cuba: portada, sección, archivo, buscador, sitemap, cinco fotos con crédito, sin video publicado.')
