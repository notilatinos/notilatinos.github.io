"""Permanent archive for each edition, including the latest date."""
from pathlib import Path
from bs4 import BeautifulSoup
import json
R=Path(__file__).resolve().parents[1]; D=R/'docs'
search=json.loads((D/'buscar.json').read_text())
dates=sorted({x['u'][1:11].replace('/','-') for x in search})
for day in dates:
    p=D/'edicion'/day/'index.html'
    assert p.is_file(), day
    a=BeautifulSoup(p.read_text(),'lxml')
    urls={x['u'] for x in search if x['u'][1:11].replace('/','-')==day}
    assert urls <= {l.get('href') for l in a.select('a[href]')},day
    assert a.select_one('link[rel=canonical]')['href'].endswith('/edicion/'+day+'/')
    for v in a.select('video source[src], video track[src]'):
        if v['src'].startswith('/'):
            assert (D/v['src'].lstrip('/')).is_file(),v
latest=dates[-1]
idx=BeautifulSoup((D/'archivo/index.html').read_text(),'lxml')
assert idx.select_one(f'a[href="/edicion/{latest}/"]')
assert f'/edicion/{latest}/' in (D/'en/archivo/index.html').read_text()
assert f'/edicion/{latest}/' in (D/'sitemap.xml').read_text()
if len(dates)>1:
    assert f'/edicion/{dates[-2]}/' in (D/'ayer/index.html').read_text()
if '2026-12-25' in dates:
    a=BeautifulSoup((D/'edicion/2026-12-25/index.html').read_text(),'lxml')
    for cut in ('estelar','vespertina','matutino'):
        assert cut in a.get_text().lower(),cut
    for slug in ('resumen-estelar','resumen-vespertina'):
        assert a.select_one(f'video source[src="/videos/2026-12-25/{slug}.mp4"]'),slug
print('Permanent daily archives and media verified')
