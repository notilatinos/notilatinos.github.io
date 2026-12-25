from pathlib import Path
from bs4 import BeautifulSoup
import json,re
root=Path(__file__).resolve().parents[1];docs=root/'docs'
articles=json.loads((docs/'buscar.json').read_text())
days=sorted({x['u'][1:11] for x in articles})
latest=days[-1];yesterday=days[-2]
today={x['u'] for x in articles if x['u'][1:11]==latest}
old={x['u'] for x in articles if x['u'][1:11]==yesterday}
def soup(p):return BeautifulSoup(p.read_text(),'lxml')
current=set()
for p in sorted((docs/'seccion').glob('*/index.html')):
 s=soup(p); links={a['href'] for a in s.select('.card h3 a[href]')}
 links.update(a['href'] for a in s.select('.ultimo-lista a[href]') if re.match(r'/2026/\d\d/\d\d/',a['href']))
 assert links <= today,(p,links-today)
 assert s.find('a',href='/archivo/'),p
 if p.parent.name!='lo-ultimo':current.update(links)
 print(p.parent.name,len(links))
assert current==today,(today-current,current-today)
h=soup(docs/'index.html');homepage={a['href'] for a in h.select('#portada .card h3 a[href]')};assert homepage==today,(today-homepage,homepage-today)
a=soup(docs/'edicion'/yesterday.replace('/','-')/'index.html');archive={a['href'] for a in a.select('a[href]')}
assert old <= archive,old-archive
for x in articles:assert (docs/x['u'].strip('/')/'index.html').is_file(),x
print('Archive and all current section pages OK',len(articles),'articles',len(today),'today',len(old),'yesterday')
