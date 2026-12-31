"""Detecta copias literales, no sustituye la verificación de hechos ni la revisión humana."""
import re, json, itertools, unicodedata
from collections import defaultdict, Counter
from pathlib import Path
from bs4 import BeautifulSoup
root=Path(__file__).resolve().parents[1]/'docs'
rows=[]
terms=defaultdict(list)
issues=[]
def words(t):
    return re.findall('[a-z0-9]+',unicodedata.normalize('NFKD',t.lower()).encode('ascii','ignore').decode())
for p in sorted(root.glob('20??/*/*/*/index.html')):
    url='/'+str(p.parent.relative_to(root))+'/'
    h=p.read_text()
    a=BeautifulSoup(h.partition('<article class="nota"')[2].split('</article>')[0],'lxml')
    if not a.select_one('.cuerpo'):
        issues.append(('sin cuerpo',url))
        continue
    if a.select('.edicion-anterior') or len(a.select('.actualizacion,.actualizacion-editorial'))>1:issues.append(('versiones apiladas',url))
    w=words(' '.join(x.get_text(' ',strip=True) for x in a.select('.cuerpo p') if not x.select_one('a')))
    grams=set(zip(*(w[k:] for k in range(7))))
    for g in grams:terms[g].append(len(rows))
    rows.append((url,len(grams)))
pairs=Counter()
for ids in terms.values():
    if len(ids)<=20:pairs.update(itertools.combinations(ids,2))
for (i,j),n in pairs.items():
    if n>=12 and 2*n>=min(rows[i][1],rows[j][1]):issues.append(('revisar coincidencia',rows[i][0],rows[j][0]))
print(len(rows),'notas examinadas;',len(issues),'alertas de revisión editorial')
for x in issues:print(*x)
if issues:raise SystemExit(1)
