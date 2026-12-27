#!/usr/bin/env python3
"""Arma ediciones/2026-12-27.html a partir de la edición del 26 y las notas nuevas."""
import html, json, os, re, sys
from bs4 import BeautifulSoup
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from notas_2026_12_27 import NOTAS

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FECHA = "2026/12/27"
HORA = "3:45 a. m. ET"
LARGA = "Domingo 27 de diciembre de 2026"
SECN = {"migracion": "Migración", "justicia": "Justicia", "cuba": "Cuba", "estados-unidos": "Estados Unidos",
        "venezuela": "Venezuela", "politica": "Política", "clima": "Clima", "deportes": "Deportes",
        "mexico": "México", "humor": "Humor"}
e = lambda s: html.escape(s, quote=True)

for n in NOTAS:
    n["url"] = f"/{FECHA}/{n['slug']}/"
    n.setdefault("etiqueta", "Imagen ilustrativa")
    n.setdefault("cred", "Imagen ilustrativa generada por NotiLatinos.")

def card(n, cls="card", btn="Leer la nota"):
    return (f'<article class="{cls}"><a aria-label="{e(n["titulo"])}" class="card-img" href="{n["url"]}">'
            f'<img alt="{e(n["alt"])}" decoding="async" loading="lazy" src="{e(n["img"])}"/>'
            f'<span class="etiqueta-ilustrativa">{n["etiqueta"]}</span><span class="kicker">{e(n["kick"])}</span></a>'
            f'<div class="card-body"><h3><a href="{n["url"]}">{e(n["titulo"])}</a></h3>'
            f'<p class="card-bajada">{e(n["bajada"])}</p>'
            f'<a class="btn" href="{n["url"]}">{btn} <span aria-hidden="true">→</span></a></div></article>')

def articulo(n):
    cuerpo = []
    for p in n["cuerpo"]:
        cuerpo.append(p if p.startswith("<h2>") else f"<p>{p}</p>")
    fu = []
    for t, u in n["fuentes"]:
        fu.append(f'<li><a href="{e(u)}" rel="noopener">{e(t)}</a></li>' if u else f"<li>{e(t)}</li>")
    cuerpo.append('<h2>Fuentes</h2><ul class="fuentes">' + "".join(fu) + "</ul>")
    return (f'<article class="nota" data-permalink="{n["url"]}" data-seccion="{n["sec"]}" hidden="" id="vista-d27-{n["slug"]}">'
            f'<div class="nota-inner"><nav class="migas migas-nota"><a href="/">← Portada</a> / '
            f'<a href="/seccion/{n["sec"]}/">{SECN[n["sec"]]}</a></nav>'
            f'<p class="nota-kicker">{e(n["kick"])} · 27 de diciembre</p><h1>{e(n["titulo"])}</h1>'
            f'<p class="bajada">{e(n["bajada"])}</p>'
            f'<p class="firma"><time datetime="2026-12-27T03:45:00-05:00">Redacción NotiLatinos · {LARGA} · {HORA}</time></p>'
            f'<figure class="fig-heroe"><img alt="{e(n["alt"])}" decoding="async" fetchpriority="high" src="{e(n["img"])}"/>'
            f'<span class="etiqueta-ilustrativa">{n["etiqueta"]}</span>'
            f'<figcaption>{e(n["cap"])} <span class="credito">{e(n["cred"])}</span></figcaption></figure>'
            f'<div class="cuerpo">{"".join(cuerpo)}</div></div></article>')

src = open(os.path.join(RAIZ, "ediciones/2026-12-26.html"), encoding="utf-8").read()
s = BeautifulSoup(src, "lxml")
frag = lambda h: BeautifulSoup(h, "lxml").body.contents[0]

# --- cabecera
bf = s.find(class_="barra-fecha")
if bf: bf.string = f"{LARGA} · Edición N.º 9 · Edición de la mañana {HORA}"

# --- portada
port = s.find(id="portada")
port.find(class_="cinta-ultima").find("a").replace_with(frag(f'<a href="{NOTAS[0]["url"]}">{e(NOTAS[0]["titulo"])}</a>'))
port.find(class_="h1-portada").string = "NotiLatinos: noticias latinas en EE. UU. — Edición N.º 9, domingo 27 de diciembre de 2026"
secs = port.find_all("section", recursive=False)
lo_ultimo = secs[-1]
for sc in secs[:-1]:
    sc.decompose()
heroe = NOTAS[0]
principal = ('<section class="bloque"><h2 class="bloque-titulo">Titular de la mañana · 27 de diciembre · '
             f'{HORA}</h2><div class="principal-grid">' + card(heroe, "card card-heroe") +
             card(NOTAS[1], "card card-sec") + card(NOTAS[2], "card card-sec") + "</div></section>")
resto = [n for i, n in enumerate(NOTAS) if i not in (0, 1, 2)]
edicion = ('<section class="bloque"><h2 class="bloque-titulo">Edición de la mañana del 27 de diciembre · '
           f'{HORA}</h2><div class="fila-4">' + "".join(card(n) for n in resto) + "</div></section>")
port.find(class_="h1-portada").insert_after(frag(edicion))
port.find(class_="h1-portada").insert_after(frag(principal))
ul = lo_ultimo.find("ul", class_="ultimo-lista")
items = "".join(f'<li><a href="{n["url"]}"><span class="hora">{HORA} · 27 dic</span>'
                f'<span class="ult-tit">{e(n["titulo"])}</span></a></li>' for n in NOTAS)
ul.replace_with(frag(f'<ul class="ultimo-lista">{items}</ul>'))

# --- páginas de sección
for pg in s.select("div.pagina[id^=pagina-]"):
    nombre = pg["id"][len("pagina-"):]
    meta = pg.find(class_="pagina-meta")
    if meta: meta.string = re.sub(r"·.*$", f"· {LARGA}", meta.get_text())
    for h in pg.find_all("h2", class_="sub-seccion"):
        sp = h.find("span")
        if sp and sp.get_text().startswith("Hoy · 26"):
            sp.string = "Del 26 de diciembre"
    mias = NOTAS if nombre == "lo-ultimo" else [n for n in NOTAS if n["sec"] == nombre]
    cab = pg.find(class_="pagina-cab")
    if nombre == "lo-ultimo":
        u = pg.find("ul", class_="ultimo-lista")
        if u:
            nuevos = BeautifulSoup(items, "lxml").body
            for li in reversed(list(nuevos.find_all("li", recursive=False))):
                u.insert(0, li.extract())
        continue
    if mias and cab:
        bloque = ('<div><h2 class="sub-seccion"><span>Hoy · 27 de diciembre</span></h2><div class="fila-4">'
                  + "".join(card(n) for n in mias) + "</div></div>")
        b = frag(bloque)
        for el in reversed(list(b.contents)):
            cab.insert_after(el.extract())

# --- notas: fuera las de ayer (siguen en su edición), dentro las de hoy
viejas = s.select("article.nota[id^=vista-]")
ancla = viejas[0]
for n in NOTAS:
    ancla.insert_before(frag(articulo(n)))
for a in viejas:
    a.decompose()

out = str(s)
# --- buscador NOTAS
m = re.search(r"var NOTAS=\[", out)
nuevas = ",".join(json.dumps({"s": "d27-" + n["slug"], "t": n["titulo"], "k": n["kick"] + " · 27 de diciembre"},
                             ensure_ascii=False) for n in NOTAS)
out = out[:m.end()] + nuevas + "," + out[m.end():]
open(os.path.join(RAIZ, "ediciones/2026-12-27.html"), "w", encoding="utf-8").write(out)

# --- traducciones
tp = os.path.join(RAIZ, "traducciones-en.json")
tr = json.load(open(tp, encoding="utf-8"))
for n in NOTAS:
    tr[n["url"]] = list(n["en"])
json.dump(tr, open(tp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("ok", len(NOTAS), "notas")
