from pathlib import Path
from bs4 import BeautifulSoup
import json
R=Path(__file__).resolve().parents[1];D=R/'docs'
ns=json.loads((R/'herramientas/fotos_estelar_2026_12_25.json').read_text())
source=BeautifulSoup((R/'ediciones/2026-12-25.html').read_text(),'lxml')
assert len(ns)==15
articles=source.select('article.nota[data-permalink]')
new=[a for a in articles if 'Estelar' in a.select_one('.nota-kicker').get_text()]
assert len(new)==15 and len({a['data-seccion'] for a in new})==15
home=BeautifulSoup((D/'index.html').read_text(),'lxml')
assert 'Edición estelar del 25 de diciembre' in home.get_text()
for a in new:
 url=a['data-permalink'];assert home.select_one(f'a[href="{url}"]'),url
 page=BeautifulSoup((D/url.strip('/')/'index.html').read_text(),'lxml')
 assert page.select_one('.fig-heroe img[alt]')
 assert (D/page.select_one('.fig-heroe img')['src'].lstrip('/')).is_file()
 assert page.select_one('.fig-heroe .credito a')
 assert page.select_one('.fuentes a[href^="https://"]')
 sec=BeautifulSoup((D/'seccion'/a['data-seccion']/'index.html').read_text(),'lxml')
 assert sec.select_one(f'a[href="{url}"]')
for slug in ('resumen-estelar','habeas-estelar','resumen-vespertina','raphinha-notilatinos'):
 assert (D/'videos/2026-12-25'/f'{slug}.mp4').stat().st_size>100000
 assert (D/'videos/2026-12-25'/f'{slug}.vtt').read_text().startswith('WEBVTT')
assert home.select_one('video source[src="/videos/2026-12-25/resumen-estelar.mp4"]')
assert home.select_one('video source[src="/videos/2026-12-25/resumen-vespertina.mp4"]')
p=BeautifulSoup((D/'2026/12/25/massachusetts-habeas-irias-lainez-supervision/index.html').read_text(),'lxml')
assert p.select_one('video source[src="/videos/2026-12-25/habeas-estelar.mp4"]')
print('Estelar: 15 nuevas notas en todas las secciones, créditos, fuentes y dos videos; videos previos conservados.')
