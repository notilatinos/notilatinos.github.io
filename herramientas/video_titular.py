"""Video-titular vertical 9:16 con la identidad de NotiLatinos (rojo, amarillo, negro y logo).

Uso: python3 herramientas/video_titular.py guion.json voz.mp3 salida.mp4

guion.json:
{
  "seccion": "MIGRACIÓN",
  "escenas": [
    {"img": "archivo.webp", "etiqueta": "ÚLTIMA HORA", "texto": "Titular corto", "seg": 4.0},
    ...,
    {"cierre": true, "texto": "Nota completa en", "seg": 3.5}
  ]
}
Cada escena usa su propia imagen de img/ (Ken Burns alternado). La escena "cierre" es la tarjeta
de marca con el logo. El texto entra deslizándose; abajo corre una barra de progreso amarilla.
"""
import json, os, subprocess, sys, textwrap, tempfile
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
IMG = os.path.join(RAIZ, "img")
LOGO = os.path.join(IMG, "b1d642cade93.webp")
W, H, FPS = 1080, 1920, 30
ROJO, ROJO_OSC, AMARILLO, NEGRO, BLANCO = (226, 6, 19), (150, 0, 10), (255, 214, 0), (12, 12, 12), (255, 255, 255)
F_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
F_R = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf"
f = lambda tam, b=True: ImageFont.truetype(F_B if b else F_R, tam)

CFG, VOZ, SALIDA = sys.argv[1], sys.argv[2], sys.argv[3]
G = json.load(open(CFG, encoding="utf-8"))
SECCION = G.get("seccion", "NOTICIAS").upper()
TMP = tempfile.mkdtemp(prefix="vt_")


def cubrir(im, w, h):
    r = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def logo(tam):
    lg = Image.open(LOGO).convert("RGB").resize((tam, tam), Image.LANCZOS)
    return lg


def cabecera():
    """Capa fija: barra roja con logo, nombre y sección; franja amarilla abajo."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    d.rectangle((0, 0, W, 200), fill=ROJO + (255,))
    d.rectangle((0, 200, W, 212), fill=AMARILLO + (255,))
    lg = logo(150)
    c.paste(lg, (40, 25))
    d.rectangle((40, 25, 190, 175), outline=BLANCO + (255,), width=4)
    d.text((215, 38), "NOTILATINOS", font=f(66), fill=BLANCO, stroke_width=3, stroke_fill=NEGRO)
    d.text((218, 118), "Noticias para la comunidad latina", font=f(30, False), fill=BLANCO)
    tw = d.textlength(SECCION, font=f(34))
    d.rectangle((W - tw - 80, 230, W - 40, 290), fill=AMARILLO + (255,))
    d.text((W - tw - 60, 238), SECCION, font=f(34), fill=NEGRO)
    # pie
    d.rectangle((0, H - 120, W, H - 12), fill=AMARILLO + (255,))
    d.text((40, H - 100), "notilatinos.com", font=f(52), fill=NEGRO)
    return c


def texto_capa(etiqueta, texto):
    """Capa que entra deslizándose: etiqueta roja + titular grande."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    lineas = textwrap.wrap(texto, 22)[:5]
    alto = len(lineas) * 92
    y0 = H - 190 - alto
    fe = f(46)
    tw = d.textlength(etiqueta, font=fe)
    d.rectangle((40, y0 - 108, 40 + tw + 44, y0 - 30), fill=ROJO + (255,))
    d.rectangle((40, y0 - 108, 52, y0 - 30), fill=AMARILLO + (255,))
    d.text((70, y0 - 100), etiqueta, font=fe, fill=BLANCO)
    for k, l in enumerate(lineas):
        d.text((44, y0 + k * 92), l, font=f(76), fill=BLANCO, stroke_width=4, stroke_fill=NEGRO)
    return c


def fondo(archivo):
    im = cubrir(Image.open(os.path.join(IMG, archivo)).convert("RGB"), W, H)
    # degradado oscuro abajo y suave arriba
    grad = Image.new("L", (1, H))
    for y in range(H):
        v = max(0.0, (y - H * 0.40) / (H * 0.60)) * 230 + max(0.0, (H * 0.18 - y) / (H * 0.18)) * 120
        grad.putpixel((0, y), int(min(240, v)))
    negro = Image.new("RGB", (W, H), (5, 5, 5))
    return Image.composite(negro, im, grad.resize((W, H)))


def tarjeta_cierre(texto, aviso=None):
    c = Image.new("RGB", (W, H), ROJO)
    d = ImageDraw.Draw(c)
    for y in range(H):  # degradado rojo
        k = y / H
        d.line((0, y, W, y), fill=tuple(int(ROJO[i] * (1 - k) + ROJO_OSC[i] * k) for i in range(3)))
    lg = logo(560)
    c.paste(lg, ((W - 560) // 2, 330))
    d.rectangle(((W - 560) // 2 - 8, 322, (W + 560) // 2 + 8, 898), outline=BLANCO, width=8)
    t1 = texto or "Nota completa en"
    w1 = d.textlength(t1, font=f(64))
    d.text(((W - w1) / 2, 1010), t1, font=f(64), fill=BLANCO, stroke_width=3, stroke_fill=NEGRO)
    d.rectangle((90, 1110, W - 90, 1250), fill=AMARILLO)
    w2 = d.textlength("notilatinos.com", font=f(92))
    d.text(((W - w2) / 2, 1128), "notilatinos.com", font=f(92), fill=NEGRO)
    t3 = "Síguenos para más noticias"
    w3 = d.textlength(t3, font=f(44, False))
    d.text(((W - w3) / 2, 1320), t3, font=f(44, False), fill=BLANCO)
    if aviso:
        for k, l in enumerate(textwrap.wrap(aviso, 34)):
            wl = d.textlength(l, font=f(38, False))
            d.text(((W - wl) / 2, 1440 + k * 52), l, font=f(38, False), fill=AMARILLO)
    return c


def correr(cmd):
    subprocess.run(cmd, check=True)


cab = os.path.join(TMP, "cab.png"); cabecera().save(cab)
partes = []
for i, e in enumerate(G["escenas"]):
    s = float(e["seg"]); n = int(round(s * FPS)); clip = os.path.join(TMP, f"c{i}.mp4")
    if e.get("cierre"):
        bg = os.path.join(TMP, f"bg{i}.png"); tarjeta_cierre(e.get("texto"), e.get("aviso")).save(bg)
        correr(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", bg, "-filter_complex",
                f"[0]scale=1188:2112,zoompan=z='1.0+0.05*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS},"
                f"fade=t=in:st=0:d=0.3,format=yuv420p",
                "-t", str(s), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", clip])
    else:
        bg = os.path.join(TMP, f"bg{i}.png"); fondo(e["img"]).save(bg)
        tx = os.path.join(TMP, f"tx{i}.png"); texto_capa(e["etiqueta"], e["texto"]).save(tx)
        if i % 2 == 0:
            zp = f"z='1.0+0.10*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        else:
            zp = f"z='1.10-0.10*on/{n}':x='(iw-iw/zoom)*on/{n}':y='ih/2-(ih/zoom/2)'"
        correr(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", bg, "-loop", "1", "-i", tx, "-loop", "1", "-i", cab,
                "-filter_complex",
                f"[0]scale=1296:2304,zoompan={zp}:d={n}:s={W}x{H}:fps={FPS}[b];"
                f"[b][1]overlay=x='if(lt(t,0.35),-W+W*t/0.35,0)':y=0[b2];"
                f"[b2][2]overlay=0:0,fade=t=in:st=0:d=0.25,fade=t=out:st={s-0.25}:d=0.25,format=yuv420p",
                "-t", str(s), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", clip])
    partes.append(clip)

lista = os.path.join(TMP, "lista.txt")
open(lista, "w").writelines(f"file '{p}'\n" for p in partes)
total = sum(float(e["seg"]) for e in G["escenas"])
# música de fondo de noticiero (generada, libre de derechos) con golpes en cada cambio de escena
cortes, acc = [], 0.0
for e in G["escenas"]:
    cortes.append(round(acc, 2)); acc += float(e["seg"])
musica = os.path.join(TMP, "musica.wav")
semilla = sum(map(ord, os.path.basename(SALIDA))) % 97
correr([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "musica.py"), musica,
        f"{total + 0.5:.2f}", ",".join(map(str, cortes)), str(semilla)])
correr(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lista, "-i", VOZ,
        "-f", "lavfi", "-i", f"color=c=0xFFD600:s={W}x12:r={FPS}", "-i", musica,
        "-filter_complex",
        f"[0][2]overlay=x='-w+w*t/{total:.3f}':y=H-12:shortest=1,format=yuv420p[v];"
        f"[1]apad,asplit=2[voz][vozsc];[3]volume=0.30[m];"
        f"[m][vozsc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350[md];"
        f"[voz][md]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
        "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart", SALIDA])
print("ok", SALIDA)
