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
import copy, datetime as dt, glob, html, json, os, re, shutil, unicodedata, tempfile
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
    if ruta_rel.endswith(".html") and "nl_fotos_reales" in globals():
        contenido = nl_fotos_reales(contenido)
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
            permalink = art.get("data-permalink")
            if permalink:
                if not re.fullmatch(rf"/{fecha:%Y/%m/%d}/[a-z0-9-]+/", permalink):
                    raise SystemExit(f"BUILD SAFETY: invalid saved permalink {permalink}")
                if permalink in usadas:
                    raise SystemExit(f"BUILD SAFETY: duplicate saved permalink {permalink}")
            elif clave in por_titulo:
                mapa[slug] = por_titulo[clave]["url"]
                continue
            base = permalink or f"/{fecha:%Y/%m/%d}/{slugify(titulo)}/"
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
        if fecha>=dt.date(2026,12,31):
            label=s.find(class_="barra-fecha")
            if label and f"{fecha.day} de {MESES[fecha.month-1]} de {fecha.year}" in label.text:barra.string=label.text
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
                          ("/#videos","▶ Videos"),("/archivo/","Archivo")]:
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
        extra=BeautifulSoup(tick+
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
    comparte = next((x for x in scripts if "compartir-btns" in x and "var ICO=" in x and "var NOTAS=" not in x), "")
    comparte = comparte.replace("'https://www.notilatinos.com/#/nota/'+slug",
                                "(document.querySelector('link[rel=canonical]')||{}).href||location.href")
    return estilo, fuentes, str(cab), str(pie), comparte



# NL_FOTOS_PUBLICAS 24 dic 2026 (auditoria Alieber): prohibida foto generica/IA
# cuando exista foto publica real del rostro/lugar/equipo nombrado. Este mapa
# reemplaza en cada build las 14 imagenes IA del bloque 11:40 ET por fotos
# reales distintas con credito; tambien quita logos-badge repetidos en una
# misma pagina (queda la primera aparicion). Regla permanente, no revertir.
NL_FOTOS_PUBLICAS_1140={'01': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/2/2f/Headquarter_Red_Cross_Washington_03.jpg/960px-Headquarter_Red_Cross_Washington_03.jpg', 'Sede nacional de la Cruz Roja Americana en Washington, foto de archivo. Burkhard Mücke, CC BY-SA 4.0, vía Wikimedia Commons', 'Sede histórica de la Cruz Roja Americana en Washington.', 'Burkhard Mücke, CC BY-SA 4.0, vía Wikimedia Commons. Foto de archivo.'], '02': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/4/42/ICE_HSI_Special_Response_Team_%28SRT%29_San_Francisco_1.jpg/960px-ICE_HSI_Special_Response_Team_%28SRT%29_San_Francisco_1.jpg', 'Agente de ICE con insignias oficiales DHS/ICE, foto de archivo. U.S. Immigration and Customs Enforcement, dominio público, vía Wikimedia Commons', 'Agente de ICE en operativo, foto de archivo.', 'U.S. Immigration and Customs Enforcement, dominio público, vía Wikimedia Commons.'], '03': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d6/Albert_Ramdin%2C_2012.jpg/960px-Albert_Ramdin%2C_2012.jpg', 'Albert Ramdin, secretario general de la OEA, foto de archivo. Juan Manuel Herrera/OAS, CC BY 2.0, vía Wikimedia Commons', 'Albert Ramdin, de la OEA, en Washington.', 'Juan Manuel Herrera/OAS, CC BY 2.0, vía Wikimedia Commons. Foto de archivo.'], '04': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/7/71/Claudia_Sheinbaum_el_21_de_enero_de_2026.jpg/960px-Claudia_Sheinbaum_el_21_de_enero_de_2026.jpg', 'Claudia Sheinbaum en conferencia mañanera, foto de archivo vía Wikimedia Commons', 'Claudia Sheinbaum en conferencia mañanera.', 'Foto de archivo vía Wikimedia Commons.'], '05': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9d/Donald_Trump_greets_Prime_Minister_of_Canada_Mark_Carney%2C_Tuesday%2C_May_6%2C_2025%2C_at_the_West_Wing_entrance_of_the_White_House.jpg/960px-Donald_Trump_greets_Prime_Minister_of_Canada_Mark_Carney%2C_Tuesday%2C_May_6%2C_2025%2C_at_the_West_Wing_entrance_of_the_White_House.jpg', 'Donald Trump recibe a Mark Carney en la Casa Blanca, foto oficial de archivo. Gabriel B Kotico, Casa Blanca, vía Wikimedia Commons', 'Donald Trump y Mark Carney en la Casa Blanca.', 'Foto oficial de la Casa Blanca por Gabriel B Kotico, vía Wikimedia Commons. Foto de archivo.'], '06': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/2/22/Cerro_Havana_residential_street.jpg/960px-Cerro_Havana_residential_street.jpg', 'Calle del Cerro, La Habana, Cuba, foto de archivo. Jan Pešula, CC0, vía Wikimedia Commons', 'Calle del Cerro, en La Habana.', 'Jan Pešula, CC0, vía Wikimedia Commons. Foto de archivo.'], '07': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b0/El_Chipote._Nicaragua.jpg/960px-El_Chipote._Nicaragua.jpg', 'Liberación de detenidos en El Chipote, Nicaragua, foto de archivo. Jorge Mejía Peralta, CC BY, vía Wikimedia Commons', 'Liberación de detenidos en El Chipote, Nicaragua.', 'Jorge Mejía Peralta, CC BY, vía Wikimedia Commons. Foto de archivo.'], '08': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/d/df/NYers_Against_ICE_protest_2025-09-25_068.jpg/960px-NYers_Against_ICE_protest_2025-09-25_068.jpg', 'Manifestantes contra ICE con pancarta en Nueva York, foto de archivo. SWinxy, CC BY 4.0, vía Wikimedia Commons', 'Protesta contra ICE, foto de archivo.', 'SWinxy, CC BY 4.0, vía Wikimedia Commons. Foto de archivo.'], '09': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/8/89/Eccles_Building_%2826088200676%29.jpg/960px-Eccles_Building_%2826088200676%29.jpg', 'Edificio Eccles de la Reserva Federal en Washington, foto oficial de archivo. Federalreserve, dominio público, vía Wikimedia Commons', 'Edificio Eccles de la Reserva Federal.', 'Federalreserve, dominio público, vía Wikimedia Commons. Foto de archivo.'], '10': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/1/19/Cat_eating_from_a_bowl.jpg/960px-Cat_eating_from_a_bowl.jpg', 'Gato comiendo de su plato, foto de archivo. Andre Engels, CC BY 1.0, vía Wikimedia Commons', 'Gato comiendo de su plato.', 'Andre Engels, CC BY 1.0, vía Wikimedia Commons. Foto de archivo.'], '11': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/6/66/Union_Square_Rain_%2850187045607%29.jpg/960px-Union_Square_Rain_%2850187045607%29.jpg', 'Union Square, Nueva York, bajo la lluvia, foto de archivo. TaurusEmerald, CC BY, vía Wikimedia Commons', 'Union Square, Nueva York, bajo la lluvia.', 'TaurusEmerald, CC BY, vía Wikimedia Commons. Foto de archivo.'], '12': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4a/Seats_in_cholo.JPG/960px-Seats_in_cholo.JPG', 'Estadio Isidoro García de Mayagüez, casa de los Indios, foto de archivo. El Johnson, CC BY-SA 3.0, vía Wikimedia Commons', 'Estadio Isidoro García, casa de los Indios de Mayagüez.', 'El Johnson, CC BY-SA 3.0, vía Wikimedia Commons. Foto de archivo.'], '13': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3e/Los_que_hacen_posible_el_juego.jpg/960px-Los_que_hacen_posible_el_juego.jpg', 'Estadio Antonio Herrera Gutiérrez de Barquisimeto, casa de Cardenales de Lara, foto de archivo. Davdomin, CC BY-SA 4.0, vía Wikimedia Commons', 'Estadio Antonio Herrera Gutiérrez, casa de Cardenales de Lara.', 'Davdomin, CC BY-SA 4.0, vía Wikimedia Commons. Foto de archivo.'], '14': ['https://thumb.wikimedia.org/wikipedia/commons/thumb/5/56/Pernil.1.jpg/960px-Pernil.1.jpg', 'Pernil asado listo para servir en Navidad, foto de archivo. Ekem, CC BY-SA 4.0, vía Wikimedia Commons', 'Pernil asado listo para servir.', 'Ekem, CC BY-SA 4.0, vía Wikimedia Commons. Foto de archivo.']}
def nl_fotos_reales(t):
    for num,(url,alt,cap,cred) in NL_FOTOS_PUBLICAS_1140.items():
        old="/img/ed6-1140-%s.svg"%num
        if old not in t: continue
        t=re.sub(r'<img alt="[^"]*"([^>]*?)src="'+re.escape(old)+r'"',
                 lambda m:'<img alt="'+html.escape(alt,quote=True)+'"'+m.group(1)+'src="'+url+'"',t)
        t=t.replace("https://www.notilatinos.com"+old,url).replace(old,url)
        t=re.sub(r'(src="'+re.escape(url)+r'"[^>]*/><span class="etiqueta-ilustrativa">)Imagen ilustrativa(</span>)',r'\1Foto de archivo\2',t)
        if "fig-heroe" in t:
            t=re.sub(r'<figcaption>[^<]*<span class="credito">Imagen ilustrativa generada con IA\. NotiLatinos\.</span></figcaption>',
                     "<figcaption>"+html.escape(cap)+' <span class="credito">'+html.escape(cred)+"</span></figcaption>",t,count=1)
    seen=set(); out=[]; last=0
    for m in re.finditer(r'<img [^>]*src="([^"]+)"[^>]*/>',t):
        if "height:34px" in m.group(0) and m.group(1) in seen:
            out.append(t[last:m.start()]); last=m.end()
        else:
            seen.add(m.group(1))
    out.append(t[last:])
    return re.sub(r'<span class="nl-logos"[^>]*></span>',"", "".join(out))

# NL_MEJORAS 24 dic 2026: ticker, buscador visible, nav completa, videos propios.
# Regla de imagen: rostro reconocible de la figura nombrada e identidad real
# del equipo (uniforme/logo) con foto de derechos verificados y crédito;
# nunca imagen genérica cuando exista una real lícita. Sin copiar a otros medios.
NL_VIDEOS=[("9EfF3vccLSc","Las 7 noticias más destacadas · 8:00 a. m. Miami"),
 ("OaXQhFAmDaU","Las 7 noticias más destacadas · 3:00 a. m. Miami"),
 ("Rk42_3-ce8Q","¡Feliz Navidad! De nuestra familia NotiLatinos a la tuya"),
 ("Jk0yCMeRX_w","¡ICE apunta a Houston!"),
 ("-WF_Y0WcNXY","7 noticias que sacuden la víspera de Navidad")]
def nl_youtube_records():
    """Editorially verified public videos from the official channel, not an automatic search."""
    path = os.path.join(RAIZ, "youtube-videos.json")
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8") as fh:
        items = json.load(fh)
    seen, records = set(), []
    for item in items:
        vid = item.get("id", "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid) or vid in seen:
            continue
        if item.get("url") not in (f"https://www.youtube.com/watch?v={vid}",
                                  f"https://www.youtube.com/shorts/{vid}"):
            continue
        if item.get("source", "").rstrip("/").lower() != "https://www.youtube.com/@notilatinos":
            continue
        seen.add(vid); records.append(item)
    return records


def nl_yt_date(item):
    stamp = item.get("published", "")
    if not stamp:
        return ""
    try:
        from zoneinfo import ZoneInfo
        if "T" in stamp:
            date = dt.datetime.fromisoformat(stamp).astimezone(ZoneInfo("America/New_York" if item.get("edition_timezone") == "Miami" else "America/Chicago")).date()
        else:
            date = dt.date.fromisoformat(stamp)
        return f"{date.day} de {MESES[date.month-1]} de {date.year}"
    except (ValueError, TypeError):
        return ""


def nl_yt_card(item, *, gallery=False):
    title = html.escape(item["title"]); url = html.escape(item["url"], quote=True)
    thumb = f"https://i.ytimg.com/vi/{item['id']}/hqdefault.jpg"
    fecha = html.escape(nl_yt_date(item))
    article = item.get("article") or ""
    related = (f'<p><a href="{html.escape(article, quote=True)}" style="color:#f5c400">Leer la nota relacionada →</a></p>'
               if re.fullmatch(r"/20[0-9]{2}/[0-9]{2}/[0-9]{2}/[a-z0-9-]+/",article) else "")
    clase = "vcard" if gallery else "nl-video"
    return (f'<article class="{clase}"><a href="{url}" aria-label="Ver en YouTube: {title}" '
            'rel="noopener" target="_blank" style="display:block;color:inherit;text-decoration:none">'
            f'<img src="{thumb}" alt="Miniatura oficial: {title}" width="480" height="360" loading="lazy" decoding="async" '
            'style="width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:8px"/>'
            f'<h3 style="margin:10px 0 4px;color:#fff">{title}</h3>'
            f'<p style="font-size:13px;color:#d8e5e8;margin:5px 0">{fecha}</p>'
            '<span style="display:inline-block;background:#f5c400;color:#071e2b;padding:7px 12px;border-radius:6px;font-weight:800">▶ Ver en YouTube</span></a>'
            f'{related}</article>')


def nl_videos_html():
    items = nl_youtube_records()
    if not items:
        items = [{"id":v,"title":t,"url":f"https://www.youtube.com/watch?v={v}"} for v,t in NL_VIDEOS]
    # Six to eight fresh cards, prioritizing the longer analysis over its duplicate Short.
    selected = [v for v in items if not v.get("gallery_only") and v["id"] not in {"TtmdYZll1iQ","EOcuZQ3P4B8","qd3ERM6u6Vk","Ypw3aIrT2VM"}][:8]
    sports = next((v for v in items if v["id"] == "17MrAixylNs"),None)
    if sports and sports not in selected:
        selected[-1]=sports
    cards="".join(nl_yt_card(v) for v in selected)
    return ('<section class="bloque nl-videos" id="videos" aria-label="Videos de YouTube">'
            '<h2>▶ Videos de NotiLatinos en YouTube</h2>'
            '<div class="nl-videos-grid">'+cards+'</div>'
            '<p><a href="/videos/" style="color:#f5c400;font-weight:800">Ver todos los videos →</a> · '
            '<a href="https://www.youtube.com/@NotiLatinos" target="_blank" rel="noopener" style="color:#f5c400;font-weight:800">Ir al canal oficial →</a></p></section>')


def nl_video_links(art, url):
    items = [v for v in nl_youtube_records() if v.get("article")==url]
    if not items:
        return
    # Put the direct link to the most specific report first on the updated Cuba story.
    items.sort(key=lambda v:0 if v["id"]=="km-bgPMKQh0" else 1)
    links = "".join(
        f'<li><a href="{html.escape(v["url"],quote=True)}" target="_blank" rel="noopener" '
        f'aria-label="Ver en YouTube: {html.escape(v["title"],quote=True)}">▶ {html.escape(v["title"])} · Ver en YouTube</a>'
        f'<small> ({html.escape(nl_yt_date(v))})</small></li>' for v in items)
    block=BeautifulSoup('<aside class="nl-youtube-links" aria-label="Videos del canal oficial" '
        'style="background:#fff8e6;border-left:4px solid #f5c400;padding:14px 18px;margin:18px 0">'
        '<h2 style="font-size:22px;margin:0 0 10px">Videos de NotiLatinos en YouTube</h2>'
        '<ul style="margin:0;padding-left:18px">'+links+'</ul></aside>',"lxml").body.aside
    fig=art.select_one("figure.fig-heroe")
    if fig:
        fig.insert_after(block.extract())
    else:
        art.append(block.extract())


def nl_video_gallery():
    """Update the existing dedicated videos page; retain its historical cards below."""
    path=os.path.join(SAL,"videos","index.html")
    records=nl_youtube_records()
    if not records or not os.path.isfile(path):
        return
    with open(path,encoding="utf-8") as fh:
        page=BeautifulSoup(fh.read(),"lxml")
    main=page.find("main"); grid=main.select_one("section.grid") if main else None
    if not grid:
        return
    ticker=page.select_one(".ticker")
    if ticker:
        ticker.clear()
        tag=page.new_tag("span"); tag.string="VIDEOS"; ticker.append(tag)
        ticker.append("Actualizado con publicaciones del canal oficial @NotiLatinos")
    headings=main.find_all("p",class_="sub",recursive=False)
    if headings:
        headings[-1].string="Últimas publicaciones del canal. Toca la miniatura o Ver en YouTube para abrir el video."
    intro=BeautifulSoup('<h2>Últimos videos publicados</h2><section class="grid" aria-label="Últimos videos de YouTube">'+
                       "".join(nl_yt_card(v,gallery=True) for v in records)+'</section>'
                       '<p><a href="https://www.youtube.com/@NotiLatinos" target="_blank" rel="noopener" style="color:#f5c400;font-weight:800">Ver canal oficial y suscribirse →</a></p>'
                       '<h2>Archivo de videos</h2>',"lxml").body
    for item in list(intro.contents):
        grid.insert_before(item.extract())
    oldfeat=grid.select_one(".feat")
    if oldfeat:
        oldfeat["class"]=[c for c in oldfeat.get("class",[]) if c!="feat"]
    image=page.find("meta",property="og:image")
    if image:image["content"]=f"https://i.ytimg.com/vi/{records[0]['id']}/hqdefault.jpg"
    description=page.find("meta",attrs={"name":"description"})
    if description:description["content"]="Videos recientes, reportajes y archivo del canal oficial @NotiLatinos. Enlaces directos para verlos en YouTube."
    # Improve gallery mobile fit without changing archive players.
    style=page.find("style")
    if style:style.string=(style.string or "")+"\n.grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr))}.vcard h3{line-height:1.15;font-size:22px}"
    with open(path,"w",encoding="utf-8") as fh:fh.write(str(page))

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
<link rel="stylesheet" href="/img/nl-editorial.css">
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


def tarjeta_actual(n):
    """Card from today's canonical article (never recycled from an old section)."""
    art = n["art"]
    im = art.select_one(".fig-heroe img") or art.find("img")
    label = texto(art.select_one(".fig-heroe .etiqueta-ilustrativa")) or "Imagen ilustrativa"
    title = html.escape(n["titulo"])
    u = html.escape(n["url"], quote=True)
    desc = html.escape(n.get("desc") or texto(art.select_one(".bajada")))
    kicker = html.escape(n.get("kicker") or n["seccion"])
    source = html.escape(im.get("src", ""), quote=True) if im else ""
    alt = html.escape(im.get("alt", n["titulo"]), quote=True) if im else title
    visual = f'<img src="{source}" alt="{alt}" loading="lazy" decoding="async"/><span class="etiqueta-ilustrativa">{html.escape(label)}</span>' if source else ""
    return (f'<article class="card"><a class="card-img" href="{u}" aria-label="{title}">{visual}'
            f'<span class="kicker">{kicker}</span></a><div class="card-body"><h3><a href="{u}">{title}</a></h3>'
            f'<p class="card-bajada">{desc}</p><a class="btn" href="{u}">Leer la nota →</a></div></article>')


def minuto_nota(n):
    time = n["art"].select_one(".firma time[datetime]")
    stamp = time.get("datetime", "") if time else ""
    try:
        d = dt.datetime.fromisoformat(stamp)
        return d.timestamp() if d.tzinfo else 0
    except ValueError:
        return 0


def seccion_actual(p, nombre, fecha, notas):
    """Keep the section header but replace historical body with current date only."""
    if nombre == "contacto":
        return
    actuales = [n for n in notas if n["fecha"] == fecha and
                (nombre == "lo-ultimo" or n["seccion"] == nombre)]
    actuales.sort(key=minuto_nota, reverse=True)
    cab = p.select_one(".pagina-cab")
    if not cab:
        return
    for child in list(p.children):
        if child is not cab:
            child.extract()
    meta = cab.select_one(".pagina-meta")
    if meta:
        meta.string = f"{len(actuales)} noticias · {fecha_larga(fecha)}"
    tit = f"Hoy · {fecha.day} de {MESES[fecha.month - 1]}"
    cuerpo = f'<h2 class="sub-seccion">{tit}</h2>'
    if actuales:
        cuerpo += '<div class="fila-4">' + "".join(tarjeta_actual(n) for n in actuales) + '</div>'
    else:
        cuerpo += '<p>Por ahora no hay novedades verificadas en esta sección. Consulta las ediciones anteriores en el archivo.</p>'
    cuerpo += '<p class="pagina-meta"><a href="/archivo/">Consultar noticias de fechas anteriores en el archivo →</a></p>'
    for node in list(BeautifulSoup(cuerpo, "lxml").body.contents):
        p.append(node.extract())


def bloque_archivo(eds, actual):
    """Sección fija «Archivo de ediciones» con enlace a cada fecha."""
    hoy = eds[-1][0]
    items = []
    for f, _ in reversed(eds):
        num = (f - dt.date(2026, 12, 19)).days + 1
        if f == hoy:
            items.append(f'<li><a href="/edicion/{f.isoformat()}/"><strong>{fecha_larga(f)} · '
                         f'Edición N.º {num}</strong></a> · <a href="/">Portada actual</a></li>')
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
            f'{MESES[fecha.month-1]} de {fecha.year}, conservadas por corte. '
            '<a href="/" style="color:#f2b705;font-weight:700">Ir a la edición '
            'de hoy</a> · <a href="/archivo/" style="color:#f2b705;'
            'font-weight:700">Ver todas las ediciones por fecha</a></p></section>')


# ------------------------------------------------------------------ build
def main():
    global SAL
    eds = cargar_ediciones()
    # A normal build deletes docs. Never do so if already-published editions lack a source file.
    source_dates = {f.isoformat() for f, _ in eds}
    public_dates = {os.path.join(*os.path.relpath(p, SAL).split(os.sep)[:3]).replace(os.sep, "-")
                    for p in glob.glob(os.path.join(SAL, "20[0-9][0-9]", "*", "*", "*", "index.html"))}
    missing = sorted(public_dates - source_dates)
    if missing:
        raise SystemExit("BUILD SAFETY: public editions without source: " + ", ".join(missing)
                         + ". Restore the original source before rebuilding docs.")
    notas, mapas = construir_registro(eds)
    published_urls = {"/" + os.path.relpath(os.path.dirname(p), SAL).replace(os.sep, "/") + "/"
                      for p in glob.glob(os.path.join(SAL, "20[0-9][0-9]", "*", "*", "*", "index.html"))}
    source_urls = {n["url"] for n in notas}
    lost = sorted(published_urls - source_urls)
    if lost:
        raise SystemExit(f"BUILD SAFETY: {len(lost)} published URLs absent from source: "
                         + ", ".join(lost[:8]) + ". Restore their exact permalinks before rebuilding.")
    final = SAL
    old_paths = {os.path.relpath(p, final) for p in glob.glob(os.path.join(final, "**", "index.html"), recursive=True)}
    work = tempfile.mkdtemp(prefix=".nl-build-", dir=RAIZ)
    stage = os.path.join(work, "docs")
    backup = os.path.join(work, "previous")
    SAL = stage
    committed = False
    try:
        render(eds, notas, mapas)
        from herramientas import modernizar, redaccion
        redaccion.revisar(stage)
        modernizar.DOC = __import__("pathlib").Path(stage)
        modernizar.main()
        redaccion.terminar(stage)
        absent = sorted(p for p in old_paths if not os.path.isfile(os.path.join(stage, p)))
        if absent:
            raise SystemExit(f"BUILD SAFETY: {len(absent)} published pages would disappear: " + ", ".join(absent[:8]))
        if os.path.isdir(final):
            os.replace(final, backup)
        try:
            os.replace(stage, final)
        except BaseException:
            if os.path.isdir(backup):
                os.replace(backup, final)
            raise
        committed = True
    finally:
        SAL = final
        if committed or not os.path.isdir(backup):
            shutil.rmtree(work, ignore_errors=True)


def render(eds, notas, mapas):
    os.makedirs(SAL)
    shutil.copytree(os.path.join(RAIZ, "img"), os.path.join(SAL, "img"))
    if os.path.isdir(os.path.join(RAIZ, "videos")):
        shutil.copytree(os.path.join(RAIZ, "videos"), os.path.join(SAL, "videos"))
        nl_video_gallery()
    idx_ed = {f: i for i, (f, _) in enumerate(eds)}
    article_templates = {f: plantilla(s, mapas[i], f) for i, (f, s) in enumerate(eds)}

    # --- notas, cada una con su página
    for n in notas:
        i = idx_ed[n["fecha"]]
        mapa = mapas[i]
        tpl = article_templates[n["fecha"]]
        art = copy.copy(n["art"])
        reescribir(art, mapa)
        del art["hidden"]
        art["id"] = "nota"
        nl_video_links(art, n["url"])
        bajada = texto(art.select_one(".bajada")) or n["titulo"]
        im = art.select_one(".fig-heroe img") or art.find("img")
        imagen = DOM + im["src"] if im and im.get("src", "").startswith("/") else None
        n["desc"], n["imagen"] = bajada, imagen
        n["kicker"] = texto(art.select_one(".nota-kicker")) or n["seccion"]
        pub = dt.datetime.combine(n["fecha"], dt.time(5, 0)).isoformat() + "-05:00"
        # Preserve legacy metadata; new notes carry the actual explicit timestamp.
        if re.match(r"d\d+-dot-", n["slug"]):
            stamp = art.select_one(".firma time[datetime]")
            if stamp:
                pub = stamp["datetime"]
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
    # All current news before video embeds, so mobile readers see the day's full edition.
    seen_urls = set()
    for card in list(port.select("article.card")):
        a = card.select_one("h3 a[href]")
        u = a.get("href") if a else None
        if u and u in seen_urls:
            card.decompose()
        elif u:
            seen_urls.add(u)
    limpiar_portada(port, f_hoy, es_hoy=True)
    videos_by_id={v["id"]:v for v in nl_youtube_records()}
    cuba_link_ids=["km-bgPMKQh0","cTH1D74KJkI","COFdVS7Yy98"]
    # Editorial context, distinct from the current article's reporting.
    if f_hoy==dt.date(2026,12,28):
        first=port.select_one("#matutina-2026-12-28")
        if first:
            links=[videos_by_id[k] for k in cuba_link_ids if k in videos_by_id]
            if links:
                block=('<div aria-label="Videos relacionados en YouTube" style="padding:12px 5px"><strong>Videos relacionados de NotiLatinos</strong><div style="display:flex;gap:9px;flex-wrap:wrap">'+
                       "".join(f'<a class="btn" href="{html.escape(v["url"],quote=True)}" target="_blank" rel="noopener">▶ {html.escape(v["title"])} · YouTube</a>' for v in links)+'</div></div>')
                first.append(BeautifulSoup(block,"lxml").body.div.extract())
    for history in port.select('details[id^="hemeroteca-cortes-"]'): history.decompose()
    port.append(BeautifulSoup(nl_videos_html(), "lxml").body.section.extract())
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
        seccion_actual(p, nombre, f_hoy, notas)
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
    for (f, s), m in zip(eds, mapas):
        t = plantilla(s, m, f)
        p = copy.copy(s.find(id="portada")); reescribir(p, m); p.attrs.pop("hidden", None)
        limpiar_portada(p, f, es_hoy=False)
        p.insert(0, BeautifulSoup(banner_archivo(f), "lxml").body.section.extract())
        # Complete dated archive: every canonical article for this date remains discoverable.
        historical = [n for n in notas if n["fecha"] == f]
        historical.sort(key=lambda n: (n["seccion"], n["titulo"]))
        index = ('<section class="bloque"><h2 class="bloque-titulo">Todas las notas de esta edición</h2><ul>'
                 + "".join(f'<li><a href="{n["url"]}">{html.escape(n["titulo"])}</a> · {html.escape(n["kicker"])}</li>' for n in historical)
                 + '</ul></section>')
        p.append(BeautifulSoup(index, "lxml").body.section.extract())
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
                      'hoy también está en la portada. Todas quedan guardadas '
                      'aquí, con su fecha original.</p></section>'
                      + bloque_archivo(eds, None) + "</div>")
    escribir("archivo/index.html",
             pagina(tpl, titulo="Archivo de ediciones por fecha — NotiLatinos",
                    desc="Archivo de NotiLatinos: todas las ediciones diarias por fecha, de la más reciente a la más antigua.",
                    canon=f"{DOM}/archivo/", cuerpo=cuerpo_archivo))
    anteriores = [(f, ruta) for f, ruta in archivo if f < f_hoy]
    if anteriores:
        f, ruta = anteriores[-1]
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
    nl_ingles(f_hoy, [f for f, _ in eds])
    print(f"Listo: {len(notas)} notas, {len(eds)} ediciones, portada del {hoy}.")


# NL_INGLES 24 dic 2026: switch English/Espanol + /en/ en cada build. Sin Donar.
# Titulares nuevos: anadir su traduccion fiel a traducciones-en.json (href->[titulo,bajada]).
def nl_ingles(f_hoy, edition_dates):
    #!/usr/bin/env python3
    # NL_INGLES 24 dic 2026: version en ingles /en/ de NotiLatinos.
    # Sin Donar. Traduce interfaz + titulares/resumenes del mapa
    # traducciones-en.json (href -> [titulo_en, bajada_en]); las notas completas
    # enlazan a la nota en espanol, indicado en el boton. Rostros/imagenes intactos.
    import os, re, json, html, glob
    BASE=os.path.dirname(os.path.abspath(__file__)); DOCS=SAL; OUT=DOCS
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
     ('Imagen ilustrativa','Illustrative image'),('Foto de archivo','File photo'),('Gráfico editorial','Editorial graphic'),('Consultar noticias de fechas anteriores en el archivo →','Browse earlier editions in the archive →'),('Por ahora no hay novedades verificadas en esta sección. Consulta las ediciones anteriores en el archivo.','No verified new stories in this section yet. Browse earlier editions in the archive.'),('noticias ·','stories ·'),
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
     ('noticias para nuestra gente','news for our people'),('Sección','Section'),('notas ·','stories ·'),('Hoy ·','Today ·'),('Del 20 de diciembre','From December 20'),('Los titulares del día','Headlines of the day'),('Béisbol venezolano','Venezuelan baseball'),('Béisbol dominicano','Dominican baseball'),('Béisbol mexicano','Mexican baseball'),('Fútbol del continente','Soccer across the continent'),('Cierre patronal y mercado','Lockout and market'),('Hipismo','Horse racing'),
     ('Ver más notas de hoy','See more of today\'s stories'),
     ('noticias latinas en EE. UU.','Latino news in the U.S.'),('jueves December 24 de 2026','Thursday, December 24, 2026'),
     ('Miércoles 23 de diciembre de 2026','Wednesday, December 23, 2026'),('Martes 22 de diciembre de 2026','Tuesday, December 22, 2026'),
     ('Lunes 21 de diciembre de 2026','Monday, December 21, 2026'),('Domingo 20 de diciembre de 2026','Sunday, December 20, 2026'),
     ('Sábado 19 de diciembre de 2026','Saturday, December 19, 2026'),
     ('Las 7 noticias más destacadas','The 7 top stories'),('¡Feliz Navidad! De nuestra familia NotiLatinos a la tuya','Merry Christmas! From our NotiLatinos family to yours'),
     ('¡ICE apunta a Houston!','ICE sets its sights on Houston!'),('7 noticias que sacuden la víspera de Navidad','7 stories shaking Christmas Eve'),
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
        return re.sub(r'<article class="card[^"]*">.*?</article>',rep,s,flags=re.S)
    def translate_ticker(s):
        # ticker links text = headline ES; replace by map via href
        def rep(m):
            href=m.group(1)
            return f'<a href="{href}">{html.escape(TR[href][0])}</a>' if href in TR else m.group(0)
        s=re.sub(r'<a href="(/20[0-9]{2}/[^"]+)">[^<]+</a>',rep,s)
        def rep2(m):
            href=m.group(1)
            return m.group(0).replace(m.group(2),html.escape(TR[href][0])) if href in TR else m.group(0)
        return re.sub(r'<a href="(/20[0-9]{2}/[^"]+)">.*?<span class="ult-tit">(.*?)</span>',rep2,s,flags=re.S)
    def to_en(s,es_path,en_path,only_today=False):
        if only_today:
            s=re.sub(r'<article class="card[^"]*">.*?</article>',
                     lambda m:m.group(0) if f'/{f_hoy:%Y/%m/%d}/' in m.group(0) else '',s,flags=re.S)
        s=translate_cards(s); s=translate_ticker(s)
        es_days = "Lunes Martes Miércoles Jueves Viernes Sábado Domingo".split()
        en_days = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
        en_months = "January February March April May June July August September October November December".split()
        for f in edition_dates:
            full_es = f"{es_days[f.weekday()]} {f.day} de {MESES[f.month-1]} de {f.year}"
            full_en = f"{en_days[f.weekday()]}, {en_months[f.month-1]} {f.day}, {f.year}"
            s = re.sub(re.escape(full_es), lambda _: full_en, s, flags=re.I)
        for a,b in UI: s=s.replace(a,b)
        s=s.replace('<html lang="es">','<html lang="en">')
        s=s.replace('content="es_US"','content="en_US"')
        # nav/sections/app/archive to EN equivalents
        s=re.sub(r'href="/seccion/([a-z-]+)/"',r'href="/en/seccion/\1/"',s)
        s=s.replace('href="/archivo/"','href="/en/archivo/"').replace('href="/app/"','href="/en/app/"')
        s=s.replace('href="/#videos"','href="/en/#videos"')
        s=re.sub(r'<link[^>]*rel="canonical"[^>]*>',f'<link href="{DOM}{en_path}" rel="canonical"/>',s,count=1)
        s=re.sub(r'(property="og:url" content=")[^"]*(")',rf'\g<1>{DOM}{en_path}\g<2>',s)
        s=add_switch(s,'en',es_path,en_path)
        return s
    pages=[('index.html','/','/en/',False),('app/index.html','/app/','/en/app/',True)]
    for f in sorted(glob.glob(os.path.join(DOCS,'seccion','*','index.html'))):
        slug=os.path.basename(os.path.dirname(f))
        pages.append((f'seccion/{slug}/index.html',f'/seccion/{slug}/',f'/en/seccion/{slug}/',True))
    for rel,es,en,only in pages:
        p=os.path.join(OUT,rel); s=open(p,encoding='utf-8').read()
        # ES: switch + hreflang
        open(p,'w',encoding='utf-8').write(add_switch(s,'es',es,en))
        dest=os.path.join(DOCS,en.strip('/'),'index.html'); os.makedirs(os.path.dirname(dest),exist_ok=True)
        open(dest,'w',encoding='utf-8').write(to_en(s,es,en,only))
        print('EN',en)
    index=open(os.path.join(DOCS,'index.html'),encoding='utf-8').read()
    # Archivo EN
    months_en = "January February March April May June July August September October November December".split()
    days_en = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
    def en_label(f):
        return f"{days_en[f.weekday()]}, {months_en[f.month-1]} {f.day}, {f.year}"
    eds=[(f"{en_label(f)} · Edition No. {(f-dt.date(2026,12,19)).days+1}",
          f"/edicion/{f.isoformat()}/")
         for f in sorted(edition_dates, reverse=True)]
    items=''.join(f'<li><a href="{u}">{t}</a></li>' for t,u in eds)
    s=re.sub(r'<main.*?</main>',f'<main class="cont"><h1>Edition archive</h1><p>Every edition is saved with its date. Past editions are in Spanish and are never presented as today\'s news.</p><ul>{items}</ul></main>',index,flags=re.S)
    dest=os.path.join(DOCS,'en','archivo','index.html'); os.makedirs(os.path.dirname(dest),exist_ok=True)
    open(dest,'w',encoding='utf-8').write(to_en(s,'/archivo/','/en/archivo/'))
    print('EN archivo')
    # sitemap: anadir EN
    sm=os.path.join(DOCS,'sitemap.xml'); x=open(sm,encoding='utf-8').read()
    if '/en/' not in x:
        add=''.join(f'<url><loc>{DOM}{en}</loc><lastmod>{f_hoy.isoformat()}</lastmod></url>' for _,_,en,_ in pages)
        add+=f'<url><loc>{DOM}/en/archivo/</loc><lastmod>{f_hoy.isoformat()}</lastmod></url>'
        open(sm,'w',encoding='utf-8').write(x.replace('</urlset>',add+'</urlset>'))
    print('traducciones',len(TR))

if __name__ == "__main__":
    main()
