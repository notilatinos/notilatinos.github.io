from pathlib import Path
from bs4 import BeautifulSoup
import json
R=Path(__file__).resolve().parents[1]; D=R/'docs'
data=json.loads((D/'buscar.json').read_text())
urls={a['u'] for a in data}; today={u for u in urls if u.startswith('/2026/12/26/')}
assert len(data)==len(urls) and len(urls)>=719 and len(today)>=31
slugs=['serie-del-caribe-2027-hermosillo-panorama-ligas-invernales','tomateros-caneros-remontada-12-entradas-lmp','metro-surge-minnesota-impacto-un-ano','naufragio-buenaventura-lopez-micay-seis-victimas','la-guaira-seis-meses-busqueda-terremotos','pedro-chavez-leyenda-industriales-fallece','fed-actas-diciembre-30-tasas-inflacion','chiapas-83-migrantes-desaparecidos-familias','noveno-circuito-rollins-correo-navidad-medida-cautelar','long-island-temporal-danos-dune-road','el-nino-inundaciones-ecuador-consecuencias-region','ontario-vientos-fuertes-midland-grandes-lagos']
new={f'/2026/12/26/{slug}/' for slug in slugs}; assert new<=today
home=BeautifulSoup((D/'index.html').read_text(),'lxml')
assert new<={a['href'] for a in home.select('#portada article.card h3 a[href]')}
assert home.select_one('#meridiana-2026-12-26 video source[src="/videos/2026-12-26/resumen-meridiana.mp4"]')
sport=BeautifulSoup((D/'2026/12/26/serie-del-caribe-2027-hermosillo-panorama-ligas-invernales/index.html').read_text(),'lxml')
assert sport.select_one('video source[src="/videos/2026-12-26/serie-caribe-meridiana.mp4"]')
for url in new:
 a=BeautifulSoup((D/url.strip('/')/'index.html').read_text(),'lxml')
 assert a.select_one('.cuerpo .fuentes a[href]')
 f=a.select_one('.fig-heroe')
 assert f.img['alt'] and f.select_one('.credito a[href]') and (D/f.img['src'].lstrip('/')).stat().st_size>10000
 assert url in (D/'sitemap.xml').read_text()
for v in ['resumen-meridiana','serie-caribe-meridiana']:
 assert (D/'videos/2026-12-26'/f'{v}.mp4').stat().st_size>100000
 assert (D/'videos/2026-12-26'/f'{v}.vtt').read_text().startswith('WEBVTT')
print('Meridiana: 12 novedades verificadas en portada, fuentes, imágenes acreditadas, sitemap y 2 videos.')
