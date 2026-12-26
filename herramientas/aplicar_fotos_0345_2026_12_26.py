from pathlib import Path
from bs4 import BeautifulSoup
import json
ROOT=Path(__file__).resolve().parent
# This script operates only on its named edition; editorial text and permanent links are retained.
p=Path('ediciones/2026-12-26.html')
s=BeautifulSoup(p.read_text(),'lxml')
m=json.loads(Path('herramientas/fotos_0345_2026_12_26.json').read_text())
def replace_label(tag, val):
    label=tag.select_one('.etiqueta-ilustrativa')
    if label: label.string=val
    else:
        label=s.new_tag('span',attrs={'class':'etiqueta-ilustrativa'})
        label.string=val; tag.img.insert_after(label)
def add_credit(cap, d):
    cap.clear()
    cap.append(d['caption']+' ')
    span=s.new_tag('span',attrs={'class':'credito'})
    span.append(d['author']+' · ')
    a=s.new_tag('a',href=d['source']);a.string='Fuente original';span.append(a)
    span.append(' · ')
    a=s.new_tag('a',href=d['license_url']);a.string=d['license'];span.append(a)
    span.append(' · '+d.get('change','Redimensionada y convertida a WebP.'))
    cap.append(span)
def fig(d):
    f=s.new_tag('figure',attrs={'class':'fig-heroe'})
    im=s.new_tag('img',src=d['path'],alt=d['alt'],loading='lazy',decoding='async')
    f.append(im);replace_label(f,d['label'])
    cap=s.new_tag('figcaption');add_credit(cap,d);f.append(cap)
    return f
for d in m:
    u=d['permalink'];a=s.select_one(f'article.nota[data-permalink="{u}"]')
    assert a and a.select_one('.fig-heroe img'),u
    f=a.select_one('.fig-heroe'); i=f.img
    i['src']=d['path'];i['alt']=d['alt']
    for k in ('srcset','sizes'):i.attrs.pop(k,None)
    replace_label(f,d['label'])
    add_credit(f.figcaption,d)
    for link in s.select(f'a.card-img[href="{u}"]'):
        img=link.img
        if img:
            img['src']=d['path'];img['alt']=d['alt']
            for k in ('srcset','sizes'):img.attrs.pop(k,None)
        replace_label(link,d['label'])
    if d.get('extra'):
        f.insert_after(fig(d['extra']))
    assert s.select_one(f'#portada a.card-img[href="{u}"] img[src="{d["path"]}"]'),u
p.write_text(str(s))
print('10 notas, sus tarjetas y créditos actualizados; documentos originales adjuntos en las notas correspondientes.')
