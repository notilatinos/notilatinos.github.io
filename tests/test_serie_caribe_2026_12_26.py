from pathlib import Path
from bs4 import BeautifulSoup
import json
D=Path(__file__).resolve().parents[1]/'docs'
url='/2026/12/26/serie-del-caribe-2027-hermosillo-panorama-ligas-invernales/'
a=BeautifulSoup((D/url.strip('/')/'index.html').read_text(),'lxml')
assert 'Rumbo a la Serie del Caribe' in a.h1.get_text()
tables=a.select('.cuerpo table')
assert len(tables)==6
assert [len(x.select('tbody tr')) for x in tables]==[5,10,8,6,6,7]
assert 'Sangmu Phoenix' in a.get_text()
assert len(a.select('.fuentes a'))>=12
f=a.select_one('.fig-heroe')
assert 'Foto de archivo' in f.get_text() and f.img['alt']
assert f.select_one('a[href="https://creativecommons.org/licenses/by-sa/2.0/"]')
assert (D/f.img['src'].lstrip('/')).stat().st_size>10000
for file in ['index.html','seccion/deportes/index.html','edicion/2026-12-26/index.html','seccion/lo-ultimo/index.html']:
    p=BeautifulSoup((D/file).read_text(),'lxml'); assert p.select_one(f'a[href="{url}"]'),file
assert url in {x['u'] for x in json.loads((D/'buscar.json').read_text())}
assert url in (D/'sitemap.xml').read_text()
print('Serie del Caribe: 5 representaciones, 30 clubes, calendario, 12 fuentes, foto de sede y publicación indexada.')
