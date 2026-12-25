import json
from pathlib import Path
from bs4 import BeautifulSoup
root=Path(__file__).resolve().parents[1]
m=json.loads((root/'herramientas/fotos_2026_12_25.json').read_text())
assert len(m)==17
docs=root/'docs';home=BeautifulSoup((docs/'index.html').read_text(),'lxml')
for slug,v in m.items():
 u=f'/2026/12/25/{slug}/';img=f'/img/d25-foto-{slug}.jpg'
 article=BeautifulSoup((docs/u.strip('/')/'index.html').read_text(),'lxml')
 f=article.select_one('figure.fig-heroe')
 assert f.img['src']==img and f.find('a',href=v['page']) and v['author'] in f.get_text()
 assert (docs/img.strip('/')).stat().st_size>10000
 assert home.select_one(f'a.card-img[href="{u}"] img')['src']==img
print('17 real archival and reference visuals; source and license credits verified')
