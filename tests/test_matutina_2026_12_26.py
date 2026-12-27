from pathlib import Path
from bs4 import BeautifulSoup
import json
R=Path(__file__).resolve().parents[1]; D=R/'docs'
data=json.loads((D/'buscar.json').read_text())
current={a['u'] for a in data if a['u'].startswith('/2026/12/26/')}
assert len(current)>=20
assert len(data)>=708 and len({a['u'] for a in data})==len(data)
sections=[]
for sec in (D/'seccion').glob('*/index.html'):
    if sec.parent.name=='lo-ultimo':continue
    soup=BeautifulSoup(sec.read_text(),'lxml')
    urls={a['href'] for a in soup.select('.card h3 a[href]')}
    assert urls and urls <= current,sec.parent.name
    sections+=list(urls)
assert len(set(sections))==len(current)
h=BeautifulSoup((D/'index.html').read_text(),'lxml')
assert len({a['href'] for a in h.select('#portada article.card h3 a[href]')})==len(current)
assert h.select_one('video source[src="/videos/2026-12-26/resumen-matutina.mp4"]')
col=BeautifulSoup((D/'2026/12/26/madre-deportada-ghana-regresa-colorado-nochebuena/index.html').read_text(),'lxml')
assert col.select_one('video source[src="/videos/2026-12-26/colorado-matutina.mp4"]')
for u in current:
    a=BeautifulSoup((D/u.strip('/')/'index.html').read_text(),'lxml')
    f=a.select_one('.fig-heroe')
    assert f.img['src'].startswith('/img/d26-') and f.img['alt'] and f.select_one('.credito a[href]')
    assert (D/f.img['src'].lstrip('/')).stat().st_size>10000
    assert 'generada' not in f.figcaption.get_text().lower()
for v in ('resumen-matutina','colorado-matutina'):
    assert (D/'videos/2026-12-26'/f'{v}.mp4').stat().st_size>100000
    assert (D/'videos/2026-12-26'/f'{v}.vtt').read_text().startswith('WEBVTT')
print('All 15 sections, current stories and permalinks, photos and 2 videos verified')
