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
    x = buf(8.5)
    place(x, whoosh(0.8, 300, 1500, 0.35), 0.05)
    place(x, whoosh(0.8, 500, 2500, 0.45), 0.95)    # círculo
    place(x, whoosh(0.6, 1200, 9000, 0.7), tc - 0.3)
    for i, m in enumerate([74, 81, 86, 90, 93]): place(x, bell(note(m), 3, 0.5, 0.8), tc + i * 0.05)
    place(x, pad([note(50), note(57), note(62), note(66), note(69)], 5.8, 0.6, vib=5.5, att=0.5, rel=2.5), tc)
    place(x, shimmer(5.5, 90, 3000, 11000, 0.14), tc)
    place(x, whoosh(4.5, 300, 900, 0.25, q=0.8), tc + 0.3)   # aire del vuelo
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

for f in [lumos, nox, leviosa, incendio, expelliarmus, patronus, follow, sub, tip, bits, raid]: f()
