"""Música de fondo "de noticiero" (dramática, sensacionalista) generada por código: libre de derechos.

Uso: python3 herramientas/musica.py salida.wav DURACION_SEG [cortes separados por comas] [semilla]
Ej.:  python3 herramientas/musica.py musica.wav 22.4 0,4.5,9.2,16.1,19.6 3

Pulso de sintetizador en tonalidad menor a 124 BPM, bajo, tambores tipo taiko, platillo con ruido,
golpes de impacto en cada cambio de escena y un "riser" antes del cierre. Todo sintetizado aquí.
"""
import sys, wave
import numpy as np

SR = 44100


def env(n, a=0.005, d=0.25):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.exp(-t / d)
    return e


def saw(f, n, det=0.0):
    t = np.arange(n) / SR
    s = 2 * ((t * f * (1 + det)) % 1) - 1
    return s


def lp_fast(x, cutoff):
    """Pasabajos por FFT (rápido)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x))


def nota(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def generar(dur, cortes, semilla=1):
    rng = np.random.default_rng(semilla)
    n = int((dur + 8) * SR)
    out = np.zeros(n)
    bpm = 124; beat = 60 / bpm; corchea = beat / 2
    # progresiones en menor (raíces MIDI), elegidas por semilla
    progs = [[50, 46, 41, 45], [50, 53, 46, 45], [45, 41, 43, 40], [52, 48, 50, 47]]
    prog = progs[semilla % len(progs)]
    compas = beat * 4
    # pulso (ostinato) y bajo
    patron = [0, 0, 12, 0, 7, 0, 10, 7]
    t = 0.0; k = 0
    while t < dur:
        raiz = prog[int(t // compas) % len(prog)]
        ln = int(corchea * SR * 0.9)
        i0 = int(t * SR)
        f = nota(raiz + 12 + patron[k % 8])
        s = (saw(f, ln) + saw(f, ln, 0.006)) * env(ln, 0.003, 0.09)
        out[i0:i0 + ln] += 0.16 * s
        if k % 2 == 0:  # bajo en negras
            lb = int(beat * SR * 0.95)
            fb = nota(raiz - 12)
            tb = np.arange(lb) / SR
            sb = (np.sin(2 * np.pi * fb * tb) + 0.3 * saw(fb, lb)) * env(lb, 0.004, 0.22)
            out[i0:i0 + lb] += 0.30 * sb
        t += corchea; k += 1
    # pad de cuerdas (acorde menor) muy suave
    t = 0.0
    while t < dur:
        raiz = prog[int(t // compas) % len(prog)]
        ln = int(compas * SR); i0 = int(t * SR)
        pad = np.zeros(ln)
        for iv in (0, 3, 7):
            for dt in (-0.004, 0.0, 0.005):
                pad += saw(nota(raiz + iv), ln, dt)
        tt = np.arange(ln) / SR
        pad *= np.minimum(1, tt / 0.4) * np.minimum(1, (compas - tt) / 0.3)
        out[i0:i0 + ln] += 0.025 * pad
        t += compas
    out = lp_fast(out, 2400)
    # percusión
    def bombo(i0, g=0.9):
        ln = int(0.35 * SR); tt = np.arange(ln) / SR
        f = 120 * np.exp(-tt * 18) + 42
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9)
        out[i0:i0 + ln] += g * s[: len(out[i0:i0 + ln])]
    def taiko(i0, g=0.5):
        ln = int(0.5 * SR); tt = np.arange(ln) / SR
        f = 90 * np.exp(-tt * 6) + 60
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 7)
        s += 0.3 * lp_fast(rng.standard_normal(ln), 600) * np.exp(-tt * 20)
        out[i0:i0 + ln] += g * s[: len(out[i0:i0 + ln])]
    def hat(i0, g=0.05):
        ln = int(0.05 * SR); s = rng.standard_normal(ln)
        s = s - lp_fast(s, 7000)
        out[i0:i0 + ln] += g * s * np.exp(-np.arange(ln) / SR * 80)[: len(out[i0:i0 + ln])]
    b = 0
    t = 0.0
    while t < dur:
        i0 = int(t * SR)
        if b % 4 in (0, 2): bombo(i0, 0.7)
        if b % 4 == 3 or (b % 8 == 7): taiko(i0, 0.45)
        hat(i0 + int(corchea * SR), 0.06)
        t += beat; b += 1
    # impactos en cada corte (boom + platillo de ruido)
    for c in cortes:
        i0 = int(c * SR)
        ln = int(2.2 * SR); tt = np.arange(ln) / SR
        boom = np.sin(2 * np.pi * np.cumsum(70 * np.exp(-tt * 3) + 32) / SR) * np.exp(-tt * 2.2)
        crash = rng.standard_normal(ln); crash = crash - lp_fast(crash, 3000)
        crash *= np.exp(-tt * 2.5) * 0.18
        seg = out[i0:i0 + ln]
        seg += (0.9 * boom + crash)[: len(seg)]
    # riser antes del último corte
    if len(cortes) > 1:
        fin = cortes[-1]; ini = max(0, fin - 2.0)
        i0, i1 = int(ini * SR), int(fin * SR); ln = i1 - i0
        if ln > 0:
            tt = np.arange(ln) / SR
            r = rng.standard_normal(ln); r = r - lp_fast(r, 1500)
            out[i0:i1] += 0.25 * r * (tt / tt[-1]) ** 2
    out = out[: int(dur * SR)]
    # fundido de salida y normalización con compresión suave
    fo = int(min(1.5, dur / 4) * SR)
    out[-fo:] *= np.linspace(1, 0, fo)
    out = np.tanh(out * 1.4)
    out /= np.max(np.abs(out)) + 1e-9
    return (out * 0.9 * 32767).astype(np.int16)


if __name__ == "__main__":
    sal, dur = sys.argv[1], float(sys.argv[2])
    cortes = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 and sys.argv[3] else [0.0]
    sem = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    a = generar(dur, cortes, sem)
    with wave.open(sal, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(a.tobytes())
    print("ok", sal)
