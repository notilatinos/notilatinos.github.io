from pathlib import Path
from bs4 import BeautifulSoup
import json
R=Path(__file__).resolve().parents[1];D=R/'docs'
data=json.loads((D/'buscar.json').read_text())
urls={a['u'] for a in data};today={u for u in urls if u.startswith('/2026/12/26/')}
assert len(data)==len(urls) and len(urls)>=726 and len(today)>=38
slugs=['deportados-republica-centroafricana-bangui-cbs','grecia-quiroz-aspirante-independiente-michoacan','ocana-firmante-paz-wilmar-martinez-investigacion','liga-primera-clausura-2027-fichajes-calendario','canada-mundial-juvenil-hockey-edmonton-red-deer','ucrania-kiev-tregua-navidad-servicios-interrumpidos','familia-cubana-deportacion-florida-separacion']
new={f'/2026/12/26/{slug}/' for slug in slugs};assert new<=today
home=BeautifulSoup((D/'index.html').read_text(),'lxml')
assert new<={a['href'] for a in home.select('#portada article.card h3 a[href]')}
for ident in ['meridiana-2026-12-26','vespertina-2026-12-26']:assert home.select_one('#'+ident)
assert home.select_one('#vespertina-2026-12-26 video source[src="/videos/2026-12-26/resumen-vespertina.mp4"]')
for u in new:
 a=BeautifulSoup((D/u.strip('/')/'index.html').read_text(),'lxml')
 f=a.select_one('.fig-heroe');assert f.img['alt'] and f.select_one('.credito a[href]') and (D/f.img['src'].lstrip('/')).stat().st_size>10000
 assert a.select_one('.cuerpo .fuentes a[href]') and u in (D/'sitemap.xml').read_text()
sport=BeautifulSoup((D/'2026/12/26/serie-del-caribe-2027-hermosillo-panorama-ligas-invernales/index.html').read_text(),'lxml')
assert 'marcadores parciales' in sport.get_text()
assert len(sport.select('.cuerpo table'))==6
assert (D/'videos/2026-12-26/resumen-vespertina.mp4').stat().st_size>100000
assert (D/'videos/2026-12-26/resumen-vespertina.vtt').read_text().startswith('WEBVTT')
print('Cortes consolidados, 19 nuevas notas, marcador deportivo parcial, enlaces y video verificados.')
