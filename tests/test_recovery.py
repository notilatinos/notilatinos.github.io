import datetime as dt
from pathlib import Path
import importlib.util,tempfile,shutil,sys
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
for day,expected in [('25','public editions without source'),('24','published URLs absent from source')]:
 with tempfile.TemporaryDirectory() as t:
  p=Path(t);shutil.copy2(ROOT/'build.py',p/'build.py')
  spec=importlib.util.spec_from_file_location('probe',p/'build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
  (p/'ediciones').mkdir(); (p/'ediciones'/'2026-12-24.html').write_text('<article class="nota" id="vista-a"><h1>fixture new</h1></article>')
  f=p/'docs'/'2026'/'12'/day/'old'/'index.html';f.parent.mkdir(parents=True);f.write_text('GUARD MUST PRESERVE')
  try:b.main()
  except SystemExit as e:assert expected in str(e),str(e)
  else:raise AssertionError('Safety guard failed')
  assert f.read_text()=='GUARD MUST PRESERVE'
with tempfile.TemporaryDirectory() as t:
 p=Path(t); shutil.copy2(ROOT/'build.py',p/'build.py')
 spec=importlib.util.spec_from_file_location('testbuild',p/'build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
 d=p/'docs';d.mkdir()
 raw='''<!DOCTYPE html><html lang="es"><head><link rel="canonical" href="https://www.notilatinos.com/"/></head><body><header>Viernes 25 de diciembre de 2026</header><main><article class="card"><h3><a href="/2026/12/24/fixture-old/">fixture-old</a></h3></article><article class="card"><h3><a href="/2026/12/25/fixture-new/">fixture-new</a></h3></article></main></body></html>'''
 for f in ('index.html','app/index.html','seccion/economia/index.html'):
  o=d/f;o.parent.mkdir(parents=True,exist_ok=True);o.write_text(raw)
 (d/'sitemap.xml').write_text('<urlset></urlset>')
 b.nl_ingles(dt.date(2026,12,25),[dt.date(2026,12,24),dt.date(2026,12,25)])
 for f in ['en/app/index.html','en/seccion/economia/index.html']:
  text=(d/f).read_text();assert 'fixture-new' in text and 'fixture-old' not in text and 'Friday, December 25, 2026' in text
 a=(d/'en/archivo/index.html').read_text();assert 'Friday, December 25, 2026' in a and '/edicion/2026-12-24/' in a and '/en/' in a
 assert '<lastmod>2026-12-25</lastmod>' in (d/'sitemap.xml').read_text()
print('Guards and next edition English test passed')
