#!/usr/bin/env python3
"""Arma el sitio estático de NotiLatinos.

Entrada:  ediciones/AAAA-MM-DD.html  (cada edición diaria en un solo archivo,
          con la portada, las secciones y todas las notas dentro)
          img/                        (fotos)
Salida:   docs/                       (lo que publica GitHub Pages)

Cada nota recibe su propia dirección permanente:
    https://www.notilatinos.com/AAAA/MM/DD/titulo-de-la-nota/
con su título, descripción, foto para redes, datos para Google News,
sitemap y RSS. Los enlaces viejos con "#/nota/..." se redirigen solos.
"""
import copy, datetime as dt, glob, html, json, os, re, shutil, unicodedata
from email.utils import format_datetime
from bs4 import BeautifulSoup

DOM = "https://www.notilatinos.com"
RAIZ = os.path.dirname(os.path.abspath(__file__))
SAL = os.path.join(RAIZ, "docs")
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def slugify(t, n=70):
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    if len(t) > n:
        t = t[:n].rsplit("-", 1)[0]
    return t or "nota"


def norm(t):
    return slugify(t, 400)


def texto(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)) if el else ""


def escribir(ruta_rel, contenido):
    ruta = os.path.join(SAL, ruta_rel)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(contenido)


# ---------------------------------------------------------------- ediciones
def cargar_ediciones():
    eds = []
    for f in sorted(glob.glob(os.path.join(RAIZ, "ediciones", "*.html"))):
        fecha = dt.date.fromisoformat(os.path.basename(f)[:10])
        with open(f, encoding="utf-8") as fh:
            eds.append((fecha, BeautifulSoup(fh.read(), "lxml")))
    if not eds:
        raise SystemExit("No hay ediciones en ediciones/")
    return eds


def notas_de(soup):
    return soup.select("article.nota[id^=vista-]")


# --------------------------------------------------------------- registro
def construir_registro(eds):
    """Asigna a cada nota una URL permanente. Una nota que se repite en
    ediciones siguientes (mismo titular) conserva la URL del primer día."""
    por_titulo, usadas = {}, set()
    mapas = []          # por edición: slug -> url
    notas = []          # cada nota publicada una sola vez
    for fecha, soup in eds:
        mapa = {}
        for art in notas_de(soup):
            slug = art["id"][len("vista-"):]
            h1 = art.find("h1")
            titulo = texto(h1)
            clave = norm(titulo)
            if clave in por_titulo:
                mapa[slug] = por_titulo[clave]["url"]
                continue
            base = f"/{fecha:%Y/%m/%d}/{slugify(titulo)}/"
            url, i = base, 2
            while url in usadas:
                url = base[:-1] + f"-{i}/"; i += 1
            usadas.add(url)
            info = {"url": url, "fecha": fecha, "slug": slug, "titulo": titulo,
                    "art": art, "soup": soup,
                    "seccion": art.get("data-seccion", "")}
            por_titulo[clave] = info
            mapa[slug] = url
            notas.append(info)
        mapas.append(mapa)
    return notas, mapas


# ------------------------------------------------------------ reescritura
def ruta_de_hash(h, mapa):
    h = re.sub(r"^#/?", "", h or "")
    p = h.split("/")
    if not h or h == "portada":
        return "/"
    if p[0] == "seccion" and len(p) > 1:
        return f"/seccion/{p[1]}/"
    if p[0] == "contacto":
        return "/contacto/"
    if p[0] == "nota" and len(p) > 1:
        return mapa.get("/".join(p[1:]), "/")
    if h in mapa:
        return mapa[h]
    return None


def reescribir(nodo, mapa):
    for a in nodo.find_all("a", href=True):
        h = a["href"]
        if h.startswith("#/") or (h.startswith("#") and len(h) > 1):
            nueva = ruta_de_hash(h, mapa)
            if nueva:
                a["href"] = nueva
        elif h.startswith("https://www.notilatinos.com/#/"):
            nueva = ruta_de_hash(h.split("#", 1)[1], mapa)
            if nueva:
                a["href"] = DOM + nueva
    for el in nodo.find_all(src=True):
        el["src"] = re.sub(r"^(\.\./)*img/", "/img/", el["src"])
    for el in nodo.find_all("link", href=True):
        el["href"] = re.sub(r"^(\.\./)*img/", "/img/", el["href"])
    for el in nodo.find_all(["img", "source"], srcset=True):
        el["srcset"] = re.sub(r"(\.\./)*img/", "/img/", el["srcset"])


# ------------------------------------------------------------- plantillas
def plantilla(soup, mapa, fecha=None):
    """Devuelve (head_css, cabecera, pie, script_comparte) ya reescritos."""
    s = copy.copy(soup)
    estilo = str(s.find("style"))
    fuentes = "".join(str(l) for l in s.find_all("link")
                      if "fonts" in (l.get("href") or ""))
    cab = s.find("header")
    pie = s.find("footer")
    for n in (cab, pie):
        reescribir(n, mapa)
    if fecha is not None and cab is not None:
        num = (fecha - dt.date(2026, 12, 19)).days + 1
        dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        barra = s.new_tag("div", attrs={"class": "fecha-edicion", "style": "background:var(--petroleo,#07332f);color:#fff;text-align:center;padding:8px 10px;font-weight:700;letter-spacing:.04em"})
        barra.string = f"{dias[fecha.weekday()]} {fecha.day} de {MESES[fecha.month-1]} de {fecha.year} · Edición N.º {num}"
        cab.append(barra)
    if cab is not None and not cab.find(attrs={"class": "acerca-fijo"}):
        acerca = s.new_tag("section", attrs={"class": "acerca-fijo", "aria-label": "Acerca de NotiLatinos",
            "style": "background:#fff8e6;color:#17302c;text-align:center;padding:10px 14px;font-size:14px;line-height:1.45;border-bottom:3px solid #f2b705"})
        strong = s.new_tag("strong"); strong.string = "Acerca de NotiLatinos: "
        acerca.append(strong)
        acerca.append("somos un periódico digital en español para la comunidad latina en Estados Unidos, con la inmigración como tema central. ")
        for ruta, txt in [("/quienes-somos/", "Quiénes somos"), ("/contacto/", "Contacto"), ("/archivo/", "Archivo")]:
            a = s.new_tag("a", href=ruta, attrs={"style": "font-weight:700;color:#07332f"}); a.string = txt
            acerca.append(a); acerca.append(" · ")
        cab.insert(0, acerca)
    # NL_MEJORAS: nav completa, ticker y buscador visible en cabecera
    nav = cab.find("nav", attrs={"class": "nav"}) if cab is not None else None
    if nav is not None and not nav.find("a", href="/seccion/colombia/"):
        for ruta, txt in [("/seccion/colombia/","Colombia"),("/seccion/lo-ultimo/","Lo último"),
                          ("/videos/","▶ Videos"),("/archivo/","Archivo")]:
            a=s.new_tag("a", href=ruta); a.string=txt; nav.append(a)
    if cab is not None and not cab.find(attrs={"class":"nl-ticker"}):
        items=[]
        for li in s.select(".ultimo-lista li a[href]")[:8]:
            t=texto(li.select_one(".ult-tit")) or texto(li)
            if t: items.append('<a href="%s">%s</a>' % (li["href"], html.escape(t)))
        tick=""
        if items:
            pista="".join(items)
            tick=('<div class="nl-ticker"><span class="nl-ticker-tag">ÚLTIMAS NOTICIAS</span>'
                  '<div class="nl-ticker-ventana"><div class="nl-ticker-pista">'
                  +pista+pista+'</div></div></div>')
        extra=BeautifulSoup(tick+'<div class="nl-navidad">🎄 ¡Feliz Navidad! '
            'Gracias por acompañarnos — NotiLatinos</div>'
            '<div class="buscador nl-buscador" role="search">'
            '<input id="busca" type="search" autocomplete="off" '
            'placeholder="🔎 Buscar noticias por tema, país o fecha…" '
            'aria-label="Buscar noticias"><div id="busca-res" hidden></div></div>',
            "lxml")
        for el in list(extra.body.children): cab.append(el.extract())
    legales = s.new_tag("nav", attrs={"class": "pie-paginas", "aria-label": "El periódico",
                                     "style": "text-align:center;padding:14px 10px;font-size:15px"})
    for i, (ruta, txt) in enumerate([("/quienes-somos/", "Quiénes somos"), ("/normas-editoriales/", "Normas editoriales"),
                                     ("/app/", "📲 App y suscripción"), ("/contacto/", "Contacto"), ("/privacidad/", "Política de privacidad"),
                                     ("/terminos/", "Términos de uso"), ("/archivo/", "Archivo de ediciones")]):
        if i: legales.append(" · ")
        a = s.new_tag("a", href=ruta); a.string = txt; legales.append(a)
    pie.append(legales)
    scripts = [x.string or "" for x in s.find_all("script")]
    comparte = next((x for x in scripts if "compartir" in x and "ICO" in x), "")
    comparte = comparte.replace("'https://www.notilatinos.com/#/nota/'+slug",
                                "(document.querySelector('link[rel=canonical]')||{}).href||location.href")
    return estilo, fuentes, str(cab), str(pie), comparte


# NL_MEJORAS 24 dic 2026: ticker, buscador visible, nav completa, videos propios.
# Regla de imagen: rostro reconocible de la figura nombrada e identidad real
# del equipo (uniforme/logo) con foto de derechos verificados y crédito;
# nunca imagen genérica cuando exista una real lícita. Sin copiar a otros medios.
NL_VIDEOS=[("9EfF3vccLSc","Las 7 noticias más destacadas · 8:00 a. m. Miami"),
 ("OaXQhFAmDaU","Las 7 noticias más destacadas · 3:00 a. m. Miami"),
 ("Rk42_3-ce8Q","¡Feliz Navidad! De nuestra familia NotiLatinos a la tuya"),
 ("Jk0yCMeRX_w","¡ICE apunta a Houston!"),
 ("-WF_Y0WcNXY","7 noticias que sacuden la víspera de Navidad")]
def nl_videos_html():
    cards="".join(
      '<div class="nl-video"><iframe loading="lazy" '
      'src="https://www.youtube-nocookie.com/embed/%s" title="%s — NotiLatinos" '
      'allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>'
      '<p>%s</p></div>' % (v, html.escape(t), html.escape(t)) for v,t in NL_VIDEOS)
    return ('<section class="bloque nl-videos" id="videos" aria-label="Videos">'
            '<h2>▶ Videos NotiLatinos</h2><p>Del canal oficial @NotiLatinos.</p>'
            '<div class="nl-videos-grid">'+cards+'</div></section>')

NL_CSS='<style id="nl-mejoras">\n.cabecera .nav{position:sticky;top:0;z-index:50;background:#07332f;padding:8px 6px;border-radius:0 0 8px 8px}\n.cabecera .nav a{color:#fff!important;font-weight:700;padding:6px 8px;white-space:nowrap}\n.cabecera .nav a.activa{background:#e70300;border-radius:6px}\n.nl-ticker{background:#e70300;color:#fff;overflow:hidden;display:flex;align-items:center;gap:10px;padding:8px 12px;font-weight:700}\n.nl-ticker .nl-ticker-tag{background:#f2b705;color:#17302c;padding:2px 8px;border-radius:4px;white-space:nowrap}\n.nl-ticker-ventana{overflow:hidden;flex:1}\n.nl-ticker-pista{display:inline-flex;gap:36px;white-space:nowrap;animation:nl-tick 60s linear infinite}\n.nl-ticker:hover .nl-ticker-pista{animation-play-state:paused}\n.nl-ticker a{color:#fff;text-decoration:none}\n@keyframes nl-tick{from{transform:translateX(0)}to{transform:translateX(-50%)}}\n.nl-buscador{position:relative;max-width:720px;margin:12px auto;padding:0 12px}\n.nl-buscador input{width:100%;box-sizing:border-box;padding:12px 14px;font-size:16px;border:2px solid #07332f;border-radius:10px}\n#busca-res{position:absolute;left:12px;right:12px;top:52px;background:#fff;border:1px solid #ccc;border-radius:10px;box-shadow:0 12px 30px rgba(0,0,0,.18);z-index:60;overflow:hidden}\n#busca-res a{display:block;padding:10px 12px;color:#17302c;text-decoration:none;border-bottom:1px solid #eee}\n#busca-res .k{display:block;font-size:12px;color:#b30000;font-weight:700}\n.nl-videos{background:#07332f;color:#fff;padding:18px 14px;border-radius:12px;margin:22px 0}\n.nl-videos h2{color:#f2b705;margin:0 0 6px}\n.nl-videos-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}\n.nl-video iframe{width:100%;aspect-ratio:16/9;border:0;border-radius:10px;background:#000}\n.nl-video p{margin:6px 0 0;font-weight:700}\n.nl-navidad{background:linear-gradient(90deg,#b30000,#e70300);color:#fff;text-align:center;padding:10px;font-weight:800}\n</style>'
BUSCADOR_JS = """
(function(){
  var inp=document.getElementById('busca'), caja=document.getElementById('busca-res');
  if(!inp||!caja) return;
  var NOTAS=null;
  function norm(t){return t.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');}
  function cargar(cb){ if(NOTAS) return cb();
    fetch('/buscar.json').then(function(r){return r.json();}).then(function(d){NOTAS=d;cb();}).catch(function(){}); }
  function esc(t){return t.replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
  inp.addEventListener('input',function(){
    var q=norm(inp.value.trim());
    if(q.length<2){caja.hidden=true;caja.innerHTML='';return;}
    cargar(function(){
      var res=NOTAS.filter(function(n){return norm(n.t+' '+n.k).indexOf(q)>-1;}).slice(0,8);
      caja.innerHTML=res.length?res.map(function(n){
        return '<a href="'+n.u+'"><span class="k">'+esc(n.k)+' · '+esc(n.f)+'</span><span class="t">'+esc(n.t)+'</span></a>';
      }).join(''):'<div class="busca-vacio">Sin resultados para esa búsqueda.</div>';
      caja.hidden=false;
    });
  });
  document.addEventListener('click',function(e){
    if(!e.target.closest('.buscador')) caja.hidden=true;
    var b=e.target.closest&&e.target.closest('.card-bajada');
    if(b){var t=b.closest('.card'),a=t&&t.querySelector('a.btn'); if(a) location.href=a.getAttribute('href');}
  });
})();
"""



# ---------------- App instalable (PWA) y suscripción ----------------
def cfg_app():
    try:
        return json.load(open(os.path.join(RAIZ, "suscripcion.json"), encoding="utf-8"))
    except Exception:
        return {}

def app_head(c):
    h = ('<link rel="manifest" href="/manifest.webmanifest">\n'
         '<meta name="theme-color" content="#e70300">\n'
         '<meta name="apple-mobile-web-app-capable" content="yes">\n'
         '<meta name="mobile-web-app-capable" content="yes">\n'
         '<meta name="apple-mobile-web-app-title" content="NotiLatinos">\n'
         '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n'
         '<link rel="apple-touch-icon" href="/app/apple-touch-icon.png">\n')
    if c.get("onesignal_app_id"):
        h += ('<script src="https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.page.js" defer></script>\n'
              '<script>window.OneSignalDeferred=window.OneSignalDeferred||[];'
              'OneSignalDeferred.push(async function(OneSignal){await OneSignal.init({appId:%s,'
              'serviceWorkerPath:"sw.js",serviceWorkerParam:{scope:"/"},allowLocalhostAsSecureOrigin:true});});</script>\n'
              ) % json.dumps(c["onesignal_app_id"])
    else:
        h += ("<script>if('serviceWorker' in navigator){addEventListener('load',function(){"
              "navigator.serviceWorker.register('/sw.js').catch(function(){});});}</script>\n")
    return h

APP_JS = r"""
(function(){
  var esIOS=/iphone|ipad|ipod/i.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);
  var instalada=matchMedia('(display-mode: standalone)').matches||navigator.standalone;
  var $=function(i){return document.getElementById(i)};
  if(instalada){$('app-ya').hidden=false;$('app-android').hidden=true;}
  else if(esIOS){$('app-iphone').hidden=false;$('app-android').hidden=true;}
  var aviso=null,b=$('btn-instalar');
  b.hidden=true;
  addEventListener('beforeinstallprompt',function(e){e.preventDefault();aviso=e;b.hidden=false;$('app-android-manual').hidden=true;});
  b.addEventListener('click',async function(){if(!aviso)return;aviso.prompt();await aviso.userChoice;aviso=null;b.hidden=true;});
  addEventListener('appinstalled',function(){$('app-ya').hidden=false;$('app-android').hidden=true;});
  var n=$('btn-notif'),st=$('notif-estado');
  if(n&&!n.disabled){n.addEventListener('click',function(){
    if(esIOS&&!instalada){st.textContent='En iPhone, primero instala la app (paso 1) y ábrela desde la pantalla de inicio; luego toca aquí.';return;}
    window.OneSignalDeferred=window.OneSignalDeferred||[];
    OneSignalDeferred.push(async function(OS){
      try{await OS.Notifications.requestPermission();
        if(OS.Notifications.permission){await OS.User.addTag('plan','gratis');st.textContent='✅ ¡Listo! Te avisaremos de las noticias destacadas.';n.disabled=true;}
        else st.textContent='No se activaron. Si las bloqueaste, permítelas en la configuración del navegador.';
      }catch(e){st.textContent='No se pudieron activar en este navegador.';}
    });
  });}
})();
"""

SW_JS = r"""/* NotiLatinos: app instalable. Guarda la portada y las páginas visitadas para leerlas sin conexión. */
%s
var CACHE='nl-v1';
self.addEventListener('install',function(e){self.skipWaiting();e.waitUntil(caches.open(CACHE).then(function(c){return c.addAll(['/','/app/','/app/icono-192.png']);}));});
self.addEventListener('activate',function(e){e.waitUntil(caches.keys().then(function(k){return Promise.all(k.filter(function(x){return x!==CACHE}).map(function(x){return caches.delete(x)}));}).then(function(){return self.clients.claim();}));});
self.addEventListener('fetch',function(e){
  var r=e.request; if(r.method!=='GET'||new URL(r.url).origin!==location.origin) return;
  if(r.mode==='navigate'||r.destination===''){
    e.respondWith(fetch(r).then(function(res){var c=res.clone();caches.open(CACHE).then(function(x){x.put(r,c)});return res;})
      .catch(function(){return caches.match(r).then(function(m){return m||caches.match('/');});}));
  } else if(r.destination==='image'||r.destination==='style'||r.destination==='font'){
    e.respondWith(caches.match(r).then(function(m){return m||fetch(r).then(function(res){var c=res.clone();caches.open(CACHE).then(function(x){x.put(r,c)});return res;});}));
  }
});
"""

def construir_app(tpl, port, notas, escribir, c):
    por_url = {n["url"]: n for n in notas}
    dest, vistos = [], set()
    for a in port.select("a[href]"):
        u = a["href"].split("#")[0]
        if u in por_url and u not in vistos:
            vistos.add(u); dest.append(por_url[u])
        if len(dest) >= 12: break
    li = "".join(f'<li><small>{html.escape(n["kicker"])}</small><a href="{n["url"]}">{html.escape(n["titulo"])}</a></li>'
                 for n in dest)
    escribir("destacadas.json", json.dumps([{"u": DOM + n["url"], "t": n["titulo"], "k": n["kicker"],
                                             "img": n.get("imagen")} for n in dest],
                                           ensure_ascii=False, separators=(",", ":")))
    oneid = c.get("onesignal_app_id")
    correo = c.get("correo_form_url")
    wa = c.get("whatsapp_canal_url")
    pago = c.get("premium_pago_url")
    t = open(os.path.join(RAIZ, "app", "pagina.html"), encoding="utf-8").read()
    t = t.replace("{{NOTIF_ATTR}}", "" if oneid else "disabled")
    t = t.replace("{{NOTIF_NOTA}}", "" if oneid else "Las notificaciones se activan muy pronto.")
    t = t.replace("{{CORREO}}", (
        f'<form class="app-correo" method="post" action="{html.escape(correo)}" target="_blank">'
        '<input type="email" name="EMAIL" required placeholder="Tu correo electrónico" aria-label="Tu correo">'
        '<input type="text" name="email_address_check" value="" style="display:none" tabindex="-1" autocomplete="off">'
        '<input type="hidden" name="locale" value="es">'
        '<button class="app-btn sec" type="submit">✉️ Recibir por correo</button></form>')
        if correo else '<p class="app-nota">✉️ Boletín diario por correo: muy pronto.</p>')
    t = t.replace("{{WHATSAPP}}", (f'<a class="app-btn wa" href="{html.escape(wa)}" target="_blank" rel="noopener">'
                                   '💬 Seguir el canal de WhatsApp</a>') if wa
                  else '<p class="app-nota">💬 Canal de WhatsApp: muy pronto.</p>')
    t = t.replace("{{PRECIO}}", html.escape(c.get("premium_precio", "")))
    t = t.replace("{{PREMIUM}}", (f'<a class="app-btn" href="{html.escape(pago)}" target="_blank" rel="noopener">'
                                  '⭐ Hazte Premium</a>') if pago
                  else '<button class="app-btn" type="button" disabled>⭐ Premium: muy pronto</button>')
    t = t.replace("{{DESTACADAS}}", li)
    escribir("app/index.html", pagina(tpl, titulo="App y suscripción — NotiLatinos",
             desc="Instala la app de NotiLatinos y suscríbete gratis a las noticias destacadas: notificaciones, correo y WhatsApp.",
             canon=f"{DOM}/app/", cuerpo=t, extra_js=f"<script>{APP_JS}</script>"))
    escribir("manifest.webmanifest", json.dumps({
        "name": "NotiLatinos", "short_name": "NotiLatinos", "lang": "es",
        "description": "Noticias para la comunidad latina en EE. UU. Inmigración primero.",
        "start_url": "/?fuente=app", "scope": "/", "id": "/", "display": "standalone",
        "background_color": "#ffffff", "theme_color": "#e70300",
        "icons": [{"src": "/app/icono-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "/app/icono-512.png", "sizes": "512x512", "type": "image/png"},
                  {"src": "/app/icono-mascara-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
        "shortcuts": [{"name": "Destacadas", "url": "/app/"}, {"name": "Inmigración", "url": "/seccion/migracion/"}]
    }, ensure_ascii=False, indent=1))
    imp = ('importScripts("https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.sw.js");' if oneid else "")
    escribir("sw.js", SW_JS % imp)
    for f in glob.glob(os.path.join(RAIZ, "app", "*.png")):
        shutil.copy(f, os.path.join(SAL, "app", os.path.basename(f)))
    return dest


APP_HEAD = app_head(cfg_app())

def pagina(tpl, *, titulo, desc, canon, cuerpo, activa="", imagen=None,
           tipo="website", extra_head="", ld=None, extra_js=""):
    estilo, fuentes, cab, pie, comparte = tpl
    if activa:
        cab = re.sub(r'(<a )(href="%s")' % re.escape(activa),
                     r'\1class="activa" aria-current="page" \2', cab, count=1)
    img = imagen or f"{DOM}/img/b1d642cade93.webp"
    e = html.escape
    ld_txt = (f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
              if ld else "")
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(titulo)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canon)}">
<meta property="og:site_name" content="NotiLatinos">
<meta property="og:locale" content="es_US">
<meta property="og:type" content="{tipo}">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canon)}">
<meta property="og:image" content="{e(img)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(titulo)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{e(img)}">
<meta name="robots" content="max-image-preview:large">
<link rel="icon" href="/img/b1d642cade93.webp">
<link rel="alternate" type="application/rss+xml" title="NotiLatinos" href="{DOM}/rss.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
{fuentes}
{estilo}
{NL_CSS}
{extra_head}{ld_txt}
{APP_HEAD}
<meta name="google-adsense-account" content="ca-pub-6519720945456031">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6519720945456031" crossorigin="anonymous"></script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-GQSJSJFZN2"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-GQSJSJFZN2');</script>
</head>
<body>
{cab}
<main class="cont">
{cuerpo}
</main>
{pie}
<script>{BUSCADOR_JS}</script>
<script>{comparte}</script>
{extra_js}
</body>
</html>
"""


def fecha_larga(f):
    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    return f"{dias[f.weekday()]} {f.day} de {MESES[f.month-1]} de {f.year}"



# ------------------------------------------------- archivo y fechas claras
# REGLA PERMANENTE (23 dic 2026): cada actualización lleva su fecha y hora ET
# claras; ninguna noticia de un día anterior se presenta como de hoy. La
# portada solo muestra tarjetas de la fecha de la edición, «Lo último» solo
# enlaces de esa fecha, los bloques sin notas se eliminan, cada edición
# anterior se abre con un banner de archivo con su fecha y el índice
# /archivo/ lista todas las ediciones por fecha.
def _fecha_de_url(href):
    m = re.search(r"/(\d{4})/(\d{2})/(\d{2})/", href or "")
    return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def limpiar_portada(port, fecha, es_hoy):
    """Quita tarjetas y enlaces de otra fecha y bloques que queden vacíos."""
    for art in list(port.find_all("article")):
        fechas = [f for f in (_fecha_de_url(a.get("href"))
                              for a in art.find_all("a", href=True)) if f]
        if fechas and fecha not in fechas:
            art.decompose()
    for li in list(port.select(".ultimo-lista li")):
        a = li.find("a", href=True)
        f = _fecha_de_url(a.get("href")) if a else None
        if f and f != fecha:
            li.decompose()
    for sec in list(port.find_all("section")):
        tit = sec.find(["h1", "h2"])
        t = texto(tit)
        if not es_hoy and tit:
            if t.startswith("Edición de hoy"):
                tit.string = f"Edición del {fecha_larga(fecha)}"
            elif t.startswith("Lo último"):
                for nodo in tit.find_all(string=True):
                    if "Lo último" in nodo:
                        nodo.replace_with(nodo.replace(
                            "Lo último",
                            f"Lo último del {fecha.day} de {MESES[fecha.month-1]}"))
                        break
        if "bloque" in (sec.get("class") or []) and not sec.find("article") \
                and not sec.select(".ultimo-lista li"):
            sec.decompose()


def bloque_archivo(eds, actual):
    """Sección fija «Archivo de ediciones» con enlace a cada fecha."""
    hoy = eds[-1][0]
    items = []
    for f, _ in reversed(eds):
        num = (f - dt.date(2026, 12, 19)).days + 1
        if f == hoy:
            items.append(f'<li><a href="/"><strong>Hoy · {fecha_larga(f)} · '
                         f'Edición N.º {num}</strong></a></li>')
        else:
            marca = " <strong>(estás aquí)</strong>" if f == actual else ""
            items.append(f'<li><a href="/edicion/{f.isoformat()}/">'
                         f'{fecha_larga(f)} · Edición N.º {num}</a>{marca}</li>')
    return ('<section class="bloque archivo-ediciones" '
            'aria-label="Archivo de ediciones" '
            'style="border-top:3px solid #07332f;margin-top:28px;padding:16px 4px">'
            '<h2 class="bloque-titulo">Archivo de ediciones</h2>'
            '<p>Cada edición queda guardada con su fecha. Las noticias de días '
            'anteriores no se presentan como de hoy.</p><ul>'
            + "".join(items) + '</ul>'
            '<p><a href="/archivo/"><strong>Ver el archivo completo por '
            'fecha →</strong></a></p></section>')


def banner_archivo(fecha):
    num = (fecha - dt.date(2026, 12, 19)).days + 1
    return ('<section class="bloque archivo-banner" aria-label="Archivo" '
            'style="background:#07332f;color:#fff;padding:14px 16px;'
            'margin:0 0 18px;border-radius:6px">'
            f'<h2 style="color:#fff;margin:0 0 6px">Archivo · Edición del '
            f'{fecha_larga(fecha)} · Edición N.º {num}</h2>'
            f'<p style="margin:0">Estás viendo las noticias del {fecha.day} de '
            f'{MESES[fecha.month-1]} de {fecha.year}, no las de hoy. '
            '<a href="/" style="color:#f2b705;font-weight:700">Ir a la edición '
            'de hoy</a> · <a href="/archivo/" style="color:#f2b705;'
            'font-weight:700">Ver todas las ediciones por fecha</a></p></section>')


# ------------------------------------------------------------------ build
def main():
    eds = cargar_ediciones()
    notas, mapas = construir_registro(eds)
    if os.path.isdir(SAL):
        shutil.rmtree(SAL)
    os.makedirs(SAL)
    shutil.copytree(os.path.join(RAIZ, "img"), os.path.join(SAL, "img"))
    if os.path.isdir(os.path.join(RAIZ, "videos")):
        shutil.copytree(os.path.join(RAIZ, "videos"), os.path.join(SAL, "videos"))
    idx_ed = {f: i for i, (f, _) in enumerate(eds)}

    # --- notas, cada una con su página
    for n in notas:
        i = idx_ed[n["fecha"]]
        mapa = mapas[i]
        tpl = plantilla(n["soup"], mapa, n["fecha"])
        art = copy.copy(n["art"])
        reescribir(art, mapa)
        del art["hidden"]
        art["id"] = "nota"
        bajada = texto(art.select_one(".bajada")) or n["titulo"]
        im = art.select_one(".fig-heroe img") or art.find("img")
        imagen = DOM + im["src"] if im and im.get("src", "").startswith("/") else None
        n["desc"], n["imagen"] = bajada, imagen
        n["kicker"] = texto(art.select_one(".nota-kicker")) or n["seccion"]
        pub = dt.datetime.combine(n["fecha"], dt.time(5, 0)).isoformat() + "-05:00"
        ld = {"@context": "https://schema.org", "@type": "NewsArticle",
              "headline": n["titulo"][:110], "description": bajada,
              "datePublished": pub, "dateModified": pub,
              "mainEntityOfPage": DOM + n["url"],
              "image": [imagen] if imagen else [],
              "inLanguage": "es",
              "author": {"@type": "Organization", "name": "Redacción NotiLatinos", "url": DOM},
              "publisher": {"@type": "NewsMediaOrganization", "name": "NotiLatinos", "url": DOM,
                            "logo": {"@type": "ImageObject", "url": f"{DOM}/img/b1d642cade93.webp"}}}
        extra = (f'<meta property="article:published_time" content="{pub}">'
                 f'<meta property="article:section" content="{html.escape(n["kicker"])}">')
        escribir(n["url"].strip("/") + "/index.html",
                 pagina(tpl, titulo=f'{n["titulo"]} — NotiLatinos', desc=bajada,
                        canon=DOM + n["url"], cuerpo=str(art), imagen=imagen,
                        tipo="article", extra_head=extra, ld=ld,
                        activa=f'/seccion/{n["seccion"]}/' if n["seccion"] else ""))

    # --- edición más reciente: portada, secciones, contacto
    f_hoy, s_hoy = eds[-1]
    mapa = mapas[-1]
    tpl = plantilla(s_hoy, mapa, f_hoy)
    port = copy.copy(s_hoy.find(id="portada"))
    reescribir(port, mapa); port.attrs.pop("hidden", None)
    # Portada de hoy: solo noticias de hoy (actualizaciones del día y Lo último de hoy).
    hoy_txt = f"{f_hoy.day} de {MESES[f_hoy.month-1]}"
    for sec in port.find_all("section"):
        tit = texto(sec.find(["h1", "h2"]))
        if (hoy_txt in tit and not tit.startswith("Edición de hoy")) or tit.startswith("Lo último"):
            continue
        sec.decompose()
    # Fechas claras: fuera tarjetas/enlaces de otro día y bloques vacíos.
    limpiar_portada(port, f_hoy, es_hoy=True)
    _secs=port.find_all("section", recursive=False)
    if _secs: _secs[0].insert_after(BeautifulSoup(nl_videos_html(), "lxml").body.section.extract())
    port.append(BeautifulSoup(bloque_archivo(eds, f_hoy), "lxml").body.section.extract())
    titulo_portada = "NotiLatinos | Noticias latinas en EE.UU."
    desc_portada = ("NotiLatinos: política, migración, deportes, economía, salud y más. "
                    "Noticias para la comunidad latina en Estados Unidos.")
    # redirección de enlaces viejos con "#/..."
    todos = {}
    for m in mapas:
        todos.update(m)
    redir = ("<script>(function(){var h=location.hash;if(!h||h.length<3)return;"
             "var M=%s;h=h.replace(/^#\\/?/,'');var p=h.split('/'),u=null;"
             "if(p[0]==='nota')u=M[p.slice(1).join('/')];"
             "else if(p[0]==='seccion'&&p[1])u='/seccion/'+p[1]+'/';"
             "else if(p[0]==='contacto')u='/contacto/';"
             "else if(M[h])u=M[h];"
             "if(u)location.replace(u);})();</script>") % json.dumps(todos, ensure_ascii=False)
    org = {"@context": "https://schema.org", "@type": "NewsMediaOrganization",
           "name": "NotiLatinos", "url": DOM, "email": "info@notilatinos.com",
           "logo": f"{DOM}/img/b1d642cade93.webp",
           "sameAs": ["https://www.youtube.com/@NotiLatinos", "https://www.facebook.com/NotiLatinos",
                      "https://www.instagram.com/notilatinos/", "https://www.threads.com/@notilatinos",
                      "https://www.tiktok.com/@notilatinosnews"]}
    escribir("index.html", pagina(tpl, titulo=titulo_portada, desc=desc_portada, canon=DOM + "/",
                                  cuerpo=str(port), activa="/", extra_head=redir, ld=org))
    escribir("404.html", pagina(tpl, titulo="Página no encontrada — NotiLatinos",
                                desc=desc_portada, canon=DOM + "/", extra_head=redir,
                                cuerpo='<div class="pagina"><div class="pagina-cab"><h1>No encontramos esa página</h1>'
                                       '<p class="pagina-desc">Puede que la nota se haya movido. '
                                       '<a href="/">Vuelve a la portada</a> o usa el buscador.</p></div></div>'))

    for pg in s_hoy.select("div.pagina[id^=pagina-]"):
        nombre = pg["id"][len("pagina-"):]
        p = copy.copy(pg); reescribir(p, mapa); p.attrs.pop("hidden", None)
        h1 = texto(p.find("h1")) or nombre.title()
        d = texto(p.select_one(".pagina-desc")) or desc_portada
        ruta = "contacto/" if nombre == "contacto" else f"seccion/{nombre}/"
        escribir(ruta + "index.html",
                 pagina(tpl, titulo=f"{h1} — NotiLatinos", desc=d, canon=f"{DOM}/{ruta}",
                        cuerpo=str(p), activa=f"/{ruta}"))

    # --- páginas fijas (paginas/*.html: primera línea = título)
    fijas = []
    for f in sorted(glob.glob(os.path.join(RAIZ, "paginas", "*.html"))):
        nombre = os.path.basename(f)[:-5]
        titulo, cuerpo = open(f, encoding="utf-8").read().split("\n", 1)
        html_p = ('<div class="pagina"><div class="pagina-cab"><nav class="migas" aria-label="Estás en">'
                  '<a href="/">← Portada</a></nav><p class="pagina-kicker">El periódico</p>'
                  f'<h1>{html.escape(titulo.strip())}</h1></div><div class="cuerpo pagina-texto" '
                  f'style="max-width:760px;margin:0 auto 40px;padding:0 16px">{cuerpo}</div></div>')
        escribir(f"{nombre}/index.html", pagina(tpl, titulo=f"{titulo.strip()} — NotiLatinos",
                 desc=f"{titulo.strip()} de NotiLatinos, periódico digital para la comunidad latina en EE. UU.",
                 canon=f"{DOM}/{nombre}/", cuerpo=html_p))
        fijas.append(f"{nombre}/")

    # --- ediciones anteriores: /edicion/AAAA-MM-DD/ y /ayer/
    archivo = []
    for (f, s), m in zip(eds[:-1], mapas[:-1]):
        t = plantilla(s, m, f)
        p = copy.copy(s.find(id="portada")); reescribir(p, m); p.attrs.pop("hidden", None)
        limpiar_portada(p, f, es_hoy=False)
        p.insert(0, BeautifulSoup(banner_archivo(f), "lxml").body.section.extract())
        p.append(BeautifulSoup(bloque_archivo(eds, f), "lxml").body.section.extract())
        ruta = f"edicion/{f.isoformat()}/"
        escribir(ruta + "index.html",
                 pagina(t, titulo=f"Edición del {fecha_larga(f)} — NotiLatinos", desc=desc_portada,
                        canon=f"{DOM}/{ruta}", cuerpo=p.decode() if hasattr(p, 'decode') else str(p)))
        archivo.append((f, ruta))
    # índice del archivo: todas las ediciones por fecha
    cuerpo_archivo = ('<div id="portada"><section class="bloque" '
                      'aria-label="Archivo de ediciones">'
                      '<h1 class="bloque-titulo">Archivo de ediciones</h1>'
                      '<p>Todas las ediciones de NotiLatinos, por fecha. La de '
                      'hoy está en la portada; las anteriores quedan guardadas '
                      'aquí y no se presentan como noticias de hoy.</p></section>'
                      + bloque_archivo(eds, None) + "</div>")
    escribir("archivo/index.html",
             pagina(tpl, titulo="Archivo de ediciones por fecha — NotiLatinos",
                    desc="Archivo de NotiLatinos: todas las ediciones diarias por fecha, de la más reciente a la más antigua.",
                    canon=f"{DOM}/archivo/", cuerpo=cuerpo_archivo))
    if archivo:
        f, ruta = archivo[-1]
        escribir("ayer/index.html",
                 f'<!DOCTYPE html><meta charset="utf-8"><link rel="canonical" href="{DOM}/{ruta}">'
                 f'<meta http-equiv="refresh" content="0; url=/{ruta}"><a href="/{ruta}">Edición de ayer</a>')

    # --- app instalable y suscripción
    construir_app(tpl, port, notas, escribir, cfg_app())
    fijas.append("app/")

    # --- buscador, sitemap, rss, robots, CNAME
    notas_ord = sorted(notas, key=lambda n: (n["fecha"], n["url"]), reverse=True)
    escribir("buscar.json", json.dumps(
        [{"u": n["url"], "t": n["titulo"], "k": n["kicker"], "f": f'{n["fecha"].day} {MESES[n["fecha"].month-1][:3]}'}
         for n in notas_ord], ensure_ascii=False, separators=(",", ":")))

    hoy = f_hoy.isoformat()
    urls = [(DOM + "/", hoy)]
    urls += [(f"{DOM}/{('contacto/' if pg['id']=='pagina-contacto' else 'seccion/'+pg['id'][7:]+'/')}", hoy)
             for pg in s_hoy.select("div.pagina[id^=pagina-]")]
    urls += [(f"{DOM}/{r}", hoy) for r in fijas]
    urls += [(f"{DOM}/{r}", f.isoformat()) for f, r in archivo]
    urls.append((f"{DOM}/archivo/", hoy))
    urls += [(DOM + n["url"], n["fecha"].isoformat()) for n in notas_ord]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"<url><loc>{html.escape(u)}</loc><lastmod>{d}</lastmod></url>" for u, d in urls]
    sm.append("</urlset>")
    escribir("sitemap.xml", "\n".join(sm))

    # Google News: solo lo de los últimos 2 días
    limite = f_hoy - dt.timedelta(days=2)
    nn = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">']
    for n in notas_ord:
        if n["fecha"] < limite:
            continue
        nn.append(f"<url><loc>{html.escape(DOM + n['url'])}</loc><news:news><news:publication>"
                  f"<news:name>NotiLatinos</news:name><news:language>es</news:language></news:publication>"
                  f"<news:publication_date>{n['fecha'].isoformat()}T05:00:00-05:00</news:publication_date>"
                  f"<news:title>{html.escape(n['titulo'])}</news:title></news:news></url>")
    nn.append("</urlset>")
    escribir("news-sitemap.xml", "\n".join(nn))

    items = []
    for n in notas_ord[:60]:
        fecha = format_datetime(dt.datetime.combine(n["fecha"], dt.time(10, 0), tzinfo=dt.timezone.utc))
        img = (f'<enclosure url="{html.escape(n["imagen"])}" type="image/webp" length="0"/>'
               if n.get("imagen") else "")
        items.append(f"<item><title>{html.escape(n['titulo'])}</title><link>{DOM}{n['url']}</link>"
                     f"<guid isPermaLink=\"true\">{DOM}{n['url']}</guid><pubDate>{fecha}</pubDate>"
                     f"<category>{html.escape(n['kicker'])}</category>"
                     f"<description>{html.escape(n.get('desc',''))}</description>{img}</item>")
    escribir("rss.xml", '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
             f"<title>NotiLatinos</title><link>{DOM}/</link><language>es</language>"
             "<description>Noticias para la comunidad latina en Estados Unidos.</description>"
             + "".join(items) + "</channel></rss>")
    escribir("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {DOM}/sitemap.xml\nSitemap: {DOM}/news-sitemap.xml\n")
    escribir("ads.txt", "google.com, pub-6519720945456031, DIRECT, f08c47fec0942fa0\n")
    escribir("CNAME", "www.notilatinos.com\n")
    escribir(".nojekyll", "")
    nl_ingles()
    print(f"Listo: {len(notas)} notas, {len(eds)} ediciones, portada del {hoy}.")


# NL_INGLES 24 dic 2026: switch English/Espanol + /en/ en cada build. Sin Donar.
# Titulares nuevos: anadir su traduccion fiel a traducciones-en.json (href->[titulo,bajada]).
def nl_ingles():
    #!/usr/bin/env python3
    # NL_INGLES 24 dic 2026: version en ingles /en/ de NotiLatinos.
    # Sin Donar. Traduce interfaz + titulares/resumenes del mapa
    # traducciones-en.json (href -> [titulo_en, bajada_en]); las notas completas
    # enlazan a la nota en espanol, indicado en el boton. Rostros/imagenes intactos.
    import os, re, json, html, glob
    BASE=os.path.dirname(os.path.abspath(__file__)); OUT=BASE; DOCS=os.path.join(OUT,'docs')
    DOM='https://www.notilatinos.com'
    TR={k:tuple(v) for k,v in json.load(open(os.path.join(BASE,'traducciones-en.json'),encoding='utf-8')).items()} if os.path.exists(os.path.join(BASE,'traducciones-en.json')) else {}
    UI=[
     ('ÚLTIMAS NOTICIAS','LATEST NEWS'),('¡Feliz Navidad! Gracias por acompañarnos — NotiLatinos','Merry Christmas! Thank you for being with us — NotiLatinos'),
     ('Buscar noticias por tema, país o fecha…','Search news by topic, country or date…'),('Buscar noticias','Search news'),
     ('Acerca de NotiLatinos: ','About NotiLatinos: '),
     ('somos un periódico digital en español para la comunidad latina en Estados Unidos, con la inmigración como tema central. ','we are a digital newspaper for the Latino community in the United States, with immigration at its core. Read today in English; full stories are in Spanish. '),
     ('Quiénes somos','About us'),('Contacto','Contact'),('Archivo de ediciones','Edition archive'),('Archivo','Archive'),
     ('Normas editoriales','Editorial standards'),('App y suscripción','App & subscription'),('Política de privacidad','Privacy policy'),('Términos de uso','Terms of use'),
     ('Lo último','Latest'),('Ver sección','View section'),('Leer la nota','Read the full story (in Spanish)'),
     ('Imagen ilustrativa','Illustrative image'),('Foto de archivo','File photo'),
     ('▶ Videos NotiLatinos','▶ NotiLatinos Videos'),('Del canal oficial @NotiLatinos. Lee las notas completas en esta portada.','From the official @NotiLatinos channel. Read the full stories on this front page.'),
     ('Del canal oficial de YouTube @NotiLatinos. Lee las notas completas en esta portada.','From the official @NotiLatinos YouTube channel. Read the full stories on this front page.'),
     ('Estados Unidos','United States'),('Migración','Immigration'),('Economía','Economy'),('Deportes','Sports'),('Justicia','Justice'),('Salud','Health'),('Clima','Weather'),('Política','Politics'),
     ('Edición N.º','Edition No.'),('Actualización','Update'),('Jueves 24 de diciembre de 2026','Thursday, December 24, 2026'),
     ('24 de diciembre','December 24'),('24 dic','Dec 24'),('a. m.','a.m.'),('p. m.','p.m.'),
     ('Cada edición queda guardada con su fecha. Las noticias de días anteriores no se presentan como de hoy.','Every edition is saved with its date. News from previous days is never presented as today\'s.'),
     ('Ver el archivo completo por fecha →','See the full archive by date →'),
     ('¿Tienes una noticia o un caso que el periódico debe contar? Escríbenos.','Have a story or a case the newspaper should tell? Write to us.'),
     ('Noticias latinas en EE.UU.','Latino news in the U.S.'),
     ('NotiLatinos: política, migración, deportes, economía, salud y más. Noticias para la comunidad latina en Estados Unidos.','NotiLatinos: politics, immigration, sports, economy, health and more. News for the Latino community in the United States.'),
     ('Ver más notas de hoy','See more of today\'s stories'),
    ]
    SWITCH_CSS='<style id="nl-lang">.nl-lang{display:inline-flex;gap:6px;margin:8px}.nl-lang a{background:#f2b705;color:#17302c;font-weight:800;padding:6px 12px;border-radius:999px;text-decoration:none}.nl-lang a[aria-current]{background:#e70300;color:#fff}</style>'
    def switch(lang,es_path,en_path):
        cur_es=' aria-current="true"' if lang=='es' else ''; cur_en=' aria-current="true"' if lang=='en' else ''
        return (f'<nav class="nl-lang" aria-label="Language / Idioma"><a href="{es_path}" hreflang="es"{cur_es}>Español</a>'
                f'<a href="{en_path}" hreflang="en"{cur_en}>English</a></nav>')
    def hreflang(s,es_path,en_path):
        s=re.sub(r'<link[^>]+hreflang=[^>]+>','',s)
        tags=(f'<link rel="alternate" hreflang="es" href="{DOM}{es_path}"/>'
              f'<link rel="alternate" hreflang="en" href="{DOM}{en_path}"/>'
              f'<link rel="alternate" hreflang="x-default" href="{DOM}{es_path}"/>')
        return s.replace('</head>',tags+'</head>',1)
    def add_switch(s,lang,es_path,en_path):
        if 'nl-lang' not in s:
            s=s.replace('</head>',SWITCH_CSS+'</head>',1)
            s=s.replace('</header>',switch(lang,es_path,en_path)+'</header>',1)
        return hreflang(s,es_path,en_path)
    def translate_cards(s):
        def rep(m):
            a=m.group(0); hm=re.search(r'<h3><a href="([^"]+)">',a)
            if not hm or hm.group(1) not in TR: return a
            t,b=TR[hm.group(1)]
            a=re.sub(r'(<h3><a href="[^"]+">).*?(</a></h3>)',lambda x:x.group(1)+html.escape(t)+x.group(2),a,flags=re.S)
            a=re.sub(r'(<p class="card-bajada">).*?(</p>)',lambda x:x.group(1)+html.escape(b)+x.group(2),a,flags=re.S)
            a=re.sub(r'aria-label="[^"]*"',f'aria-label="{html.escape(t,quote=True)}"',a,count=1)
            return a
        return re.sub(r'<article class="card">.*?</article>',rep,s,flags=re.S)
    def translate_ticker(s):
        # ticker links text = headline ES; replace by map via href
        def rep(m):
            href=m.group(1)
            return f'<a href="{href}">{html.escape(TR[href][0])}</a>' if href in TR else m.group(0)
        return re.sub(r'<a href="(/2026/[^"]+)">[^<]+</a>',rep,s)
    def to_en(s,es_path,en_path,only_today=False):
        if only_today:
            s=re.sub(r'<article class="card">.*?</article>',
                     lambda m:m.group(0) if '/2026/12/24/' in m.group(0) else '',s,flags=re.S)
        s=translate_cards(s); s=translate_ticker(s)
        for a,b in UI: s=s.replace(a,b)
        s=s.replace('<html lang="es">','<html lang="en">')
        s=s.replace('content="es_US"','content="en_US"')
        # nav/sections/app/archive to EN equivalents
        s=re.sub(r'href="/seccion/([a-z-]+)/"',r'href="/en/seccion/\1/"',s)
        s=s.replace('href="/archivo/"','href="/en/archivo/"').replace('href="/app/"','href="/en/app/"')
        s=s.replace('href="/videos/"','href="/en/#videos"')
        s=re.sub(r'<link[^>]*rel="canonical"[^>]*>',f'<link href="{DOM}{en_path}" rel="canonical"/>',s,count=1)
        s=re.sub(r'(property="og:url" content=")[^"]*(")',rf'\g<1>{DOM}{en_path}\g<2>',s)
        s=add_switch(s,'en',es_path,en_path)
        return s
    pages=[('docs/index.html','/','/en/',False),('docs/app/index.html','/app/','/en/app/',True)]
    for f in sorted(glob.glob(os.path.join(DOCS,'seccion','*','index.html'))):
        slug=os.path.basename(os.path.dirname(f))
        pages.append((f'docs/seccion/{slug}/index.html',f'/seccion/{slug}/',f'/en/seccion/{slug}/',True))
    for rel,es,en,only in pages:
        p=os.path.join(OUT,rel); s=open(p,encoding='utf-8').read()
        # ES: switch + hreflang
        open(p,'w',encoding='utf-8').write(add_switch(s,'es',es,en))
        dest=os.path.join(DOCS,en.strip('/'),'index.html'); os.makedirs(os.path.dirname(dest),exist_ok=True)
        open(dest,'w',encoding='utf-8').write(to_en(s,es,en,only))
        print('EN',en)
    # Colombia y Politica EN desde tarjetas de portada
    index=open(os.path.join(DOCS,'index.html'),encoding='utf-8').read()
    cards={}
    for a in re.findall(r'<article class="card">.*?</article>',index,re.S):
        m=re.search(r'<h3><a href="([^"]+)">',a)
        if m: cards[m.group(1)]=a
    def seccion_en(slug,titulo,hrefs):
        body=''.join(cards[h] for h in hrefs if h in cards)
        s=re.sub(r'<main.*?</main>',f'<main class="cont"><h1>{titulo}</h1><p>Today\'s stories in English. Full stories are in Spanish.</p><div class="grid">{body}</div></main>',index,flags=re.S)
        if '<main' not in index:
            s=index.replace('</header>',f'</header><main class="cont"><h1>{titulo}</h1><div class="grid">{body}</div></main>',1)
        dest=os.path.join(DOCS,'en','seccion',slug,'index.html'); os.makedirs(os.path.dirname(dest),exist_ok=True)
        open(dest,'w',encoding='utf-8').write(to_en(s,f'/seccion/{slug}/',f'/en/seccion/{slug}/'))
        print('EN seccion',slug,len(body))
    col=[h for h in cards if any(k in cards[h] for k in ('Colombia','Petro','Bogotá','Boca de Uchire'))]
    pol=[h for h in cards if any(k in cards[h] for k in ('Mar-a-Lago','Sandra Torres','LEY AGRÍCOLA','Petro'))]
    seccion_en('colombia','Colombia',col); seccion_en('politica','Politics',pol)
    # Archivo EN
    eds=[('Thursday, December 24, 2026 · Edition No. 6','/'),('Wednesday, December 23, 2026 · Edition No. 5','/edicion/2026-12-23/'),
    ('Tuesday, December 22, 2026 · Edition No. 4','/edicion/2026-12-22/'),('Monday, December 21, 2026 · Edition No. 3','/edicion/2026-12-21/'),
    ('Sunday, December 20, 2026 · Edition No. 2','/edicion/2026-12-20/'),('Saturday, December 19, 2026 · Edition No. 1','/edicion/2026-12-19/')]
    items=''.join(f'<li><a href="{u}">{t}</a></li>' for t,u in eds)
    s=re.sub(r'<main.*?</main>',f'<main class="cont"><h1>Edition archive</h1><p>Every edition is saved with its date. Past editions are in Spanish and are never presented as today\'s news.</p><ul>{items}</ul></main>',index,flags=re.S)
    dest=os.path.join(DOCS,'en','archivo','index.html'); os.makedirs(os.path.dirname(dest),exist_ok=True)
    open(dest,'w',encoding='utf-8').write(to_en(s,'/archivo/','/en/archivo/'))
    print('EN archivo')
    # sitemap: anadir EN
    sm=os.path.join(DOCS,'sitemap.xml'); x=open(sm,encoding='utf-8').read()
    if '/en/' not in x:
        add=''.join(f'<url><loc>{DOM}{en}</loc><lastmod>2026-12-24</lastmod></url>' for _,_,en,_ in pages)
        add+=f'<url><loc>{DOM}/en/seccion/colombia/</loc><lastmod>2026-12-24</lastmod></url><url><loc>{DOM}/en/seccion/politica/</loc><lastmod>2026-12-24</lastmod></url><url><loc>{DOM}/en/archivo/</loc><lastmod>2026-12-24</lastmod></url>'
        open(sm,'w',encoding='utf-8').write(x.replace('</urlset>',add+'</urlset>'))
    print('traducciones',len(TR))

if __name__ == "__main__":
    main()

# NL_SENSACION 24 dic 2026 (orden Alieber): portada con sensación profesional:
# hero grande del titular, ticker, rostros reales/identidad equipos, /videos/
# con YouTube propio incrustado y miniaturas reales. Nunca sección Videos vacía,
# nunca imagen genérica si hay foto real oficial/libre con crédito. Sin Donar.
NL_SENSACION_CSS = """<style id="nl-sensacion">.nl-hero{background:linear-gradient(135deg,#071e2b 55%,#b30000);color:#fff;border-radius:16px;padding:26px;margin:18px 0}.nl-hero h2{font-size:clamp(34px,5.5vw,64px);line-height:.95;text-transform:uppercase}.nl-hero .btn{display:inline-block;background:#f5c400;color:#071e2b;font-weight:900;padding:12px 18px;border-radius:999px;text-decoration:none}</style>"""

# NL_FOTOS_PUBLICAS 24 dic 2026 (orden Alieber, ejemplo LevántateCuba): toda nota
# lleva foto pública real verificable (oficial gobierno / Wikimedia Commons con
# licencia / dominio público) del rostro, lugar, equipo o evento nombrado, con
# crédito y etiqueta «Foto de archivo». Nunca genérica ni IA embellecida si
# existe foto pública lícita; IA solo residual etiquetada «Imagen ilustrativa».
NL_FOTOS_PUBLICAS={'la-tormenta-apreto-en-nochebuena-ya-van-313-vuelos': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c2/O%27Hare_International_Airport_%28Iss069e037725%29_%28cropped%29.jpg/960px-O%27Hare_International_Airport_%28Iss069e037725%29_%28cropped%29.jpg', 'Aeropuerto O’Hare de Chicago, foto de archivo. NASA Johnson Space Center, Public domain, vía Wikimedia Commons'), '10-dias-para-defenderse-o-perder-el-caso-demandan': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/9/91/Immigration_Court_of_Labor_Dept.%2C_5-10-26_LCCN2016850915.jpg/960px-Immigration_Court_of_Labor_Dept.%2C_5-10-26_LCCN2016850915.jpg', 'Corte de inmigración, foto de archivo. National Photo Company Collection, Public domain, vía Wikimedia Commons'), 'la-habana-contiene-la-respiracion-reuters-reporta-temor-a': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/3/34/Capitolio_Nacional_de_Cuba_%28La_Habana%29.jpg/960px-Capitolio_Nacional_de_Cuba_%28La_Habana%29.jpg', 'Capitolio de La Habana, foto de archivo. Antonio Hernández Mena, CC0, vía Wikimedia Commons'), 'sheinbaum-guarda-el-secreto-las-exigencias-de-ee-uu': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b2/Claudia_Sheinbaum_%282025%29_%28cropped%29.jpg/960px-Claudia_Sheinbaum_%282025%29_%28cropped%29.jpg', 'Claudia Sheinbaum, foto pública de archivo. Eneas, CC BY 4.0, vía Wikimedia Commons'), 'casa-por-carcel-para-tellechea-el-caso-pdvsa-cripto': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/a/ae/Edificio_PDVSA_5_de_Julio.jpg/960px-Edificio_PDVSA_5_de_Julio.jpg', 'Sede de Pdvsa en Caracas, foto de archivo. Wilfredo Rodríguez (Wilfredor), CC BY-SA 3.0, vía Wikimedia Commons'), 'no-habra-correo-religioso-de-navidad-un-tribunal-deja': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a1/Second_Portrait_of_Secretary_Rollins.jpg/960px-Second_Portrait_of_Secretary_Rollins.jpg', 'Brooke Rollins, secretaria de Agricultura de EE. UU., retrato oficial. Andrea Hanks, The White House, Public domain, vía Wikimedia Commons'), 'mano-dura-con-los-bancos-nicaragua-sube-multas-a': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e8/1000_Cordoba.png/960px-1000_Cordoba.png', 'Billete de 1.000 córdobas de Nicaragua, foto de archivo. MH0509, CC BY-SA 4.0, vía Wikimedia Commons'), 'cinco-anos-mas-para-las-salmoneras-canada-cambia-las': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9d/Lachsfarm1.jpg/960px-Lachsfarm1.jpg', 'Salmonera, foto de archivo. Plenz, CC BY-SA 3.0, vía Wikimedia Commons'), 'despidos-en-minimos-de-1969-las-solicitudes-de-desempleo': ('https://upload.wikimedia.org/wikipedia/commons/8/8b/National-insurance-act-1911.jpg', 'Oficina de desempleo, foto de archivo histórica. Liberal Publication Department, Public domain, vía Wikimedia Commons'), 'via-rapida-para-el-rinon-la-fda-revisara-en': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4b/FDA_Entrance_%2816792957331%29.jpg/960px-FDA_Entrance_%2816792957331%29.jpg', 'Sede de la FDA, foto oficial de archivo. The U.S. Food and Drug Administration, Public domain, vía Wikimedia Commons'), 'visibilidad-cero-en-michigan-advertencia-de-tormenta-invernal-vigente': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/6/61/Blizzard3_-_NOAA.jpg/960px-Blizzard3_-_NOAA.jpg', 'Tormenta de nieve en carretera, foto de archivo. NOAA Photo Library, CC BY 2.0, vía Wikimedia Commons'), 'doncic-cayo-y-denver-aplasto-a-los-lakers-boston': ('https://upload.wikimedia.org/wikipedia/commons/b/be/Luka_Don%C4%8Di%C4%87_and_Marines%2C_2026_%28cropped%29.jpg', 'Luka Dončić, foto de archivo. U.S. Embassy Ljubljana, Public domain, vía Wikimedia Commons'), 'nochebuena-sin-playoffs-texans-y-eagles-se-juegan-el': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d2/Lincoln_Financial_Field%2C_Philadelphia%2C_Pennsylvania%2C_United_States.jpg/960px-Lincoln_Financial_Field%2C_Philadelphia%2C_Pennsylvania%2C_United_States.jpg', 'Lincoln Financial Field, casa de los Eagles en Filadelfia, foto de archivo. Dough4872, CC BY-SA 4.0, vía Wikimedia Commons'), 'pausa-navidena-en-el-caribe-asi-regresan-las-ligas': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6e/Tomateros_de_Culiacan_cap_insignia.svg/960px-Tomateros_de_Culiacan_cap_insignia.svg.png', 'Insignia de Tomateros de Culiacán, identidad real de liga invernal. Tomateros de Culiacán, Public domain, vía Wikimedia Commons'), '24-25-26-y-27-la-navidad-se-puso': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d5/A1_Christmas_Tree_photo.jpg/960px-A1_Christmas_Tree_photo.jpg', 'Árbol de Navidad, foto de archivo. William Warby, CC BY 2.0, vía Wikimedia Commons'), 'adios-para-siempre-canada-oficializa-la-extincion-de-la': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/0/00/Ballena_gris_adulta_con_su_ballenato.jpg/960px-Ballena_gris_adulta_con_su_ballenato.jpg', 'Ballena gris, foto de archivo. José Eugenio Gómez Rodríguez, CC BY 3.0, vía Wikimedia Commons'), 'guerra-de-acusaciones-en-colombia-petro-anuncia-denuncia-por': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b9/Foto_Oficial_Presidente_Gustavo_Petro_%283x4_cropped%29.jpg/960px-Foto_Oficial_Presidente_Gustavo_Petro_%283x4_cropped%29.jpg', 'Gustavo Petro, foto oficial de archivo. Departamento Nacional de Planeación, CC BY 2.0, vía Wikimedia Commons'), 'hoy-vence-el-plazo-justicia-debe-entregar-al-congreso': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/1/16/Official_Presidential_Portrait_of_President_Donald_J._Trump_%282025%29.jpg/960px-Official_Presidential_Portrait_of_President_Donald_J._Trump_%282025%29.jpg', 'Donald Trump, retrato oficial 2025. Daniel Torok, Public domain, vía Wikimedia Commons'), 'reparacion-de-emergencia-en-orbita-dos-astronautas-salen-en': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/5/59/The_station_pictured_from_the_SpaceX_Crew_Dragon_5.jpg/960px-The_station_pictured_from_the_SpaceX_Crew_Dragon_5.jpg', 'Estación Espacial Internacional, foto NASA de archivo. NASA, Public domain, vía Wikimedia Commons'), 'nochebuena-a-oscuras-en-cuba-la-une-preve-1': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/3/30/Havana_malecon_%28cropped%29.jpg/960px-Havana_malecon_%28cropped%29.jpg', 'Malecón de La Habana, foto de archivo. Lukas Mathis, CC BY-SA 2.0, vía Wikimedia Commons'), 'un-millon-de-hogares-nicaraguenses-vive-de-las-remesas': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c3/%D0%9A%D0%B0%D1%84%D0%B5%D0%B4%D1%80%D0%B0%D0%BB%D1%8C%D0%BD%D1%8B%D0%B9_%D1%81%D0%BE%D0%B1%D0%BE%D1%80_%D0%B2_%D0%9C%D0%B0%D0%BD%D0%B0%D0%B3%D1%83%D0%B0_%28cropped%29.jpg/960px-%D0%9A%D0%B0%D1%84%D0%B5%D0%B4%D1%80%D0%B0%D0%BB%D1%8C%D0%BD%D1%8B%D0%B9_%D1%81%D0%BE%D0%B1%D0%BE%D1%80_%D0%B2_%D0%9C%D0%B0%D0%BD%D0%B0%D0%B3%D1%83%D0%B0_%28cropped%29.jpg', 'Managua, foto de archivo. Виктор Пинчук, CC BY-SA 4.0, vía Wikimedia Commons'), 'quien-gobierna-nicaragua-ortega-suma-mas-de-seis-semanas': ('https://upload.wikimedia.org/wikipedia/commons/a/a5/Daniel_Ortega_on_July_20%2C_2024_%282%29.jpg', 'Daniel Ortega, foto pública de archivo. State Duma of the Russian Federation, CC BY 4.0, vía Wikimedia Commons'), 'carney-repite-como-personaje-del-ano-en-canada-the': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/8/82/Mark_Carney_Argentina_v_Spain_19_July_2026-303_%283x4_close_up_cropped%29.jpg/960px-Mark_Carney_Argentina_v_Spain_19_July_2026-303_%283x4_close_up_cropped%29.jpg', 'Mark Carney, primer ministro de Canadá, foto pública de archivo. Bryan Berlin, CC BY-SA 4.0, vía Wikimedia Commons'), 'freno-permanente-a-trump-un-juez-le-prohibe-castigar': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/5/58/International_Criminal_Court_building_%282019%29_in_The_Hague_01_%28cropped%29.jpg/960px-International_Criminal_Court_building_%282019%29_in_The_Hague_01_%28cropped%29.jpg', 'Corte Penal Internacional en La Haya, foto de archivo. OSeveno, CC BY-SA 3.0, vía Wikimedia Commons'), 'wall-street-cierra-temprano-y-arranca-el-rally-de': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/7/78/New_York_Stock_Exchange_Facade_2015.jpg/960px-New_York_Stock_Exchange_Facade_2015.jpg', 'Bolsa de Nueva York en Wall Street, foto de archivo. Jeffrey Zeldman from Manhattan, USA, CC BY 2.0, vía Wikimedia Commons'), 'pekin-lo-confirma-hoy-la-tregua-comercial-con-ee': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f2/2015_Ma%E2%80%93Xi_Meeting_08.jpg/960px-2015_Ma%E2%80%93Xi_Meeting_08.jpg', 'Xi Jinping, foto pública de archivo. Office of the President of the Republic of China (Taiwan), Attribution, vía Wikimedia Commons'), 'pastilla-contra-el-dolor-fuerte-sin-opioides-la-fda': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7f/Hydrocodone_Opioid.jpg/960px-Hydrocodone_Opioid.jpg', 'Pastillas opioides, foto de archivo. Guian Bolisay, CC BY-SA 2.0, vía Wikimedia Commons'), 'sin-recambio-plasmatico-la-fda-amplia-cablivi-para-una': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1d/FreshFrozenPlasma.JPG/960px-FreshFrozenPlasma.JPG', 'Plasma sanguíneo, foto de archivo. DiverDave, CC BY-SA 3.0, vía Wikimedia Commons'), 'alerta-vigente-en-california-frente-del-pacifico-trae-nieve': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1c/Sierra_Nevada_aerial.jpg/960px-Sierra_Nevada_aerial.jpg', 'Sierra Nevada en California, foto de archivo. Jeffrey Pang from Pittsburgh, PA, USA, CC BY 2.0, vía Wikimedia Commons'), 'el-radar-militar-persigue-al-trineo-el-norad-rastrea': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/5/56/Cheyenne_Mountain_Space_Force_Station_Base_Upgrade_Photos_%288248119%29.jpg/960px-Cheyenne_Mountain_Space_Force_Station_Base_Upgrade_Photos_%288248119%29.jpg', 'Complejo Cheyenne Mountain del NORAD, foto oficial de archivo. U.S. Space Force photo by Airman 1st Class Justin Todd, Public domain, vía Wikimedia Commons'), 'cena-de-poder-en-mar-a-lago-trump-cita': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/f/fa/Mar-a-Lago%2C_Palm_Beach._FL%2C_US.jpg/960px-Mar-a-Lago%2C_Palm_Beach._FL%2C_US.jpg', 'Mar-a-Lago en Florida, foto de archivo. Jud McCranie, CC BY-SA 4.0, vía Wikimedia Commons'), 'nochebuena-bajo-tormenta-241-vuelos-cancelados-y-518-retrasos': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c5/DenverAirport2023.jpg/960px-DenverAirport2023.jpg', 'Aeropuerto Internacional de Denver, foto de archivo. Murphpics, CC BY-SA 4.0, vía Wikimedia Commons'), 'moscu-levanta-la-voz-rusia-advierte-a-washington-contra': ('https://upload.wikimedia.org/wikipedia/commons/1/1c/Vladimir_Putin_%282026_02_23%29_%28cropped%29.jpg', 'Vladimir Putin, foto pública de archivo. Kremlin.ru, CC BY 4.0, vía Wikimedia Commons'), 'ice-salio-a-cazar-en-plena-navidad-anuncia-arrestos': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e3/ICE_Arrest.jpg/960px-ICE_Arrest.jpg', 'Arresto de ICE, foto oficial de archivo. U.S. Immigration and Customs Enforcement, Public domain, vía Wikimedia Commons'), 'navidad-entre-escombros-venezuela-cumple-seis-meses-de-los': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/1/18/La_Guaira.jpg/960px-La_Guaira.jpg', 'La Guaira, Venezuela, foto de archivo. Karla García Fernández, CC BY 2.0, vía Wikimedia Commons'), 'mexico-vende-como-nunca-exportaciones-se-disparan-44-3': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/7/74/Montaje_de_Manzanillo.jpg/960px-Montaje_de_Manzanillo.jpg', 'Manzanillo, Colima, puerto exportador de México, foto de archivo. Montaje realizado por User:Wovedro., CC BY-SA 4.0, vía Wikimedia Commons'), 'ya-es-oficial-el-salario-minimo-en-colombia-sube': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/2/20/Bogota%2C_Colombia_%2836668708290%29.jpg/960px-Bogota%2C_Colombia_%2836668708290%29.jpg', 'Bogotá, foto de archivo. Pedro Szekely from Los Angeles, USA, CC BY-SA 2.0, vía Wikimedia Commons'), 'trump-firmo-la-ley-agricola-frena-por-dos-anos': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/6/69/Catoctin_Mountain_and_farm_MD1.jpg/960px-Catoctin_Mountain_and_farm_MD1.jpg', 'Granja en EE. UU., foto de archivo. Acroterion, CC BY-SA 4.0, vía Wikimedia Commons'), 'no-vayas-hoy-uscis-cierra-todos-sus-centros-de': ('https://upload.wikimedia.org/wikipedia/commons/4/49/2023_green_card_front.jpg', 'Tarjeta de residencia de EE. UU. emitida por USCIS, foto de archivo. U.S. Citizenship and Immigration Services (USCIS), Public domain, vía Wikimedia Commons'), 'tragedia-en-vispera-de-navidad-choque-en-boca-de': ('https://upload.wikimedia.org/wikipedia/commons/4/41/Playa_Itsmo_Caribe.jpg', 'Boca de Uchire, Venezuela, foto de archivo. Jesús Rincón, CC BY-SA 4.0, vía Wikimedia Commons'), 'tres-disparos-en-bogota-atacan-la-camioneta-de-seguridad': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d5/Polic%C3%ADa_colombiana_motorizada.jpg/960px-Polic%C3%ADa_colombiana_motorizada.jpg', 'Policía colombiana motorizada en Bogotá, foto de archivo. Yeffer Julian Alfonso Jimenez; Policía Nacional de los colombianos., CC BY-SA 2.0, vía Wikimedia Commons'), 'luz-verde-con-candados-viva-y-volaris-podran-fusionarse': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/6/61/N531VL_Volaris_Airbus_A320-271N_s-n_7626_%2838892933654%29.jpg/960px-N531VL_Volaris_Airbus_A320-271N_s-n_7626_%2838892933654%29.jpg', 'Avión de Volaris, foto de archivo. Tomás Del Coro from Las Vegas, Nevada, USA, CC BY-SA 2.0, vía Wikimedia Commons'), 'tres-virus-a-la-vez-en-ee-uu-gripe': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/0/00/Viruses-12-00504-g001.webp/960px-Viruses-12-00504-g001.webp', 'Virus de la gripe, imagen CDC de archivo. Hi Eun Jung and Heung Kyu Lee, CC BY 4.0, vía Wikimedia Commons'), 'charros-le-roba-el-juego-a-venados-en-la': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b5/Charros_de_Jalisco_insignia.jpg/960px-Charros_de_Jalisco_insignia.jpg', 'Insignia de Charros de Jalisco, identidad real del equipo. Wikimedia Commons, CC BY-SA 4.0, vía Wikimedia Commons'), 'pomares-deja-tendido-a-rivas-tigres-gana-7-6': ('https://upload.wikimedia.org/wikipedia/commons/b/b4/LeonesEscudo.jpg', 'Escudo de los Leones de León, identidad real del equipo. Joos102, CC BY-SA 4.0, vía Wikimedia Commons'), 'pausa-navidena-en-dominicana-el-round-robin-de-lidom': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9f/Estadio_quisqueya_santo_domingo_dominican_republic_1.jpg/960px-Estadio_quisqueya_santo_domingo_dominican_republic_1.jpg', 'Estadio Quisqueya, casa de Licey y Escogido, foto de archivo. Calt2001, CC0, vía Wikimedia Commons'), 'ni-el-grinch-se-salvo-se-cayo-en-plena': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/a/af/Santa_Claus_in_a_parade_in_Toronto_2007_dsc128.jpg/960px-Santa_Claus_in_a_parade_in_Toronto_2007_dsc128.jpg', 'Caravana navideña, foto de archivo. Glogger, CC BY-SA 3.0, vía Wikimedia Commons'), 'lista-negra-de-washington-ee-uu-revoca-o-niega': ('https://upload.wikimedia.org/wikipedia/commons/f/fb/Sandra_Torres_%28septiembre_2020%29_%28cropped%29.jpg', 'Sandra Torres, foto pública de archivo. Carlos Sebastián, CC BY 4.0, vía Wikimedia Commons'), 'nochebuena-de-luto-en-chiapas-combi-cae-a-un': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b7/UsumacintaYaxchilan16.JPG/960px-UsumacintaYaxchilan16.JPG', 'Carretera en Chiapas, foto de archivo. Thelmadatter, CC BY-SA 3.0, vía Wikimedia Commons'), 'silencio-en-navidad-trump-anuncia-que-ya-rige-el': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c7/Kiev%2C_la_maison_aux_Chim%C3%A8res.jpg/960px-Kiev%2C_la_maison_aux_Chim%C3%A8res.jpg', 'Kiev, Ucrania, foto de archivo. Wikipedro, CC BY-SA 4.0, vía Wikimedia Commons'), 'europa-cierra-la-puerta-bruselas-amenaza-con-suspender-la': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d2/Belgique_-_Bruxelles_-_Schuman_-_Berlaymont_-_01.jpg/960px-Belgique_-_Bruxelles_-_Schuman_-_Berlaymont_-_01.jpg', 'Edificio Berlaymont de la Comisión Europea en Bruselas, foto de archivo. EmDee, CC BY-SA 4.0, vía Wikimedia Commons'), 'huida-en-marcha-jefes-del-eln-refugiados-en-cuba': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d8/Flag_of_ELN.svg/960px-Flag_of_ELN.svg.png', 'ELN, foto de archivo. Fibonacci (talk), Public domain, vía Wikimedia Commons'), 'el-petroleo-se-desploma-mas-de-3-el-mensaje': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/5/5c/Oil_pumpjack_in_the_Permian_Basin.jpg/960px-Oil_pumpjack_in_the_Permian_Basin.jpg', 'Pozo petrolero en la cuenca Pérmica, foto de archivo. Quintin Soloviev, CC BY 4.0, vía Wikimedia Commons'), 'locura-en-carolina-los-gigantes-dejan-tendidos-a-ponce': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/5/5e/Hiram_Bithorn_Stadium_2.JPG/960px-Hiram_Bithorn_Stadium_2.JPG', 'Estadio Hiram Bithorn en Puerto Rico, foto de archivo. Mtmelendez, CC BY-SA 3.0, vía Wikimedia Commons'), 'via-libre-en-miami-juez-desestima-la-demanda-contra': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9d/Little_Havana%2C_Miami%2C_Florida_2021_-_Welcome.jpg/960px-Little_Havana%2C_Miami%2C_Florida_2021_-_Welcome.jpg', 'Miami, Florida, foto de archivo. Sharon Hahn Darlin, CC BY 2.0, vía Wikimedia Commons'), '83-anos-de-fe-cortados-prohiben-en-nicaragua-la': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1b/Corinto_Puerto.jpg/960px-Corinto_Puerto.jpg', 'Corinto, Nicaragua, foto de archivo. Martin Kulldorff, CC BY-SA 4.0, vía Wikimedia Commons'), 'guerra-del-laicismo-en-quebec-la-provincia-dice-que': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/4/43/City_Hall_of_Quebec_City_2026.JPG/960px-City_Hall_of_Quebec_City_2026.JPG', 'Ayuntamiento de la ciudad de Quebec, foto de archivo. Canmenwalker, CC BY 4.0, vía Wikimedia Commons'), 'florida-bajo-el-agua-en-visperas-de-navidad-hasta': ('https://upload.wikimedia.org/wikipedia/commons/3/36/Urban_flood_cropped.jpg', 'Calle inundada en Florida, foto de archivo. johndal, CC BY-SA 2.0, vía Wikimedia Commons'), 'rudolph-se-escapo-un-ciervo-con-cuernos-enormes-cruzo': ('https://thumb.wikimedia.org/wikipedia/commons/thumb/9/96/Reinbukken_p%C3%A5_frisk_gr%C3%B8nt_beite._-_panoramio.jpg/960px-Reinbukken_p%C3%A5_frisk_gr%C3%B8nt_beite._-_panoramio.jpg', 'Reno, foto de archivo. Are G Nilsen, CC BY-SA 3.0, vía Wikimedia Commons')}
def _nl_fotos_publicas():
    import html as _h
    for _root,_dirs,_files in os.walk(DOCS):
        for _fn in _files:
            if not _fn.endswith('.html'): continue
            _p=os.path.join(_root,_fn); _s=open(_p,encoding='utf-8').read(); _o=_s
            def _repl(m):
                c=m.group(0)
                for slug,(url,cred) in NL_FOTOS_PUBLICAS.items():
                    if f'/2026/12/24/{slug}/' in c:
                        c=re.sub(r'<img alt="[^"]*"','<img alt="'+_h.escape(cred,quote=True)+'"',c,count=1)
                        c=re.sub(r'src="[^"]*"','src="'+url+'"',c,count=1)
                        return c.replace('>Imagen ilustrativa<','>Foto de archivo<')
                return c
            _s=re.sub(r'<article class="card">.*?</article>',_repl,_s,flags=re.S)
            if _s!=_o: open(_p,'w',encoding='utf-8').write(_s)
try:
    _nl_fotos_publicas()
except Exception as _e:
    print('NL_FOTOS_PUBLICAS',_e)

# NL_LOGOS_OFICIALES 24 dic 2026: empresa/liga nombrada (Volaris/Viva, ligas
# invernales) lleva logo oficial junto a foto pública real, identificación
# editorial nominativa con crédito, nunca como patrocinio. Político nombrado:
# cara oficial pública (Trump y todo político); prohibida foto genérica sin
# mezcla de logos/rostros/elementos oficiales.
NL_LOGOS_OFICIALES={'luz-verde-con-candados-viva-y-volaris-podran-fusionarse': [('Volaris', 'https://upload.wikimedia.org/wikipedia/commons/8/89/Volaris_Logo.jpg'), ('Viva', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1f/Viva_Logo.svg/330px-Viva_Logo.svg.png')], 'charros-le-roba-el-juego-a-venados-en-la': [('Liga Mexicana del Pacífico', 'https://upload.wikimedia.org/wikipedia/en/f/f9/Logo_LMP_2026.png')], 'pausa-navidena-en-dominicana-el-round-robin-de-lidom': [('LIDOM', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/50/Dominican_Republic_Professional_Baseball_League_Logo.png/330px-Dominican_Republic_Professional_Baseball_League_Logo.png')], 'locura-en-carolina-los-gigantes-dejan-tendidos-a-ponce': [('Liga de Béisbol Profesional Roberto Clemente', 'https://thumb.wikimedia.org/wikipedia/en/thumb/d/d4/Liga_de_B%C3%A9isbol_Profesional_Roberto_Clemente_logo.png/330px-Liga_de_B%C3%A9isbol_Profesional_Roberto_Clemente_logo.png')], 'pausa-navidena-en-el-caribe-asi-regresan-las-ligas': [('Liga Mexicana del Pacífico', 'https://upload.wikimedia.org/wikipedia/en/f/f9/Logo_LMP_2026.png'), ('LIDOM', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/50/Dominican_Republic_Professional_Baseball_League_Logo.png/330px-Dominican_Republic_Professional_Baseball_League_Logo.png'), ('Liga Roberto Clemente', 'https://thumb.wikimedia.org/wikipedia/en/thumb/d/d4/Liga_de_B%C3%A9isbol_Profesional_Roberto_Clemente_logo.png/330px-Liga_de_B%C3%A9isbol_Profesional_Roberto_Clemente_logo.png')], 'pomares-deja-tendido-a-rivas-tigres-gana-7-6': [('Leones de León', 'https://upload.wikimedia.org/wikipedia/commons/b/b4/LeonesEscudo.jpg')]}
