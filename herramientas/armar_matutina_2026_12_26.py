from pathlib import Path
from bs4 import BeautifulSoup
from html import escape as esc
import json,datetime as dt
from zoneinfo import ZoneInfo
from notas_matutina_2026_12_26 import NOTAS
R=Path(__file__).resolve().parents[1]
NOMBRES={'estados-unidos':'Estados Unidos','justicia':'Justicia','politica':'Política','economia':'Economía','colombia':'Colombia','nicaragua':'Nicaragua','canada':'Canadá','salud':'Salud'}
credits=json.loads((R/'herramientas/fotos_matutina_2026_12_26.json').read_text())
def url(n):return f'/2026/12/26/{n[1]}/'
def image(n):return '/img/d26-m-'+n[-1]+'.webp'
def card(n):
 sec,slug,title,bajada,*_=n
 return f'<article class="card"><a class="card-img" href="{url(n)}" aria-label="{esc(title)}"><img src="{image(n)}" alt="{esc(credits[n[-1]]["caption"])}" loading="lazy" decoding="async"/><span class="etiqueta-ilustrativa">Foto de archivo</span><span class="kicker">{NOMBRES[sec]}</span></a><div class="card-body"><h3><a href="{url(n)}">{esc(title)}</a></h3><p class="card-bajada">{esc(bajada)}</p><a class="btn" href="{url(n)}">Leer la nota →</a></div></article>'
def article(n,pub,hora):
 sec,slug,title,bajada,pars,en,ens,sources,key=n
 c=credits[key];lic=f'<a href="{esc(c["license_url"])}" rel="noopener">{esc(c["license"])}</a>'
 attrib=f'{esc(c["caption"])} <span class="credito">{esc(c["author"])} · {lic} · <a href="{esc(c["source"])}" rel="noopener">Fotografía original</a>. Redimensionada y convertida a WebP; adaptaciones CC BY-SA bajo la misma licencia.</span>'
 cp=''.join(f'<p>{esc(p)}</p>' for p in pars)
 cp+=f'<h2>Fuentes</h2><ul class="fuentes">'+''.join(f'<li><a href="{esc(u)}" rel="noopener">{esc(t)}</a></li>' for t,u in sources)+'</ul>'
 return f'<article class="nota" id="vista-d26-dot-{slug}" data-permalink="{url(n)}" data-seccion="{sec}" hidden><div class="nota-inner"><nav class="migas migas-nota"><a href="/">← Portada</a> / <a href="/seccion/{sec}/">{NOMBRES[sec]}</a></nav><p class="nota-kicker">{NOMBRES[sec]} · 26 de diciembre · Matutina</p><h1>{esc(title)}</h1><p class="bajada">{esc(bajada)}</p><p class="firma"><time datetime="{pub}">Redacción NotiLatinos · Sábado 26 de diciembre de 2026 · {hora} ET</time></p><figure class="fig-heroe"><img src="{image(n)}" alt="{esc(c["caption"])}" decoding="async" fetchpriority="high"/><span class="etiqueta-ilustrativa">Foto de archivo</span><figcaption>{attrib}</figcaption></figure><div class="cuerpo">{cp}</div></div></article>'
def main():
 now=dt.datetime.now(ZoneInfo('America/New_York'));assert now.date()==dt.date(2026,12,26),now
 stamp=now.isoformat(timespec='seconds');hora=now.strftime('%I:%M').lstrip('0')+(' a. m.' if now.hour<12 else ' p. m.')
 p=R/'ediciones/2026-12-26.html';s=BeautifulSoup(p.read_text(),'lxml')
 old={x.get('data-permalink') for x in s.select('article.nota')};assert len(old)==10 and not old.intersection(url(n) for n in NOTAS)
 assert len({x['data-seccion'] for x in s.select('article.nota')}|{n[0] for n in NOTAS})==15
 frag=lambda h:BeautifulSoup(h,'lxml').body.contents[0]
 port=s.find(id='portada');h=port.find(class_='h1-portada')
 h.string='NotiLatinos: noticias latinas en EE. UU. · Edición N.º 8 · Matutina, sábado 26 de diciembre de 2026'
 for sec in port.select('section.bloque'):
  ti=sec.find('h2')
  if ti and '3:45 a. m. ET' in ti.get_text():ti.string='Archivo del corte matutino inicial · '+ti.get_text()
 v='/videos/2026-12-26/resumen-matutina.mp4'
 chosen=[('/2026/12/26/madre-deportada-ghana-regresa-colorado-nochebuena/','Colorado'),('/2026/12/26/eb5-inversion-minima-sube-1-25-millones-enero-2027/','EB-5'),(url(NOTAS[0]),'Vuelos'),(url(NOTAS[1]),'Justicia'),(url(NOTAS[4]),'Colombia'),('/2026/12/26/nba-navidad-jokic-triple-doble-sixers-lakers-thunder/','NBA'),(url(NOTAS[7]),'Salud')]
 links=' · '.join(f'<a href="{u}">{esc(t)}</a>' for u,t in chosen)
 video=''
 if (R/v.lstrip('/')).is_file():
  video=f'<div class="bloque" id="resumen-matutina-2026-12-26"><h2 class="bloque-titulo">Video: siete noticias de la edición matutina · 26 de diciembre</h2><video controls playsinline preload="metadata" poster="/img/d26-m-resumen-portada.jpg" style="display:block;width:100%;max-width:360px;margin:1rem auto;background:#111" aria-label="Resumen audiovisual de siete noticias"><source src="{v}" type="video/mp4"/><track kind="captions" src="/videos/2026-12-26/resumen-matutina.vtt" srclang="es" label="Español"/></video><p>Lee las siete notas: {links}.</p><p>Guion, narración y música originales. Imágenes de archivo y documento oficial identificados en pantalla; fuentes y licencias en cada nota.</p></div>'
 h.insert_after(frag(f'<section class="bloque" id="matutina-2026-12-26"><h2 class="bloque-titulo">Edición matutina del 26 de diciembre · {hora} ET</h2><div class="fila-4">'+''.join(card(n) for n in NOTAS)+'</div>'+video+'</section>'))
 ul=port.select_one('ul.ultimo-lista')
 if ul:
  for n in reversed(NOTAS):ul.insert(0,frag(f'<li><a href="{url(n)}"><span class="hora">{hora} ET · 26 dic</span><span class="ult-tit">{esc(n[2])}</span></a></li>'))
 for n in NOTAS:s.find('main').append(frag(article(n,stamp,hora)))
 # Individual legal explainer on the original story, preserving the article date.
 iv='/videos/2026-12-26/colorado-matutina.mp4'
 if (R/iv.lstrip('/')).is_file():
  col=s.select_one('article.nota[data-permalink="/2026/12/26/madre-deportada-ghana-regresa-colorado-nochebuena/"] .cuerpo')
  assert col
  col.insert(0,frag(f'<div><h2>La historia explicada en video</h2><video controls playsinline preload="metadata" poster="/img/d26-m-colorado-portada.jpg" style="display:block;width:100%;max-width:400px;margin:1rem auto;background:#111"><source src="{iv}" type="video/mp4"/><track kind="captions" src="/videos/2026-12-26/colorado-matutina.vtt" srclang="es" label="Español"/></video><p>Video original de NotiLatinos. La imagen del tribunal es de archivo; se muestra la orden auténtica del documento 27. Créditos y enlaces en esta nota.</p></div>'))
 bf=s.find(class_='barra-fecha')
 if bf:bf.string=f'Sábado 26 de diciembre de 2026 · Edición N.º 8 · Matutina {hora} ET'
 assert old.issubset({a.get('data-permalink') for a in s.select('article.nota')})
 p.write_text(str(s))
 tf=R/'traducciones-en.json';tr=json.loads(tf.read_text());tr.update({url(n):[n[5],n[6]] for n in NOTAS});tf.write_text(json.dumps(tr,ensure_ascii=False,indent=2)+'\n')
 print('8 notas nuevas; 18 en total; 15 secciones; 10 notas originales conservadas',stamp)
if __name__=='__main__':main()
