"""Sonido del cierre BEBENGERS, sintetizado con numpy (sin samples ni licencias).

Lee los mismos tiempos que la animación (config.js), así que cada golpe cae en su lugar
aunque se muevan los tiempos.

Uso:  python3 sonido.py config.js salida.wav
"""
import json
import re
import sys
import wave

import numpy as np

SR = 48000
rnd = np.random.default_rng(2026)


def leer_config(ruta):
    txt = open(ruta, encoding='utf-8').read()
    return json.loads(re.search(r'=\s*(\{.*\})\s*;', txt, re.S).group(1))


def t_(d):
    return np.arange(int(SR * d)) / SR


def banda(x, lo=None, hi=None):
    """Filtro pasa-banda suave en frecuencia (FFT)."""
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    if lo:
        g *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
    if hi:
        g *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * g, n)


def svf(x, fc, q=2.0):
    """Filtro pasa-banda que cambia de frecuencia en el tiempo (para el "riser")."""
    lp = bp = 0.0
    out = np.empty_like(x)
    for i in range(len(x)):
        f = 2 * np.sin(np.pi * min(fc[i], SR / 6) / SR)
        hp = x[i] - lp - bp / q
        bp += f * hp
        lp += f * bp
        out[i] = bp
    return out


def env(n, a, d, curva=4.0):
    e = np.ones(n)
    na = max(1, int(a * SR))
    e[:na] = np.linspace(0, 1, na)
    e[na:] = np.exp(-curva * np.arange(n - na) / (d * SR))
    return e


def sierra(f, t):
    return 2 * ((f * t) % 1) - 1


class Mezcla:
    def __init__(self, dur):
        self.n = int(dur * SR)
        self.seco = np.zeros((2, self.n))
        self.envio = np.zeros((2, self.n))

    def poner(self, x, t0, gan=1.0, pan=0.0, rev=0.3):
        i = int(t0 * SR)
        if i >= self.n:
            return
        x = x[: self.n - i]
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        for c, k in ((0, l), (1, r)):
            self.seco[c, i:i + len(x)] += x * gan * k * 1.41
            self.envio[c, i:i + len(x)] += x * gan * k * 1.41 * rev

    def final(self):
        # reverberación de sala grande: ruido con caída exponencial, distinto en cada canal
        largo = int(3.2 * SR)
        tt = np.arange(largo) / SR
        out = self.seco.copy()
        for c in range(2):
            ir = rnd.standard_normal(largo) * np.exp(-tt * 2.2)
            ir = banda(ir, 80, 6000)
            ir /= np.sqrt(np.sum(ir ** 2))
            m = 1 << int(np.ceil(np.log2(self.n + largo)))
            w = np.fft.irfft(np.fft.rfft(self.envio[c], m) * np.fft.rfft(ir, m), m)[: self.n]
            out[c] += w * 0.9
        # compresión suave y normalización
        out = np.tanh(out * 1.2) / np.tanh(1.2)
        out /= np.max(np.abs(out)) + 1e-9
        return out * 0.89


def golpe_sub(dur=3.5, f0=90, f1=28):
    t = t_(dur)
    f = f1 + (f0 - f1) * np.exp(-t * 6)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * env(len(t), .005, dur, 3.5)


def braam(dur=5.0):
    t = t_(dur)
    x = np.zeros_like(t)
    for f, g in ((55, 1), (55.4, .8), (82.4, .7), (110, .6), (130.8, .45), (164.8, .25)):
        vib = 1 + .003 * np.sin(2 * np.pi * 5 * t)
        x += g * sierra(f * vib, t)
    x = banda(x, 30, 900)
    e = np.minimum(1, t / .06) * np.exp(-t * .75)
    return x * e / 3


def ruido_golpe(dur=1.5):
    t = t_(dur)
    return banda(rnd.standard_normal(len(t)), 60, 5000) * np.exp(-t * 7)


def clonk():
    t = t_(.5)
    x = np.sin(2 * np.pi * 70 * t) * np.exp(-t * 18)
    x += .4 * banda(rnd.standard_normal(len(t)), 800, 6000) * np.exp(-t * 60)
    x += .3 * np.sin(2 * np.pi * 2600 * t) * np.exp(-t * 40)
    return x


def riser(dur):
    t = t_(dur)
    p = t / dur
    fc = 200 + 5000 * p ** 2.2
    x = svf(rnd.standard_normal(len(t)), fc, 3.0)
    x /= np.max(np.abs(x)) + 1e-9
    tono = np.sin(2 * np.pi * np.cumsum(60 + 340 * p ** 2) / SR)
    return (x * .7 + tono * .35) * p ** 2.5


def whoosh(dur=1.2):
    t = t_(dur)
    p = t / dur
    fc = 300 + 2500 * np.sin(np.pi * p)
    x = svf(rnd.standard_normal(len(t)), fc, 1.5)
    x /= np.max(np.abs(x)) + 1e-9
    return x * np.sin(np.pi * p) ** 2


def destello(dur=1.6):
    t = t_(dur)
    x = np.zeros_like(t)
    for _ in range(14):
        f = rnd.uniform(2500, 7000)
        t0 = rnd.uniform(0, dur * .5)
        e = np.where(t > t0, np.exp(-(t - t0) * rnd.uniform(4, 9)), 0)
        x += np.sin(2 * np.pi * f * t) * e * rnd.uniform(.3, 1)
    sw = banda(rnd.standard_normal(len(t)), 3000, 12000) * np.sin(np.pi * np.minimum(1, t / dur)) ** 2
    return x / 8 + sw * .25


def tic(agudo):
    t = t_(.12)
    f = 2300 if agudo else 1700
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 90) +
            .5 * banda(rnd.standard_normal(len(t)), 2000, 9000) * np.exp(-t * 200))


def sonajero(dur=.8):
    """Sonajero de bebé: muchas bolitas chocando muy rápido."""
    t = t_(dur)
    x = np.zeros_like(t)
    golpes = np.sort(rnd.uniform(0, dur * .85, 70))
    for g in golpes:
        i = int(g * SR)
        n = int(.03 * SR)
        ff = rnd.uniform(3500, 7500)
        tt = np.arange(n) / SR
        trozo = np.sin(2 * np.pi * ff * tt) * np.exp(-tt * 160) * rnd.uniform(.4, 1)
        x[i:i + n] += trozo[: len(x) - i]
    x = banda(x + .15 * rnd.standard_normal(len(t)) * (x != 0), 2500, 12000)
    return x * np.sin(np.pi * t / dur) ** .5


def generar(cfg, salida):
    T = cfg['tiempos']
    fin = T['fin']
    m = Mezcla(fin + .3)
    golpe = T['golpe_titulo']

    # zumbido grave de fondo que crece hasta el golpe y se queda abajo
    t = t_(fin)
    crece = np.clip((t - T['luz_enciende']) / (golpe - T['luz_enciende']), 0, 1) ** 1.5
    nivel = np.where(t < golpe, .25 + .55 * crece, .45)
    nivel *= np.clip(t / 1.5, 0, 1) * np.clip((fin - t) / 1.5, 0, 1)
    dron = (np.sin(2 * np.pi * 41.2 * t) + .6 * np.sin(2 * np.pi * 61.7 * t) + .3 * np.sin(2 * np.pi * 82.4 * t))
    dron *= 1 + .25 * np.sin(2 * np.pi * .18 * t)
    aire = banda(rnd.standard_normal(len(t)), 100, 700) * 1.6
    m.poner((dron * .35 + aire * .25) * nivel, 0, .9, 0, .15)

    # la luz se enciende con parpadeos
    for dt in (0, .3, .45):
        m.poner(clonk(), T['luz_enciende'] + dt, .9 * (1 if dt else .7), 0, .5)

    # subida de tensión mientras pasan las letras gigantes
    d = golpe - T['siluetas_desde']
    m.poner(riser(d), T['siluetas_desde'], .7, 0, .35)
    m.poner(whoosh(1.4), T['siluetas_desde'] + d * .35, .55, .6, .3)
    m.poner(whoosh(1.0), T['siluetas_desde'] + d * .7, .6, -.5, .3)

    # GOLPE del título
    m.poner(braam(), golpe, 1.0, 0, .45)
    m.poner(golpe_sub(), golpe, 1.1, 0, .2)
    m.poner(ruido_golpe(), golpe, .55, 0, .6)

    m.poner(destello(1.0), T['subtitulo'], .35, .3, .5)
    m.poner(destello(), T['brillo_1'], .5, -.4, .5)
    m.poner(destello(), T['brillo_2'], .45, .4, .5)

    # "Véala en" y la fecha: golpes más suaves
    m.poner(golpe_sub(2.5, 70, 30), T['vision'], .7, 0, .4)
    m.poner(destello(2.0), T['vision'] + .2, .45, 0, .6)
    m.poner(golpe_sub(2.5, 70, 30), T['fecha'], .75, 0, .4)
    m.poner(ruido_golpe(1.0), T['fecha'], .25, 0, .7)

    # tic-tac de la cuenta regresiva (cada vez que cambian los números)
    k = 0
    s = T['cuenta'] + 1.5
    while s < fin - .8:
        m.poner(tic(k % 2 == 0), s, .5, 0, .25)
        k += 1
        s += 1.0
    m.poner(golpe_sub(2.5, 60, 26), T['cuenta'], .6, 0, .4)

    # remate: el sonajero del bebé
    m.poner(sonajero(), fin - 1.35, .55, .2, .35)

    out = m.final()
    pcm = (out.T * 32767).astype('<i2')
    with wave.open(salida, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == '__main__':
    generar(leer_config(sys.argv[1]), sys.argv[2])
