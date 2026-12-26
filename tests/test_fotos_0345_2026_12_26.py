from pathlib import Path
from bs4 import BeautifulSoup
import json
R=Path(__file__).resolve().parents[1];D=R/'docs'
m=json.loads((R/'herramientas/fotos_0345_2026_12_26.json').read_text())
assert len(m)==10
archive=BeautifulSoup((D/'edicion/2026-12-26/index.html').read_text(),'lxml')
for d in m:
    u=d['permalink']
    a=BeautifulSoup((D/u.strip('/')/'index.html').read_text(),'lxml')
    f=a.select_one('.fig-heroe')
    assert f.img['src']==d['path'] and f.img['alt']==d['alt'],u
    assert f.select_one('.etiqueta-ilustrativa').get_text()==d['label'],u
    assert f.select_one('.credito a[href]'),u
    assert (D/d['path'].lstrip('/')).stat().st_size>10000,u
    assert archive.select_one(f'a.card-img[href="{u}"] img[src="{d["path"]}"]'),u
    if d.get('extra'):
        assert a.select_one(f'img[src="{d["extra"]["path"]}"]'),u
        assert (D/d['extra']['path'].lstrip('/')).is_file()
print('10 corrected article images, captions, rights, official documents and archive cards verified.')
