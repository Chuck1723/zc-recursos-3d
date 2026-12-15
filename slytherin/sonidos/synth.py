import numpy as np, subprocess, os
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100
rng = np.random.default_rng(7)
OUT = os.path.dirname(os.path.abspath(__file__))

def T(d): return np.arange(int(d * SR)) / SR
def buf(d): return np.zeros(int(d * SR))
def place(dst, src, t0, g=1.0):
    i = int(t0 * SR); n = min(len(src), len(dst) - i)
    if n > 0: dst[i:i + n] += src[:n] * g
def env_ad(n, a, d):
    t = np.arange(n) / SR; e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d); return e
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)

def bell(f, d=2.5, g=1.0, bright=1.0):
    t = T(d); s = np.zeros_like(t)
    for ratio, amp, dec in [(1, 1, 1.0), (2.01, 0.5 * bright, 0.6), (3.0, 0.3 * bright, 0.45), (4.17, 0.22 * bright, 0.3), (5.43, 0.12 * bright, 0.2), (0.5, 0.15, 1.2)]:
        s += amp * np.sin(2 * np.pi * f * ratio * t + rng.uniform(0, 6)) * np.exp(-t / (d * dec * 0.45))
    return s * np.minimum(1, t / 0.003) * g

def shimmer(d, n=60, lo=2500, hi=9000, g=0.25, rise=False):
    out = buf(d)
    for i in range(n):
        t0 = (i / n) * d * 0.85 if rise else rng.uniform(0, d * 0.85)
        f = rng.uniform(lo, hi) if not rise else lo + (hi - lo) * (i / n) * rng.uniform(0.85, 1.15)
        place(out, bell(f, rng.uniform(0.3, 0.9), rng.uniform(0.3, 1.0), 0.5), t0, g)
    return out

def whoosh(d, f0, f1, g=1.0, q=0.5):
    # filtro de estado variable con frecuencia que se desliza (sin clics)
    n = int(d * SR); x = rng.standard_normal(n); y = np.empty(n)
    fc = f0 * (f1 / f0) ** (np.arange(n) / n); F = 2 * np.sin(np.pi * np.minimum(fc, SR / 6) / SR); Q = q * 0.6
    lo = bd = 0.0
    for i in range(n):
        hi_ = x[i] - lo - Q * bd; bd += F[i] * hi_; lo += F[i] * bd; y[i] = bd
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    y = y / (np.abs(y).max() + 1e-9)
    return y * e * g

def sweep(d, f0, f1, g=1.0, kind='sine'):
    t = T(d); f = f0 * (f1 / f0) ** (t / d); ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) if kind == 'sine' else 2 * ((ph / (2 * np.pi)) % 1) - 1
    return s * g

def pad(freqs, d, g=0.3, vib=5.0, att=0.6, rel=1.5):
    t = T(d); s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.004, 0, 0.005):
            ph = 2 * np.pi * f * (1 + det) * t + 0.003 * f / vib * np.sin(2 * np.pi * vib * t)
            s += np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.1 * np.sin(3 * ph)
    e = np.minimum(1, t / att) * np.minimum(1, (d - t) / rel)
    return s * e * g / (len(freqs) * 3)

def crackle(d, rate=60, g=0.5):
    out = buf(d); n = int(rate * d)
    for _ in range(n):
        c = hp(rng.standard_normal(int(0.004 * SR)), 1500) * np.exp(-np.arange(int(0.004 * SR)) / (0.0008 * SR))
        place(out, c, rng.uniform(0, d - 0.01), rng.uniform(0.2, 1) * g)
    return out

def reverb(x, d=2.2, mix=0.3):
    ir = rng.standard_normal(int(d * SR)) * np.exp(-np.arange(int(d * SR)) / (d * SR / 6))
    ir = lp(ir, 7000); ir[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
    w = fftconvolve(x, ir)[:len(x)]; w /= (np.abs(w).max() + 1e-9); w *= np.abs(x).max()
    return x * (1 - mix) + w * mix

def finish(name, x, tail=1.5, mix=0.3, peak=0.89):
    x = np.concatenate([x, np.zeros(int(tail * SR))]); x = reverb(x, mix=mix)
    x = np.tanh(x / (np.abs(x).max() + 1e-9) * 1.1) ; x = x / np.abs(x).max() * peak
    f = int(0.05 * SR); x[-f:] *= np.linspace(1, 0, f)
    wav = os.path.join(OUT, name + '.wav'); mp3 = os.path.join(OUT, name + '.mp3')
    import wave
    with wave.open(wav, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-b:a', '160k', mp3], check=True); os.remove(wav)
    print(name, round(len(x) / SR, 2), 's', os.path.getsize(mp3) // 1024, 'KB')

note = lambda m: 440 * 2 ** ((m - 69) / 12)

# ---------------- hechizos (golpe sincronizado con tc del widget) ----------------
def lumos(tc=1.15):
    x = buf(5.5)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)                # varita entra
    place(x, whoosh(0.5, 800, 6000, 0.5), tc - 0.35)              # carga
    for i, m in enumerate([84, 88, 91, 96]): place(x, bell(note(m), 3, 0.5), tc + i * 0.035)
    place(x, pad([note(72), note(76), note(79), note(84)], 3.6, 0.5, att=0.15, rel=2.0), tc)
    place(x, shimmer(3.5, 70, 3000, 10000, 0.18), tc)
    return finish('lumos', x)

def nox(tc=1.1):
    x = buf(4.5)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)
    place(x, sweep(1.2, 900, 90, 0.35) * np.exp(-T(1.2) / 0.5), tc)
    place(x, whoosh(1.0, 4000, 200, 0.6), tc - 0.1)
    place(x, lp(rng.standard_normal(int(0.6 * SR)), 180) * env_ad(int(0.6 * SR), 0.01, 0.2) * 3, tc)   # "fwump"
    for i, m in enumerate([79, 75, 72, 67]): place(x, bell(note(m), 2.2, 0.35, 0.6), tc + 0.05 + i * 0.12)
    place(x, pad([note(48), note(55), note(58)], 3, 0.35, att=0.3, rel=2), tc)
    return finish('nox', x, mix=0.4)

def leviosa(tc=1.6):
    x = buf(7)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)
    place(x, whoosh(0.35, 600, 3000, 0.7), 1.0)     # swish
    place(x, whoosh(0.25, 1500, 7000, 0.7), 1.38)   # flick
    for i, m in enumerate([72, 76, 79, 83, 84, 88, 91, 95, 96]): place(x, bell(note(m), 2.2, 0.45, 0.7), tc + i * 0.09)
    place(x, pad([note(64), note(67), note(71), note(76)], 4.8, 0.32, vib=4, att=0.8, rel=2), tc + 0.3)
    place(x, shimmer(4.5, 50, 2500, 8000, 0.14), tc + 0.3)
    return finish('leviosa', x)

def incendio(tc=1.2):
    x = buf(5.6)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)
    place(x, whoosh(0.5, 400, 2500, 0.6), tc - 0.4)
    ign = lp(rng.standard_normal(int(0.5 * SR)), 900) * env_ad(int(0.5 * SR), 0.005, 0.15) * 3.5; place(x, ign, tc)   # ignición
    n = int(3.0 * SR); roar = lp(rng.standard_normal(n), 1400, 3) + 0.4 * bp(rng.standard_normal(n), 1500, 4000)
    e = np.minimum(1, T(3.0) / 0.08) * np.minimum(1, (3.0 - T(3.0)) / 0.9) * (1 + 0.25 * np.sin(2 * np.pi * 7 * T(3.0)) * rng.uniform(0.5, 1))
    place(x, roar * e * 1.6, tc)
    place(x, crackle(3.2, 70, 0.7), tc + 0.1)
    place(x, sweep(0.6, 140, 55, 0.6) * env_ad(int(0.6 * SR), 0.01, 0.25), tc)
    return finish('incendio', x, mix=0.18)

def expelliarmus(tc=1.25):
    x = buf(4.5)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)
    place(x, sweep(0.45, 200, 1800, 0.25, 'saw') * np.linspace(0, 1, int(0.45 * SR)), tc - 0.45)  # carga
    zap = sweep(0.5, 2400, 300, 0.6, 'saw') * env_ad(int(0.5 * SR), 0.002, 0.15); place(x, hp(zap, 200), tc)
    place(x, hp(rng.standard_normal(int(0.25 * SR)), 800) * env_ad(int(0.25 * SR), 0.001, 0.05) * 1.5, tc)  # crack
    place(x, lp(rng.standard_normal(int(0.8 * SR)), 200) * env_ad(int(0.8 * SR), 0.003, 0.25) * 3, tc + 0.28)  # impacto
    t = T(1.0); siz = hp(rng.standard_normal(len(t)), 3000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 37 * t))) * np.exp(-t / 0.35) * 0.5
    place(x, siz, tc + 0.05)
    place(x, bell(note(62), 1.6, 0.35, 1.2), tc + 0.28)
    return finish('expelliarmus', x, mix=0.25)

def patronus(tc=1.75):
    x = buf(9.5)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)
    place(x, whoosh(0.8, 500, 2500, 0.45), 0.95)    # círculo
    place(x, whoosh(0.6, 1200, 9000, 0.7), tc - 0.3)
    for i, m in enumerate([74, 81, 86, 90, 93]): place(x, bell(note(m), 3, 0.5, 0.8), tc + i * 0.05)
    place(x, pad([note(50), note(57), note(62), note(66), note(69)], 5.8, 0.6, vib=5.5, att=0.5, rel=2.5), tc)
    place(x, shimmer(5.5, 90, 3000, 11000, 0.14), tc)
    place(x, whoosh(4.5, 300, 900, 0.25, q=0.8), tc + 0.3)   # aire del vuelo
    # galope etéreo del ciervo
    per = 2 * np.pi / 8.5; t0 = tc + 0.5
    while t0 < tc + 6.2:
        for off in (0, 0.07, 0.3, 0.37):
            th = lp(rng.standard_normal(int(0.12 * SR)), 260) * env_ad(int(0.12 * SR), 0.003, 0.03) * 1.6
            place(x, th, t0 + off, 0.5 * (1 - (t0 - tc) / 7))
            place(x, bell(rng.choice([note(86), note(90), note(93)]), 0.4, 0.12, 0.6), t0 + off)
        t0 += per
    return finish('patronus', x, mix=0.4)

# ---------------- alertas ----------------
def follow():
    x = buf(3.5)
    place(x, whoosh(0.6, 400, 4000, 0.45), 0)
    for i, m in enumerate([79, 84, 88, 91]): place(x, bell(note(m), 2.2, 0.5), 0.5 + i * 0.08)
    place(x, shimmer(2.2, 40, 3000, 9000, 0.16), 0.55)
    return finish('alerta_follow', x)

def sub():
    x = buf(5)
    place(x, whoosh(0.9, 300, 6000, 0.55), 0)
    place(x, sweep(0.5, 60, 40, 0.7) * env_ad(int(0.5 * SR), 0.005, 0.25), 0.8)
    for i, m in enumerate([67, 71, 74, 79, 83, 86, 91]): place(x, bell(note(m), 2.8, 0.5), 0.8 + i * 0.06)
    place(x, pad([note(55), note(62), note(67), note(71), note(74)], 3.6, 0.5, att=0.1, rel=2), 0.8)
    place(x, shimmer(3.2, 70, 3000, 10000, 0.16), 0.85)
    return finish('alerta_sub', x)

def tip():
    x = buf(4)
    place(x, whoosh(0.5, 500, 3000, 0.4), 0)
    for i in range(7): place(x, bell(rng.uniform(2600, 4200), 0.6, 0.55, 1.3), 0.45 + i * 0.07 + rng.uniform(0, 0.02))  # monedas
    for i, m in enumerate([76, 79, 84, 88]): place(x, bell(note(m), 2.4, 0.45), 0.75 + i * 0.07)
    place(x, shimmer(2.5, 40, 3000, 9000, 0.15), 0.8)
    return finish('alerta_donacion', x)

def bits():
    x = buf(3.5)
    place(x, whoosh(0.5, 600, 5000, 0.4), 0)
    for i in range(12): place(x, bell(note(84 + [0, 3, 7, 10, 12, 15][i % 6] + 12 * (i // 6)), 1.2, 0.4, 0.4), 0.4 + i * 0.045)
    place(x, shimmer(2.0, 50, 4000, 11000, 0.14, rise=True), 0.4)
    return finish('alerta_bits', x)

def raid():
    x = buf(6)
    place(x, lp(rng.standard_normal(int(1.2 * SR)), 300) * np.linspace(0, 1, int(1.2 * SR)) ** 2 * 1.5, 0)   # retumbe
    t = T(3.2); horn = np.zeros_like(t)
    for f in [note(43), note(50), note(55)]:
        for h in range(1, 7): horn += np.sin(2 * np.pi * f * h * t) / h ** 1.2
    horn = lp(horn, 1600) * np.minimum(1, t / 0.25) * np.minimum(1, (3.2 - t) / 1.2) * 0.35
    place(x, horn, 1.0)
    place(x, sweep(0.8, 70, 35, 0.9) * env_ad(int(0.8 * SR), 0.005, 0.35), 1.0)
    place(x, shimmer(3, 60, 2500, 9000, 0.14), 1.1)
    return finish('alerta_raid', x, mix=0.35)



def protego(tc=1.15):
    x = buf(6.5)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)
    place(x, sweep(0.6, 120, 600, 0.3) * np.linspace(0, 1, int(0.6 * SR)), tc - 0.5)
    t = T(4.8); hum = (np.sin(2 * np.pi * 110 * t) + 0.5 * np.sin(2 * np.pi * 220.7 * t) + 0.3 * np.sin(2 * np.pi * 331 * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))
    place(x, lp(hum, 900) * np.minimum(1, t / 0.15) * np.minimum(1, (4.8 - t) / 1.2) * 0.35, tc)
    for i, m in enumerate([76, 83, 88]): place(x, bell(note(m), 2.5, 0.5, 0.9), tc + i * 0.03)
    tt = 0.45
    while tt < 4.4:
        place(x, hp(rng.standard_normal(int(0.06 * SR)), 1500) * env_ad(int(0.06 * SR), 0.001, 0.015), tc + tt, 0.6)  # impacto
        place(x, bell(rng.uniform(900, 1500), 1.2, 0.4, 0.8), tc + tt)
        tt += rng.uniform(0.45, 0.75)
    return finish('protego', x)

def accio(tc=1.1):
    x = buf(6.0)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)
    place(x, whoosh(0.4, 700, 3500, 0.55), tc - 0.2)
    place(x, whoosh(1.2, 300, 3000, 0.7, q=0.4), tc + 0.05)      # objeto que viene volando
    for i, m in enumerate([79, 83, 86]): place(x, bell(note(m), 1.5, 0.35), tc + i * 0.05)
    place(x, lp(rng.standard_normal(int(0.3 * SR)), 400) * env_ad(int(0.3 * SR), 0.002, 0.07) * 2.5, tc + 1.25)  # atrapado
    for i, m in enumerate([84, 88, 91, 96]): place(x, bell(note(m), 2.2, 0.45), tc + 1.25 + i * 0.05)
    place(x, shimmer(2.5, 40, 3000, 9000, 0.14), tc + 1.3)
    return finish('accio', x)

def petrificus(tc=1.2):
    x = buf(7.0)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)
    place(x, sweep(0.3, 3000, 600, 0.5, 'saw') * env_ad(int(0.3 * SR), 0.001, 0.1), tc)
    place(x, hp(rng.standard_normal(int(0.2 * SR)), 2000) * env_ad(int(0.2 * SR), 0.001, 0.04), tc, 0.8)
    for i in range(26):  # crujidos de piedra que avanzan
        n = int(rng.uniform(0.03, 0.12) * SR); c = bp(rng.standard_normal(n), 300, 2500) * env_ad(n, 0.002, 0.03)
        place(x, c, tc + 0.3 + i * 0.06 + rng.uniform(0, 0.04), rng.uniform(0.4, 1.0))
    place(x, lp(rng.standard_normal(int(1.6 * SR)), 250) * np.sin(np.pi * np.linspace(0, 1, int(1.6 * SR))) * 1.2, tc + 0.3)
    place(x, pad([note(45), note(52), note(56)], 3, 0.25, att=0.5, rel=1.5), tc + 0.4)
    for i in range(30):
        n = int(0.05 * SR); place(x, bp(rng.standard_normal(n), 500, 3000) * env_ad(n, 0.002, 0.02), 4.9 + rng.uniform(0, 1.2), rng.uniform(0.2, 0.6))
    return finish('petrificus', x, mix=0.25)

def bombarda(tc=1.25):
    x = buf(6.5)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)
    place(x, sweep(0.5, 300, 1600, 0.25, 'saw') * np.linspace(0, 1, int(0.5 * SR)), tc - 0.5)
    place(x, whoosh(0.45, 800, 300, 0.6), tc)                  # proyectil
    b = tc + 0.45; n = int(2.5 * SR)
    place(x, lp(rng.standard_normal(n), 700, 3) * env_ad(n, 0.003, 0.5) * 4, b)
    place(x, sweep(1.4, 70, 28, 1.2) * env_ad(int(1.4 * SR), 0.003, 0.5), b)
    place(x, hp(rng.standard_normal(int(0.15 * SR)), 1000) * env_ad(int(0.15 * SR), 0.001, 0.03) * 1.5, b)
    place(x, crackle(2.0, 40, 0.5), b + 0.2)
    for i in range(18): place(x, bp(rng.standard_normal(int(0.05 * SR)), 1500, 5000) * env_ad(int(0.05 * SR), 0.001, 0.02), b + 0.8 + rng.uniform(0, 1.0), 0.3)  # escombros
    return finish('bombarda', x, mix=0.3)

def serpensortia(tc=1.3):
    x = buf(8.0)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)
    place(x, whoosh(0.4, 2500, 400, 0.7), tc)
    place(x, lp(rng.standard_normal(int(0.3 * SR)), 300) * env_ad(int(0.3 * SR), 0.002, 0.06) * 2, tc + 0.6)  # cae al suelo
    n = int(3.0 * SR); sl = bp(rng.standard_normal(n), 1500, 6000) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 1.3 * T(3.0)))) * np.minimum(1, T(3.0) / 0.3) * 0.35
    place(x, sl, tc + 0.6)                                       # se arrastra
    n = int(1.6 * SR); hiss = hp(rng.standard_normal(n), 4000) * env_ad(n, 0.15, 0.6) * 0.9
    place(x, hiss, tc + 4.0)
    place(x, pad([note(50), note(53), note(57)], 3.5, 0.25, att=0.8, rel=1.5), tc)
    return finish('serpensortia', x, mix=0.25)

def riddikulus(tc=1.2):
    x = buf(6.0)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)
    place(x, lp(rng.standard_normal(int(0.08 * SR)), 2500) * env_ad(int(0.08 * SR), 0.001, 0.02) * 3, tc)        # pop
    t = T(0.6); boing = np.sin(2 * np.pi * np.cumsum(220 + 160 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 4)) / SR) * np.exp(-t * 4)
    place(x, boing, tc + 0.05, 0.6)
    t = T(0.7); f = np.where(t < 0.5, 520 + 180 * t, 610); horn = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3; place(x, lp(horn, 2500) * np.minimum(1, t / 0.02) * np.minimum(1, (0.7 - t) / 0.08), tc + 0.25)
    for i, m in enumerate([72, 76, 79, 84, 79, 84]): place(x, bell(note(m), 0.8, 0.45, 0.8), tc + 0.3 + i * 0.11)
    place(x, shimmer(2.5, 50, 2000, 8000, 0.15), tc + 0.2)
    return finish('riddikulus', x)

def avada(tc=1.32):
    x = buf(6.5)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)
    place(x, sweep(0.6, 80, 600, 0.3, 'saw') * np.linspace(0, 1, int(0.6 * SR)) ** 2, tc - 0.6)
    place(x, hp(rng.standard_normal(int(0.4 * SR)), 600) * env_ad(int(0.4 * SR), 0.001, 0.08) * 2.5, tc)        # trueno
    n = int(3.0 * SR); place(x, lp(rng.standard_normal(n), 300, 3) * env_ad(n, 0.01, 0.9) * 3, tc + 0.05)       # retumbe
    t = T(1.5); siz = hp(rng.standard_normal(len(t)), 2500) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 23 * t))) * np.exp(-t / 0.5) * 0.4; place(x, siz, tc)
    place(x, pad([note(40), note(47), note(51)], 3.2, 0.4, vib=3, att=0.05, rel=2.2), tc)
    return finish('avada', x, mix=0.35)


def tremolo_str(freqs, d, g=0.3, rate=7):
    t = T(d); s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.003, 0.004):
            ph = 2 * np.pi * f * (1 + det) * t; s += sum(np.sin(ph * h) / h for h in range(1, 6))
    return lp(s, 2500) * (0.6 + 0.4 * np.sin(2 * np.pi * rate * t)) * g / len(freqs)

def hum(f0, d, g=0.3):
    t = T(d); ph = 2 * np.pi * np.cumsum(f0 * (1 + 0.03 * np.sin(2 * np.pi * 0.8 * t))) / SR
    src = sum(np.sin(ph * h) / h for h in range(1, 14))
    v = bp(src, 300, 900) * 1.2 + bp(src, 1100, 1700) * 0.6
    return v * np.minimum(1, t / 0.08) * np.minimum(1, (d - t) / 0.2) * g

def sombrero():
    x = buf(10.5)
    place(x, whoosh(1.1, 2500, 300, 0.6), 0.25)
    place(x, lp(rng.standard_normal(int(0.4 * SR)), 300) * env_ad(int(0.4 * SR), 0.003, 0.1) * 3, 1.35)  # aterriza
    for i, m in enumerate([72, 79]): place(x, bell(note(m), 1.2, 0.3), 1.36 + i * 0.05)
    for k, (t0, f0, d) in enumerate([(1.8, 110, 0.7), (2.7, 98, 0.9), (3.8, 123, 0.6), (4.5, 104, 0.5)]): place(x, hum(f0, d, 0.6), t0)  # "hmm..."
    place(x, tremolo_str([note(50), note(57), note(62)], 3.6, 0.35, 6), 1.7)
    t0 = 2.6; gap = 0.22
    while t0 < 5.25: place(x, lp(rng.standard_normal(int(0.08 * SR)), 900) * env_ad(int(0.08 * SR), 0.002, 0.03) * 1.4, t0); gap = max(0.045, gap * 0.9); t0 += gap  # redoble
    rv = 5.35
    place(x, hp(rng.standard_normal(int(0.2 * SR)), 2000) * env_ad(int(0.2 * SR), 0.001, 0.05), rv, 0.8)
    place(x, sweep(0.6, 70, 40, 0.9) * env_ad(int(0.6 * SR), 0.004, 0.3), rv)
    for i, m in enumerate([62, 66, 69, 74, 78, 81, 86]): place(x, bell(note(m), 3, 0.5), rv + i * 0.04)
    place(x, pad([note(50), note(57), note(62), note(66), note(69)], 4, 0.6, att=0.05, rel=2.2), rv)
    place(x, shimmer(3.5, 80, 3000, 10000, 0.15), rv)
    return finish('alerta_sombrero', x)

def subcine():
    x = buf(11)
    place(x, pad([note(38), note(45)], 3.6, 0.45, vib=2, att=1.5, rel=0.4), 0)
    place(x, whoosh(2.0, 400, 2500, 0.5, q=0.4), 0.4)
    for i in range(10): place(x, bell(note(rng.choice([74, 77, 81, 86, 89])), 0.6, 0.25, 0.6), 0.5 + i * 0.19)
    place(x, sweep(0.4, 200, 1600, 0.3, 'saw') * np.linspace(0, 1, int(0.4 * SR)), 1.9)
    place(x, hp(rng.standard_normal(int(0.2 * SR)), 1500) * env_ad(int(0.2 * SR), 0.001, 0.05), 2.3, 0.8)
    for i, m in enumerate([69, 76, 81]): place(x, bell(note(m), 2, 0.4), 2.3 + i * 0.04)
    n = int(1.4 * SR); place(x, lp(rng.standard_normal(n), 220) * np.linspace(0, 1, n) ** 2 * 2.2, 2.2)  # retumbe de la serpiente
    n = int(1.2 * SR); place(x, hp(rng.standard_normal(n), 3500) * env_ad(n, 0.2, 0.4) * 0.8, 3.3)  # siseo
    rv = 3.5
    place(x, sweep(0.9, 65, 32, 1.0) * env_ad(int(0.9 * SR), 0.004, 0.4), rv)
    for i, m in enumerate([55, 62, 67, 71, 74, 79, 83, 86]): place(x, bell(note(m), 3.2, 0.5), rv + i * 0.045)
    place(x, pad([note(43), note(50), note(55), note(59), note(62)], 5.5, 0.6, att=0.05, rel=2.5), rv)
    place(x, shimmer(4.5, 90, 3000, 11000, 0.15), rv + 0.05)
    return finish('alerta_sub_cine', x)

def raidcine():
    x = buf(14.5)
    n = int(7.5 * SR); wind = whoosh(7.5, 300, 700, 0.5, q=0.9) + whoosh(7.5, 900, 400, 0.3, q=0.7); place(x, wind, 0)
    place(x, pad([note(37), note(38), note(44)], 7, 0.5, vib=1.5, att=1.2, rel=1.5), 0.2)  # disonante
    for i in range(40): nn = int(0.04 * SR); place(x, bp(rng.standard_normal(nn), 2500, 8000) * env_ad(nn, 0.001, 0.012), 0.3 + rng.uniform(0, 2.2), rng.uniform(0.2, 0.6))  # hielo
    for t0 in (1.6, 3.1, 4.6):  # respiración ronca
        nn = int(1.1 * SR); br = bp(rng.standard_normal(nn), 200, 1200) * np.sin(np.pi * np.linspace(0, 1, nn)) ** 2 * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 26 * T(1.1))))
        place(x, br, t0, 0.55)
    for t0 in np.arange(2.0, 6.0, 0.8): place(x, sweep(0.18, 60, 40, 0.9) * env_ad(int(0.18 * SR), 0.004, 0.06), t0); place(x, sweep(0.15, 55, 38, 0.6) * env_ad(int(0.15 * SR), 0.004, 0.05), t0 + 0.22)  # latido
    place(x, whoosh(0.8, 500, 5000, 0.5), 5.2)
    c = 6.1
    place(x, hp(rng.standard_normal(int(0.25 * SR)), 1500) * env_ad(int(0.25 * SR), 0.001, 0.06), c, 0.9)
    for i, m in enumerate([62, 69, 74, 78, 81, 86]): place(x, bell(note(m), 3.5, 0.55, 0.8), c + i * 0.05)
    place(x, pad([note(50), note(57), note(62), note(66), note(69)], 6.5, 0.65, vib=5, att=0.3, rel=2.5), c)
    place(x, shimmer(6, 110, 3000, 11000, 0.15), c)
    per = 2 * np.pi / 8.5; t0 = c + 0.4
    while t0 < c + 5.2:
        for off in (0, 0.07, 0.3, 0.37): th = lp(rng.standard_normal(int(0.12 * SR)), 260) * env_ad(int(0.12 * SR), 0.003, 0.03) * 1.6; place(x, th, t0 + off, 0.5)
        t0 += per
    place(x, whoosh(1.5, 3000, 200, 0.5), 7.0)  # huyen
    return finish('alerta_raid_cine', x, mix=0.35)

def tipcine():
    x = buf(8.5)
    place(x, whoosh(1.2, 300, 2500, 0.45), 0.4)
    for i, m in enumerate([76, 79, 83]): place(x, bell(note(m), 1.5, 0.3), 0.6 + i * 0.25)
    b = 1.6; place(x, hp(rng.standard_normal(int(0.1 * SR)), 2000) * env_ad(int(0.1 * SR), 0.001, 0.03), b, 0.7)
    for i in range(26): place(x, bell(rng.uniform(2600, 4600), 0.5, 0.5, 1.4), b + 0.05 + i * 0.045 + rng.uniform(0, 0.03))
    for i in range(14): place(x, bell(rng.uniform(2200, 3800), 0.35, 0.35, 1.4), b + 0.8 + rng.uniform(0, 1.0))  # caen
    for i, m in enumerate([72, 76, 79, 84, 88]): place(x, bell(note(m), 2.6, 0.45), b + 0.1 + i * 0.06)
    place(x, pad([note(60), note(64), note(67), note(72)], 3.5, 0.45, att=0.05, rel=2), b)
    return finish('alerta_tip_cine', x)

def bitscine():
    x = buf(8)
    place(x, whoosh(1.2, 400, 3000, 0.45), 0.4)
    place(x, pad([note(63), note(70)], 1.4, 0.3, att=0.9, rel=0.2), 0.3)
    b = 1.6
    for i in range(16): place(x, bell(note(84 + [0, 3, 7, 10, 12, 15][i % 6] + 12 * (i // 6)), 1.4, 0.45, 0.4), b + i * 0.04)
    place(x, sweep(0.5, 90, 45, 0.6) * env_ad(int(0.5 * SR), 0.004, 0.2), b)
    place(x, pad([note(63), note(67), note(70), note(75)], 3.5, 0.45, att=0.05, rel=2), b)
    place(x, shimmer(3, 80, 4000, 11000, 0.16, rise=True), b)
    return finish('alerta_bits_cine', x)


def subhechizo():
    x = buf(10.5)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.3)
    place(x, sweep(0.8, 120, 900, 0.3, 'saw') * np.linspace(0, 1, int(0.8 * SR)) ** 2, 0.9)   # carga
    for i in range(8): nn = int(0.05 * SR); place(x, hp(rng.standard_normal(nn), 3000) * env_ad(nn, 0.001, 0.015), 1.0 + rng.uniform(0, 0.7), 0.5)  # arcos
    c = 1.7
    place(x, hp(rng.standard_normal(int(0.25 * SR)), 1200) * env_ad(int(0.25 * SR), 0.001, 0.06) * 1.4, c)
    place(x, sweep(0.7, 80, 38, 1.0) * env_ad(int(0.7 * SR), 0.004, 0.3), c)
    d = 1.5; t = T(d); beam = (hp(rng.standard_normal(len(t)), 1800) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 31 * t))) * 0.35 + np.sin(2 * np.pi * np.cumsum(330 + 220 * t / d) / SR) * 0.25) * np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.25)
    place(x, beam, c)                                   # el rayo escribiendo
    for i in range(12): place(x, bell(note(rng.choice([79, 83, 86, 91, 95])), 0.6, 0.3, 0.6), c + 0.08 + i * 0.12)
    r = c + 1.5
    for i, m in enumerate([55, 62, 67, 71, 74, 79, 83, 86]): place(x, bell(note(m), 3.2, 0.5), r + i * 0.04)
    place(x, pad([note(43), note(50), note(55), note(59), note(62)], 5.0, 0.6, att=0.05, rel=2.5), r)
    place(x, shimmer(4, 90, 3000, 11000, 0.15), r)
    place(x, shimmer(1.2, 40, 4000, 12000, 0.14, rise=True), 9.0)   # se deshace en chispas
    return finish('alerta_sub_hechizo', x)


def brass(freqs, d, g=0.3):
    t = T(d); s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.004, 0.003):
            ph = 2 * np.pi * f * (1 + det) * t + 0.002 * f * np.sin(2 * np.pi * 5 * t)
            s += sum(np.sin(ph * h) * (1 / h) ** 0.8 for h in range(1, 10))
    e = np.minimum(1, t / 0.06) * np.minimum(1, (d - t) / 0.3)
    return lp(s, 1800 + 0 * t[0]) * e * g / len(freqs)

def raidescobas():
    x = buf(11.5)
    place(x, whoosh(5, 300, 600, 0.35, q=0.9), 0.3)                       # viento
    for i in range(7):                                                   # pasadas de escobas
        t0 = 0.9 + i * 0.35 + rng.uniform(0, 0.15); place(x, whoosh(1.4, 400, 2200, 0.55, q=0.35), t0); place(x, whoosh(1.0, 2200, 500, 0.45, q=0.35), t0 + 1.1)
    f0 = 1.6                                                             # fanfarria
    for (dt, notes, d) in [(0, [note(55), note(62)], 0.35), (0.38, [note(55), note(62)], 0.18), (0.6, [note(60), note(67)], 0.5), (1.15, [note(62), note(69), note(74)], 1.5)]:
        place(x, brass(notes, d, 0.5), f0 + dt)
    place(x, sweep(0.8, 70, 35, 0.8) * env_ad(int(0.8 * SR), 0.004, 0.35), f0 + 1.15)
    for ft in (5.9, 6.5, 7.1, 7.7):                                      # fuegos artificiales
        place(x, sweep(0.6, 600, 2400, 0.12) * np.linspace(0, 1, int(0.6 * SR)), ft - 0.6)
        place(x, lp(rng.standard_normal(int(0.5 * SR)), 900) * env_ad(int(0.5 * SR), 0.002, 0.12) * 3, ft)
        place(x, crackle(1.6, 90, 0.6), ft + 0.25)
    place(x, pad([note(50), note(57), note(62), note(66), note(69)], 4.5, 0.5, att=0.1, rel=2), 5.9)
    place(x, shimmer(4, 80, 3000, 10000, 0.13), 5.9)
    return finish('alerta_raid_escobas', x, mix=0.3)

if __name__ == '__main__':
    import sys
    sel = sys.argv[1:] or ['lumos','nox','leviosa','incendio','expelliarmus','patronus','follow','sub','tip','bits','raid','protego','accio','petrificus','bombarda','serpensortia','riddikulus','avada']
    for n in sel: globals()[n]()
