from pathlib import Path
from bs4 import BeautifulSoup
import json
R=Path(__file__).resolve().parents[1];D=R/'docs'
data=json.loads((D/'buscar.json').read_text());urls={x['u'] for x in data};today={u for u in urls if u.startswith('/2026/12/26/')}
assert len(urls)==len(data)>=736 and len(today)>=48
home=BeautifulSoup((D/'index.html').read_text(),'lxml')
assert home.select_one('#estelar-2026-12-26 video source[src="/videos/2026-12-26/resumen-estelar.mp4"]')
assert home.select_one('#estelar-2026-12-26')
for section in ['migracion','estados-unidos','justicia','politica','economia','mexico','venezuela','colombia','cuba','nicaragua','canada','deportes','salud','clima','humor']:
 p=D/'seccion'/section/'index.html'; soup=BeautifulSoup(p.read_text(),'lxml');assert soup.select('.card h3 a')
for a in home.select('#estelar-2026-12-26 .card h3 a'):
 u=a['href'];assert u in urls
 q=BeautifulSoup((D/u.strip('/')/'index.html').read_text(),'lxml');f=q.select_one('.fig-heroe');assert f.img['alt'] and f.figcaption and (D/f.img['src'].lstrip('/')).stat().st_size>10000
 assert q.select_one('.cuerpo a[href^="https://"]')
 assert u in (D/'sitemap.xml').read_text()
assert len(home.select('#estelar-2026-12-26 .card h3 a'))==10
sp=BeautifulSoup((D/'2026/12/26/serie-del-caribe-2027-hermosillo-panorama-ligas-invernales/index.html').read_text(),'lxml')
assert len(sp.select('.cuerpo table'))==6 and '33–22' in sp.get_text() and 'Tiburones de La Guaira 0 – 8 Cardenales de Lara' in sp.get_text()
assert (D/'videos/2026-12-26/resumen-estelar.mp4').stat().st_size>1000000
assert (D/'videos/2026-12-26/resumen-estelar.vtt').read_text().startswith('WEBVTT')
print('Estelar: 10 novedades, 48 del día, 15 secciones, 736 artículos y resultados deportivos actualizados.')
