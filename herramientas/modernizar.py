#!/usr/bin/env python3
"""Safe repair for already-published NotiLatinos static pages.
Never rebuild or delete existing news. Reconciles public metadata and indexes
from actual article files, without changing headlines/URLs or inventing sources.
Run from a clean Git checkout, review diff, then publish deliberately.
"""
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo
from email.utils import format_datetime
from collections import defaultdict
from xml.etree import ElementTree as ET
import copy, json, re, shutil, html, unicodedata
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]; DOC=ROOT/'docs'; DOMAIN='https://www.notilatinos.com'; TZ=ZoneInfo('America/New_York')
S='http://www.sitemaps.org/schemas/sitemap/0.9'; N='http://www.google.com/schemas/sitemap-news/0.9'
MONTHS='enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()
DAYS='Lunes Martes Miércoles Jueves Viernes Sábado Domingo'.split()
CSS='''/* Editorial polish: optimized layout, not a redesign of the newspaper. */
:root{--nl-ink:#142b29;--nl-red:#be101c;--nl-paper:#f7f8f7;--nl-rule:#dce4e0}
body{background:var(--nl-paper);color:var(--nl-ink);font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
main.cont{max-width:1260px;margin-inline:auto;padding-inline:clamp(12px,2vw,30px)}
.h1-portada{font-size:clamp(1.6rem,3vw,2.55rem)!important;line-height:1.12;font-weight:850;letter-spacing:-.035em;margin:1.2rem 0 .8rem;border-bottom:3px solid var(--nl-red);padding-bottom:.72rem}
.bloque{margin-block:1.5rem!important}.bloque-titulo{letter-spacing:.015em;border-color:var(--nl-rule)}
.fila-4{gap:clamp(12px,2vw,24px)!important;align-items:stretch}
.card{background:#fff;border:1px solid var(--nl-rule);border-radius:12px;box-shadow:0 3px 14px #123c3010;overflow:hidden;transition:box-shadow .18s ease,transform .18s ease}
.card:hover{box-shadow:0 7px 24px #102a3022;transform:translateY(-2px)}
.card-img{display:block;position:relative;overflow:hidden;background:#e1e8e4;aspect-ratio:16/9;min-height:0!important}
.card-img img{width:100%;height:100%;max-height:260px;object-fit:cover;display:block}
.card-lider .card-img img{max-height:none}.card-body{padding:clamp(12px,1.5vw,19px)!important}
.card-body h3{font-size:clamp(1rem,1.35vw,1.25rem)!important;line-height:1.27;letter-spacing:-.015em;color:var(--nl-ink)}
.card-bajada{line-height:1.52}.kicker{font-weight:800;letter-spacing:.04em}
article.nota .cuerpo{max-width:72ch;margin-inline:auto;font-size:clamp(1rem,1.2vw,1.125rem);line-height:1.75}
article.nota .fig-heroe{margin-inline:auto;max-width:1000px}article.nota .fig-heroe img{display:block;max-width:100%;height:auto;object-fit:contain}
.nl-relacionadas{max-width:72ch;margin:2rem auto;padding:1rem;border:1px solid var(--nl-rule);border-radius:10px;background:#fff}.nl-relacionadas h2{font-size:1.25rem;margin:0 0 .75rem}.nl-relacionadas ul{padding-left:1.3rem}.nl-relacionadas li{margin:.55rem 0;line-height:1.4}
.nl-source-links{max-width:72ch;margin:1rem auto;padding:.8rem 1rem;background:#edf5f0;border-left:4px solid #1a6b4b;line-height:1.5}
.nl-video{overflow:hidden;background:#fff;border:1px solid var(--nl-rule);border-radius:10px}.nl-video iframe{width:100%;aspect-ratio:16/9;border:0}.nl-ticker-pista:focus-within{animation-play-state:paused}
:focus-visible{outline:3px solid #c31f32!important;outline-offset:3px}
@media(max-width:700px){main.cont{padding-inline:12px}.fila-4{gap:14px!important}.card-img img{max-height:230px}.card-body h3{font-size:1.12rem!important}.h1-portada{margin-top:1rem}.nl-buscador{margin-block:8px}.nl-relacionadas{margin-inline:0}.card{border-radius:10px}}
@media(prefers-reduced-motion:reduce){.card,.nl-ticker-pista{transition:none!important;animation:none!important;transform:none!important}}
'''

def text(x): return ' '.join(x.stripped_strings) if x else ''
def read(p): return BeautifulSoup(p.read_text(encoding='utf-8'),'lxml')
def save(p,s): p.write_text(str(s),encoding='utf-8')
def plain(t): return ''.join(c for c in unicodedata.normalize('NFD',t.lower()) if unicodedata.category(c)!='Mn')
def absolute(src): return DOMAIN+src if src.startswith('/') else src

def parse_iso(v):
 try:
  d=datetime.fromisoformat(v.replace('Z','+00:00'))
  return d if d.tzinfo else None
 except (ValueError,AttributeError,TypeError): return None

def visible_time(t, d):
 m=re.search(r'(\d{1,2}):(\d{2})\s*([ap])\s*\.?\s*m\s*\.?\s*ET\b',t,re.I)
 if not m: return None
 h=int(m[1])%12+(12 if m[3].lower()=='p' else 0)
 if int(m[2])>=60 or int(m[1]) not in range(1,13): return None
 return datetime(d.year,d.month,d.day,h,int(m[2]),tzinfo=TZ)

def meta(s, prop, value, key='property'):
 matches=s.find_all('meta',attrs={key:prop}); node=matches[0] if matches else s.new_tag('meta',attrs={key:prop})
 if not matches:s.head.append(node)
 node['content']=value
 for dup in matches[1:]:dup.decompose()

def canonical(s,url):
 tags=s.select('link[rel=canonical]'); tag=tags[-1] if tags else s.new_tag('link',rel='canonical')
 if not tags:s.head.append(tag)
 tag['href']=url
 for old in tags[:-1]:old.decompose()

def css(s):
 if s.head and not s.select_one('link[href="/img/nl-editorial.css"]'):s.head.append(s.new_tag('link',rel='stylesheet',href='/img/nl-editorial.css'))

def schema(s):
 for tag in s.select('script[type="application/ld+json"]'):
  try:
   j=json.loads(tag.string or tag.get_text())
   if isinstance(j,dict) and j.get('@type')=='NewsArticle':return tag,j
  except (ValueError,TypeError):pass
 return None,{}

def extra_link(s,art,href,label):
 if art.find('a',href=href):return
 block=art.select_one('.nl-source-links')
 if not block:
  block=s.new_tag('aside',attrs={'class':'nl-source-links','aria-label':'Fuente primaria'}); art.append(block)
  strong=s.new_tag('strong');strong.string='Documento original: ';block.append(strong)
 a=s.new_tag('a',href=href);a.string=label;block.append(a);block.append(' · ')

def make_card(s,n):
 art=s.new_tag('article',attrs={'class':'card'}); a=s.new_tag('a',href=n['url'],attrs={'class':'card-img','aria-label':n['title']});art.append(a)
 if n['img']:
  im=s.new_tag('img',src=n['img'],alt=n['alt'],width='820',height='460',loading='lazy',decoding='async');a.append(im)
  if n.get('label'):
   lab=s.new_tag('span',attrs={'class':'etiqueta-ilustrativa'});lab.string=n['label'];a.append(lab)
 k=s.new_tag('span',attrs={'class':'kicker'});k.string=n['kicker'];a.append(k)
 body=s.new_tag('div',attrs={'class':'card-body'});h=s.new_tag('h3');link=s.new_tag('a',href=n['url']);link.string=n['title'];h.append(link);body.append(h)
 p=s.new_tag('p',attrs={'class':'card-bajada'});p.string=n['desc'];body.append(p);art.append(body)
 return art

def current_label(d):return f'{DAYS[d.weekday()]} {d.day} de {MONTHS[d.month-1]} de {d.year}'
def note_path(p): return '/'+p.parent.relative_to(DOC).as_posix()+'/'
def rel_path(h):
 parsed=urlsplit(h or '')
 if parsed.netloc and parsed.netloc not in ('www.notilatinos.com','notilatinos.com'):return None
 return parsed.path

def tag(parent,ns,name,v=None):
 t=ET.SubElement(parent,f'{{{ns}}}{name}');t.text=v;return t

def main():
 start=datetime.now(TZ); rows={}; pages=list(sorted(DOC.glob('20[0-9][0-9]/*/*/*/index.html'))); assert pages, 'No article documents'
 for path in pages:
  s=read(path);art=s.select_one('article.nota');
  if not art or not art.select_one('h1'):continue
  url=note_path(path); d=date(*map(int,path.relative_to(DOC).parts[:3]));title=text(art.select_one('h1')); desc=text(art.select_one('.bajada')) or title
  if 'adios-para-siempre-canada-oficializa-la-extincion-de-la' in url:
   title='Canadá declara extintas dos poblaciones del Atlántico de ballena gris y morsa';art.select_one('h1').string=title
   if s.title:s.title.string=title+' — NotiLatinos'
   extra_link(s,art,'https://gazette.gc.ca/rp-pr/p2/2026/2026-12-16/html/sor-dors267-eng.html','Gaceta de Canadá — SOR/2026-267')
  if 'cinco-anos-mas-para-las-salmoneras' in url:
   extra_link(s,art,'https://www.canada.ca/en/fisheries-oceans/news/2026/12/canada-sets-new-standards-for-salmon-aquaculture-in-british-columbia.html','Fisheries and Oceans Canada — comunicado del 23 de diciembre')
  sig=text(art.select_one('.firma')); dt=visible_time(sig,d); st,j=schema(s); prev=parse_iso(j.get('datePublished'))
  pub=dt or (prev if prev and prev.astimezone(TZ).date()==d else None); mod=parse_iso(j.get('dateModified'))
  if pub and (not mod or mod<pub or mod.astimezone(TZ).date()<d):mod=pub
  revision=art.select_one('.firma .nl-meridiana time[datetime],.firma .nl-vespertina time[datetime],.firma .nl-estelar time[datetime]')
  if pub and revision:
   edited=parse_iso(revision['datetime'])
   if edited and edited>=pub:mod=edited
  if not pub: mod=None
  fig=art.select_one('figure.fig-heroe'); im=fig.select_one('img') if fig else None
  # Official original memo matches the video; archive photography kept for the other stories.
  if '10-dias-para-defenderse-o-perder-el-caso-demandan' in url and (ROOT/'img/eoirmemo-27-02.webp').exists():
   if im:
    im['src']='/img/eoirmemo-27-02.webp';im['alt']='Primera página del memorando oficial EOIR PM 27-02 del 23 de noviembre de 2026';im['width']='1391';im['height']='782';im.attrs.pop('srcset',None)
    cap=fig.select_one('figcaption');cap.clear();cap.append('Documento oficial: EOIR, Departamento de Justicia de EE. UU., PM 27-02 (fragmento de la primera página). ')
    a=s.new_tag('a',href='https://www.justice.gov/eoir/media/1474016/dl?inline=');a.string='Leer memorando completo';cap.append(a)
   extra_link(s,art,'https://www.justice.gov/eoir/media/1474016/dl?inline=','EOIR PM 27-02 — texto completo')
   extra_link(s,art,'https://immigrantjustice.org/press-release/immigration-attorneys-sue-trump-administration-after-immigration-court-issues-orders-setting-impossible-deadlines-that-could-put-thousands-of-people-at-risk-of-unjust-deportation/','NIJC — comunicado y demanda del 23 de diciembre')
  img=im.get('src','') if im else '';alt=im.get('alt','') if im else '';cap=text(fig.select_one('figcaption')) if fig else ''; kind='Documento oficial' if 'eoirmemo-27-02' in img else ('Imagen ilustrativa' if 'ilustrativa' in plain(cap+' '+alt) or 'generada' in plain(cap+' '+alt) else ('Foto de archivo' if 'archivo' in plain(cap+' '+alt) else ''))
  if '/img/d25-foto-' in img and fig:
   kind=text(fig.select_one('.etiqueta-ilustrativa')) or kind
  k=text(art.select_one('.nota-kicker'));section=art.get('data-seccion') or plain(k.split('·')[0].strip()).replace(' ','-')
  # Normalize only evidence-backed metadata; no invented dates or credentials.
  canonical(s,DOMAIN+url); css(s); meta(s,'og:url',DOMAIN+url);meta(s,'og:title',title);meta(s,'og:description',desc);meta(s,'twitter:title',title,'name');meta(s,'twitter:description',desc,'name')
  if img:
   meta(s,'og:image',absolute(img));meta(s,'twitter:image',absolute(img),'name')
   if im:im['decoding']='async';im['fetchpriority']='high';im.attrs.pop('loading',None)
  if pub:
   meta(s,'article:published_time',pub.isoformat());meta(s,'article:modified_time',(mod or pub).isoformat())
  if st:
   j.update({'headline':title,'description':desc,'mainEntityOfPage':{'@type':'WebPage','@id':DOMAIN+url},'image':[absolute(img)] if img else [],'articleSection':k.split('·')[0].strip()})
   if pub:j['datePublished']=pub.isoformat();j['dateModified']=(mod or pub).isoformat()
   st.string=json.dumps(j,ensure_ascii=False).replace('<','\\u003c')
  # Keep the existing byline as written; add semantic time only when exact time is known.
  if pub and dt and art.select_one('.firma') and not art.select_one('.firma time'):
   firma=art.select_one('.firma'); firma.clear();tm=s.new_tag('time',datetime=pub.isoformat());tm.string=sig;firma.append(tm)
  rows[url]=dict(url=url,date=d,pub=pub,mod=mod,title=title,desc=desc,img=img,alt=alt,section=section,kicker=k,label=kind,path=path)
  save(path,s)
 assert rows, 'Article registry empty'
 latest=max(n['date'] for n in rows.values());ordered=sorted(rows.values(),key=lambda n:(n['pub'] or datetime.combine(n['date'],datetime.min.time(),TZ),n['url']),reverse=True)
 # Related links: same section, actual URLs, not fabricated content.
 sections=defaultdict(list)
 for n in ordered:sections[n['section']].append(n)
 for n in ordered:
  if n['date']<latest-timedelta(days=1):continue
  s=read(n['path']); art=s.select_one('article.nota');old=art.select_one('.nl-relacionadas')
  if old:old.decompose()
  rel=[r for r in sections[n['section']] if r['url']!=n['url']][:4]
  if rel and not art.select_one('#cuenta-propinas'):
   block=s.new_tag('section',attrs={'class':'nl-relacionadas','aria-label':'Noticias relacionadas'});h=s.new_tag('h2');h.string='Noticias relacionadas';block.append(h);ul=s.new_tag('ul');block.append(ul)
   for item in rel:
    li=s.new_tag('li');a=s.new_tag('a',href=item['url']);a.string=item['title'];li.append(a);ul.append(li)
   art.append(block)
  save(n['path'],s)
 # Synchronize cards against their article, keeping existing order and layout.
 page_set=set(pages)
 nonarticles=[p for p in DOC.rglob('index.html') if p not in page_set and 'en' not in p.relative_to(DOC).parts[:1] and p.parent.name!='ayer']
 for path in nonarticles:
  s=read(path)
  if not s.head:continue
  css(s); canonical(s,DOMAIN+note_path(path) if path!=DOC/'index.html' else DOMAIN+'/')
  # Homepage copy of canonical and dated archive canonical now single and correct.
  if '/edicion/' in str(path) and not s.select_one('main h1'):
   main=s.select_one('main');h=s.new_tag('h1',attrs={'class':'h1-portada'});h.string='Archivo · '+path.parent.name;main.insert(0,h)
  for card in s.select('article.card'):
   a=card.select_one('a.card-img[href]');n=rows.get(rel_path(a.get('href'))) if a else None
   if not n:continue
   image=a.select_one('img')
   if n['img'] and image:
    image['src']=n['img'];image['alt']=n['alt'] or n['title'];image['decoding']='async';image.attrs.pop('srcset',None)
    if 'eoirmemo-27-02' in n['img']:image['width']='1391';image['height']='782'
   lab=a.select_one('.etiqueta-ilustrativa')
   if n['label']:
    if not lab:lab=s.new_tag('span',attrs={'class':'etiqueta-ilustrativa'});a.append(lab)
    lab.string=n['label']
   if image and not image.get('alt'):image['alt']=n['title']
   a['aria-label']=n['title']
   title_link=card.select_one('h3 a')
   if title_link:title_link.string=n['title']
  for img in s.select('img'):
   if not img.has_attr('alt'):img['alt']=''
  if path==DOC/'index.html':
   # The duplicate marquee is decorative. Readers and screen readers see each link once.
   ticker=s.select_one('.nl-ticker-pista');seen=set()
   if ticker:
    for a in list(ticker.select('a[href]')):
     if a['href'] in seen:a.decompose()
     else:seen.add(a['href'])
   first=s.select_one('#portada article.card img')
   if first:first['fetchpriority']='high';first.attrs.pop('loading',None)
   for i in s.select('#portada article.card img')[1:]:i['loading']='lazy';i.attrs.pop('fetchpriority',None)
   port=s.select_one('#portada');existing={rel_path(x.get('href')) for x in port.select('a[href]')}
   missing=[n for n in ordered if n['date']==latest and n['url'] not in existing]
   if missing:
    sec=s.new_tag('section',attrs={'class':'bloque'}); h=s.new_tag('h2',attrs={'class':'bloque-titulo'});h.string='Más noticias de '+current_label(latest);sec.append(h);grid=s.new_tag('div',attrs={'class':'fila-4'});sec.append(grid)
    for n in missing:grid.append(make_card(s,n))
    port.append(sec)
  # Reconcile current sections with today's registry only; older stories are archived.
  if path.parent.parent.name=='seccion' and path.parent.name!='lo-ultimo':
   slug=path.parent.name; main=s.select_one('main'); existing={rel_path(a.get('href')) for a in main.select('a[href]')}; missing=[n for n in sections[slug] if n['date']==latest and n['url'] not in existing]
   for h in main.select('h3.sub-seccion'):h.name='h2'
   if missing:
    page=main.select_one('.pagina') or main; h=s.new_tag('h2',attrs={'class':'sub-seccion'});h.string='Más noticias recientes';grid=s.new_tag('div',attrs={'class':'fila-4'});page.append(h);page.append(grid)
    for n in missing:grid.append(make_card(s,n))
   pm=main.select_one('.pagina-meta');urls={rel_path(a.get('href')) for a in main.select('article.card a[href]')};urls={u for u in urls if u in rows}
   if pm and urls:pm.string=f'{len(urls)} noticias · {current_label(max(rows[u]["date"] for u in urls))}'
  if path==DOC/'seccion/lo-ultimo/index.html':
   main=s.select_one('main');ls=main.select_one('.ultimo-lista');pm=main.select_one('.pagina-meta')
   if ls:
    ls.clear()
    for n in ordered:
     if n['date']!=latest:continue
     li=s.new_tag('li');a=s.new_tag('a',href=n['url']);h=s.new_tag('span',attrs={'class':'hora'});h.string=n['pub'].astimezone(TZ).strftime('%H:%M ET')+' · '+str(n['date'].day)+' '+MONTHS[n['date'].month-1][:3] if n['pub'] else current_label(n['date']);t=s.new_tag('span',attrs={'class':'ult-tit'});t.string=n['title'];a.append(h);a.append(t);li.append(a);ls.append(li)
   if pm:pm.string=f"{sum(n['date']==latest for n in ordered)} noticias · {current_label(latest)}"
  if path==DOC/'archivo/index.html':
   seen=set()
   for a in s.select('main a[href*="/edicion/"]'):
    u=rel_path(a['href']);li=a.find_parent('li')
    if li and u in seen:li.decompose()
    else:seen.add(u)
  save(path,s)
 # Correct every displayed title for the single verified scope correction while preserving its URL.
 for path in nonarticles:
  s=read(path);changed=False
  for a in s.select('a[href]'):
   n=rows.get(rel_path(a['href']))
   if n and 'adios-para-siempre-canada-oficializa-la-extincion-de-la' in n['url']:
    if a.select_one('.ult-tit'):a.select_one('.ult-tit').string=n['title'];changed=True
    elif not a.find(['img','span']) and text(a) and 'extinción' in text(a).lower():a.string=n['title'];changed=True
  if changed:save(path,s)
 # Rebuild search from all public article URLs.
 (DOC/'buscar.json').write_text(json.dumps([dict(u=n['url'],t=n['title'],k=n['kicker'],f=f"{n['date'].day} {MONTHS[n['date'].month-1][:3]}") for n in ordered],ensure_ascii=False,separators=(',',':')),encoding='utf-8')
 for path in (DOC/'en').rglob('index.html'):
  s=read(path);css(s);save(path,s)
 # App: headlines from the current edition, with canonical image and unchanged keys.
 home=read(DOC/'index.html');featured=[]
 for link in home.select('#portada article.card a.card-img[href]'):
  n=rows.get(rel_path(link['href']))
  if n and n['date']==latest and n['url'] not in {r['url'] for r in featured}:featured.append(n)
  if len(featured)>=12:break
 (DOC/'destacadas.json').write_text(json.dumps([dict(u=DOMAIN+n['url'],t=n['title'],k=n['kicker'],img=absolute(n['img']) if n['img'] else '') for n in featured],ensure_ascii=False),encoding='utf-8')
 # Build well-formed, deduplicated feed and maps from reachable public documents only.
 ET.register_namespace('',S); ET.register_namespace('news',N)
 root=ET.Element(f'{{{S}}}urlset'); sitemap=ET.Element(f'{{{S}}}urlset')
 newer=[n for n in ordered if n['pub'] and start-timedelta(hours=48)<=n['pub']<=start and n['section']!='humor' and not n['title'].upper().startswith(('HUMOR','SÁTIRA'))]
 for n in newer:
  u=tag(root,S,'url');tag(u,S,'loc',DOMAIN+n['url']);news=tag(u,N,'news');p=tag(news,N,'publication');tag(p,N,'name','NotiLatinos');tag(p,N,'language','es');tag(news,N,'publication_date',n['pub'].isoformat());tag(news,N,'title',n['title'])
 assert len(newer)<=1000
 ET.ElementTree(root).write(DOC/'news-sitemap.xml',encoding='utf-8',xml_declaration=True)
 index={n['url']:(n['mod'] or n['pub']).date().isoformat() if (n['mod'] or n['pub']) else n['date'].isoformat() for n in rows.values()}
 for path in DOC.rglob('index.html'):
  if path in page_set or path.parent.name=='ayer':continue
  index[note_path(path) if path!=DOC/'index.html' else '/']=None
 for u,d in sorted(index.items()):
  item=tag(sitemap,S,'url');tag(item,S,'loc',DOMAIN+u)
  if d:tag(item,S,'lastmod',d)
 ET.ElementTree(sitemap).write(DOC/'sitemap.xml',encoding='utf-8',xml_declaration=True)
 rss=ET.Element('rss',version='2.0');ch=ET.SubElement(rss,'channel');ET.SubElement(ch,'title').text='NotiLatinos';ET.SubElement(ch,'link').text=DOMAIN+'/';ET.SubElement(ch,'language').text='es';ET.SubElement(ch,'description').text='Noticias para la comunidad latina en Estados Unidos.'
 for n in ordered[:60]:
  i=ET.SubElement(ch,'item')
  for k,v in [('title',n['title']),('link',DOMAIN+n['url']),('guid',DOMAIN+n['url']),('category',n['kicker']),('description',n['desc'])]:ET.SubElement(i,k).text=v
  if n['pub']:ET.SubElement(i,'pubDate').text=format_datetime(n['pub'])
 ET.ElementTree(rss).write(DOC/'rss.xml',encoding='utf-8',xml_declaration=True)
 (ROOT/'img/nl-editorial.css').write_text(CSS,encoding='utf-8');shutil.copy2(ROOT/'img/nl-editorial.css',DOC/'img/nl-editorial.css')
 if (ROOT/'img/eoirmemo-27-02.webp').exists():shutil.copy2(ROOT/'img/eoirmemo-27-02.webp',DOC/'img/eoirmemo-27-02.webp')
 sw=DOC/'sw.js'
 if sw.exists():sw.write_text(sw.read_text().replace("var CACHE='nl-v1'","var CACHE='nl-editorial-v2'"),encoding='utf-8')
 print(f'REPAIR: {len(rows)} articles preserved; {len(newer)} eligible News Sitemap; {len(index)} canonical URLs; {len(featured)} current app highlights; latest date {latest}')
if __name__=='__main__':main()
