# A bad signal for the pictures made of characters: small interference all the time and real tears now and then.
import math, random, time
import numpy as np


class Bad:
    bad = 0
    tear = None
    next = 5.0
    hard = False  # bad: 0 is a clean picture, 1 a bad signal, 2 almost no signal

    def press(s, c):
        if c in 'gп':
            s.next = 0.0
            s.hard = True


class Tear:
    """What a console does when it is resized: the old lines are laid out again for a wrong width. Here it is done on purpose, to a frozen frame."""

    def __init__(s, ch, c, hard):
        s.ch, s.c, s.t0, s.long, s.mark, s.now = (
            ch,
            c,
            time.perf_counter(),
            random.uniform(1.0, 1.9) if hard else random.uniform(0.3, 0.7),
            -1,
            None,
        )
        s.way = random.choice((-1, 1))
        s.lean = random.uniform(6, 16) if hard else random.uniform(2, 6)

    def frame(s):
        """the torn picture, or None when everything is back in place"""
        k = (time.perf_counter() - s.t0) / s.long
        if k >= 1:
            return None
        n = int(k * s.long / 0.10)
        if n == s.mark:
            return s.now
        s.mark = n
        H, W = s.ch.shape
        f = math.sin(min(1, k * 1.5 + 0.12) * math.pi / 2) if k < 0.6 else (1 - k) / 0.4
        wrong = int(round(s.way * s.lean * f * random.uniform(0.5, 1)))
        y, x = np.mgrid[0:H, 0:W]
        at = y * (W + wrong) + x - wrong * (H // 2)
        torn = np.zeros(H, bool)
        for _ in range(random.randint(2, 5)):
            a = random.randrange(H)
            torn[a : a + random.randint(2, max(3, int(H * 0.3 * (0.3 + f))))] = True
        plain = (
            y * W
            + x
            + (np.repeat([random.randint(-9, 9) for _ in range(H // 3 + 1)], 3)[:H] * f).astype(int)[:, None]
        )
        at = np.where(torn[:, None], at, np.where(f > 0.35, plain, y * W + x)) % (H * W)
        late = (at + int(random.uniform(-7, 7) * f)) % (H * W)
        s.now = s.ch.reshape(-1)[at], s.c.reshape(-1, 3)[late]
        return s.now


def hum(f, ch, c):
    """a bad signal, all the time: lines twitch, a band crawls down the wall, single characters are read wrong"""
    H, W = ch.shape
    r = random.Random(int(f.t / 0.11))
    g = np.random.default_rng(int(f.t / 0.11))
    p = min(1.6, (0.5 + 0.5 * math.sin(f.t * 0.9) * math.sin(f.t * 0.37 + 1)) * f.bad + 0.5 * (f.bad - 1))
    rows = np.zeros(H, int)
    for _ in range(2 + int(p * 7)):
        a = r.randrange(H)
        rows[a : a + r.choice((1, 1, 1, 2, 3))] = r.choice((-1, 1)) * r.choice((1, 1, 2, 3, 3 + int(p * 9)))
    b = int(f.t * 7) % (H + 14) - 4
    band = np.arange(max(0, b), max(0, min(H, b + 4)))
    rows[band] += r.choice((-2, -1, 1, 2))
    y = np.flatnonzero(rows)
    x = (np.arange(W) + rows[y, None]) % W
    ch[y] = ch[y[:, None], x]
    c[y] = c[y[:, None], (x + r.choice((-2, 0, 2))) % W]
    c[band] = np.minimum(255, c[band] * 1.3 + (ch[band] != ' ')[..., None] * 10).astype(int)
    k = int(W * H * (0.001 + 0.003 * p))
    yy, xx = g.integers(0, H, k), g.integers(0, W, k)
    ch[yy, xx] = np.array(list('01#%/\\|=+:?x'))[g.integers(0, 12, k)]
    c[yy, xx] = np.maximum(c[yy, xx], g.integers(36, 110, k)[:, None])


def through(f, rows, w, clean):
    """the picture as it arrives; clean() draws it, but while it is torn the frame stands still"""
    if f.tear:
        q = f.tear.frame() if f.tear.ch.shape == (rows, w) else None
        if q:
            ch, c = q[0].copy(), q[1]
            ch[-1, -1] = ' '
            return ch, c
        f.tear = None
        f.next = f.t + (random.uniform(3, 11) if f.bad < 2 else random.uniform(0.6, 3.5)) if f.bad else 1e9
    ch, c = clean()
    if f.bad and f.next > f.t + 12:
        f.next = f.t + random.uniform(1, 4)
    if f.next <= (f.t if f.bad else 0) and f.t > 1:
        f.tear = Tear(ch.copy(), np.maximum(c, 30), f.hard or random.random() < 0.25 + 0.2 * f.bad)
        f.hard = False
    if f.bad:
        hum(f, ch, c)
    ch[-1, -1] = ' '
    return ch, c
