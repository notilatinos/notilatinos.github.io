from pathlib import Path
import re, json
from bs4 import BeautifulSoup
D=Path(__file__).resolve().parents[1]/'docs'
needed=['/contacto/','/terminos/','/privacidad/','/quienes-somos/','/correcciones/','/redaccion/']
for path in needed:assert (D/path[1:]/'index.html').is_file(),path
pages=articles=0
for p in D.rglob('*.html'):
    html=p.read_text()
    if 'http-equiv="refresh"' in html and '<body' not in html:continue
    footer=re.search(r'<footer\b[^>]*>.*?</footer>',html,re.S)
    assert footer and all('href="'+u+'"' in footer[0] for u in needed),p
    pages+=1
    if '<article class="nota"' not in html: continue
    sig=re.search(r'<p\b[^>]*class="firma"[^>]*>.*?</p>',html,re.S)
    if sig and 'Redacción NotiLatinos' in sig[0]:assert 'rel="author"' in sig[0],p
    articles+=1
for u in ['/quienes-somos/','/correcciones/','/redaccion/']:
    s=BeautifulSoup((D/u[1:]/'index.html').read_text(),'lxml')
    assert s.select_one('link[rel=canonical]')['href']=='https://www.notilatinos.com'+u
    assert s.select_one('main h1')
print('Páginas revisadas:',pages,'· Artículos:',articles)
