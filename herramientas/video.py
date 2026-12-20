"""Segmento educativo migratorio de NotiLatinos - video vertical 9:16 con subtítulos."""
import subprocess, os, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter

IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "img") + "/"
OUT = "/tmp/video_nl/"; os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1920
F_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
F_R = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf"
DORADO, PETROLEO = (245, 196, 0), (11, 42, 60)

import json, sys
# Uso: python3 herramientas/video.py guion.json voz.mp3 salida.mp4
# guion.json = [{"img": "archivo.webp", "etiqueta": "...", "texto": "...", "seg": 8.0}, ...]
CFG, VOZ, SALIDA = sys.argv[1], sys.argv[2], sys.argv[3]
ESCENAS = [(e["img"], e["etiqueta"], e["texto"], e["seg"]) for e in json.load(open(CFG, encoding="utf-8"))]


def cubrir(im, w, h):
    r = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def cuadro(i, archivo, etiqueta, texto):
    src = Image.open(IMG + archivo).convert("RGB")
    if archivo.startswith("b1d642"):  # logo: fondo petróleo con el logo al centro
        base = Image.new("RGB", (W, H), PETROLEO)
        logo = src.copy(); logo.thumbnail((620, 620))
        base.paste(logo, ((W - logo.width) // 2, 520))
    else:
        base = cubrir(src, W, H)
    # degradado oscuro abajo para leer el texto
    grad = Image.new("L", (1, H))
    for y in range(H):
        grad.putpixel((0, y), int(max(0, (y - H * 0.38) / (H * 0.62)) * 235))
    negro = Image.new("RGB", (W, H), (5, 15, 22))
    base = Image.composite(negro, base, grad.resize((W, H)))
    d = ImageDraw.Draw(base)
    # marca arriba
    d.rectangle((60, 90, 60 + 330, 150), fill=DORADO)
    d.text((80, 98), "NOTILATINOS", font=ImageFont.truetype(F_B, 42), fill=PETROLEO)
    if not archivo.startswith("b1d642"): d.text((60, 165), "Imagen ilustrativa", font=ImageFont.truetype(F_R, 26), fill=(220, 220, 220))
    # etiqueta + texto
    fe, ft = ImageFont.truetype(F_B, 46), ImageFont.truetype(F_B, 68)
    lineas = textwrap.wrap(texto, 24)
    alto = len(lineas) * 84
    y0 = H - 260 - alto
    tw = d.textlength(etiqueta, font=fe)
    d.rectangle((60, y0 - 100, 60 + tw + 40, y0 - 30), fill=DORADO)
    d.text((80, y0 - 94), etiqueta, font=fe, fill=PETROLEO)
    for k, l in enumerate(lineas):
        d.text((60, y0 + k * 84), l, font=ft, fill="white", stroke_width=3, stroke_fill=(0, 0, 0))
    d.text((60, H - 150), "notilatinos.com", font=ImageFont.truetype(F_B, 40), fill=DORADO)
    ruta = f"{OUT}cuadro_{i}.png"
    base.save(ruta)
    return ruta


partes = []
for i, (a, e, t, s) in enumerate(ESCENAS):
    png = cuadro(i, a, e, t)
    clip = f"{OUT}clip_{i}.mp4"
    n = int(round(s * 30))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", png, "-vf",
                    f"scale=1188:2112,zoompan=z='1+0.06*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps=30,"
                    f"fade=t=in:st=0:d=0.4,fade=t=out:st={s-0.4}:d=0.4",
                    "-t", str(s), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-pix_fmt", "yuv420p", clip], check=True)
    partes.append(clip)
with open(OUT + "lista.txt", "w") as f:
    f.writelines(f"file '{p}'\n" for p in partes)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", OUT + "lista.txt",
                "-i", VOZ, "-af", "apad", "-shortest",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", SALIDA], check=True)
print("ok")
