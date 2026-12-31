"""Cierre editorial NotiLatinos. Se ejecuta al construir el sitio sin tocar los archivos históricos de origen."""
import hashlib, json, re
from pathlib import Path
from html import escape
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
SITE="https://www.notilatinos.com"
AUTHOR='/redaccion/'
NAME='Redacción NotiLatinos'
NAV={'/quienes-somos/':'Quiénes somos','/privacidad/':'Privacidad','/terminos/':'Términos','/contacto/':'Contacto','/correcciones/':'Correcciones',AUTHOR:'Redacción'}

def digest(node):
    return hashlib.sha256(node.get_text(' ',strip=True).encode()).hexdigest()

def revisar(doc):
    """Aplicar solo sobre las versiones revisadas. Omitir cambios posteriores de otros editores."""
    doc=Path(doc)
    changes=json.loads((ROOT/'herramientas/revision_dic30.json').read_text())
    applied=[]
    for url,rev in changes.items():
        p=doc/url.strip('/')/'index.html'
        if not p.exists():continue
        s=BeautifulSoup(p.read_text(),'lxml')
        a=s.select_one('article.nota')
        if not a or not a.select_one('.cuerpo'): continue
        c=a.select_one('.cuerpo')
        if digest(c)!=rev['prev'] or a.h1.text!=rev['oldtitle'] or a.select_one('.bajada').text!=rev['olddesc']:
            print('Sin sobrescribir versión diferente:',url)
            continue
        body=BeautifulSoup(rev['body'],'lxml').select_one('.cuerpo')
        assert len(c.select('video'))==len(body.select('video'))
        c.replace_with(body)
        a.h1.string=rev['title']
        a.select_one('.bajada').string=rev['desc']
        s.title.string=rev['title']+' — NotiLatinos'
        tm=s.new_tag('time',attrs={'datetime':rev['modified'],'class':'nl-revision'})
        tm.string='Última actualización: '+rev['time']
        a.select_one('.firma').append(s.new_tag('br'))
        a.select_one('.firma').append(tm)
        for el in s.select('meta[name="description"],meta[property="og:description"],meta[name="twitter:description"]'):el['content']=rev['desc']
        for el in s.select('meta[property="og:title"],meta[name="twitter:title"]'):el['content']=rev['title']
        for el in s.select('script[type="application/ld+json"]'):
            data=json.loads(el.string)
            if isinstance(data,dict) and data.get('@type')=='NewsArticle':
                data.update(headline=rev['title'],description=rev['desc'],dateModified=rev['modified'])
                el.string=json.dumps(data,ensure_ascii=False).replace('<','\\u003c')
        p.write_text(str(s))
        applied.append(url)
    return applied

def terminar(doc):
    """Firma enlazada y datos del editor. No asignar una firma individual sin autoría verificada."""
    doc=Path(doc)
    pub=re.compile(r'<p\b[^>]*class="firma"[^>]*>.*?</p>',re.S)
    def firma(m):
        f=m[0]
        if 'rel="author"' in f or '<a ' in f:return f
        return f.replace(NAME,'<a rel="author" href="/redaccion/" style="color:inherit;text-decoration:underline">'+NAME+'</a>',1)
    def pie(m):
        f=m[0]
        missing=[f'<a style="color:inherit;text-decoration:underline" href="{url}">{label}</a>' for url,label in NAV.items() if 'href="'+url+'"' not in f]
        if not missing:return f
        return f[:-9]+'<nav class="nl-transparencia" aria-label="Transparencia editorial" style="display:block;text-align:center;font-size:15px;padding:12px">'+' · '.join(missing)+'</nav></footer>'
    def schema(m):
        data=json.loads(m[2])
        if not isinstance(data,dict) or data.get('@type')!='NewsArticle':return m[0]
        author=data.get('author')
        if not isinstance(author,dict) or author.get('name')!=NAME:return m[0]
        author['url']=SITE+AUTHOR
        return m[1]+json.dumps(data,ensure_ascii=False).replace('<','\\u003c')+m[3]
    for p in doc.rglob('*.html'):
        h=original=p.read_text()
        if '<article class="nota"' in h:
            h=pub.sub(firma,h)
            h=re.sub(r'(<script[^>]+type="application/ld\+json"[^>]*>)(.*?)(</script>)',schema,h,flags=re.S)
        if '</footer>' not in h and '</body>' in h:
            h=h.replace('</body>','<footer></footer></body>',1)
        h=re.sub('<footer\\b[^>]*>.*?</footer>',pie,h,flags=re.S)
        if h!=original:p.write_text(h)
