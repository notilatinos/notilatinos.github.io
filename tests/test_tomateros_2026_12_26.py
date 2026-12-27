from pathlib import Path
from bs4 import BeautifulSoup
import json
R=Path(__file__).resolve().parents[1]; D=R/'docs'
url='/2026/12/26/tomateros-caneros-remontada-12-entradas-lmp/'
a=BeautifulSoup((D/url.strip('/')/'index.html').read_text(),'lxml')
assert 'Tomateros vence 8-7' in a.h1.get_text()
assert 'Fernando Flores' in a.get_text() and 'Joey Meneses' in a.get_text()
f=a.select_one('.fig-heroe'); assert 'Foto de archivo' in f.get_text() and f.img['alt']
assert f.select_one('a[href="https://creativecommons.org/licenses/by/4.0/"]')
assert (D/f.img['src'].lstrip('/')).stat().st_size>10000
assert a.select_one('a[href^="https://www.lmp.mx/noticias/"]')
for file in ['index.html','seccion/deportes/index.html','edicion/2026-12-26/index.html','seccion/lo-ultimo/index.html']:
    p=BeautifulSoup((D/file).read_text(),'lxml'); assert p.select_one(f'a[href="{url}"]'),file
assert url in {x['u'] for x in json.loads((D/'buscar.json').read_text())}
assert url in (D/'sitemap.xml').read_text()
print('Tomateros: portada, sección, archivo, buscador, sitemap y foto acreditada.')
