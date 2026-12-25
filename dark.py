# One eye in the dark, drawn with characters. The mouse is a candle: the eye follows it and shuts when it comes too close.
import math, random
import numpy as np
import eye
from eye import ss, FIB
import glyphs
import noise

IRIS = [(255, 176, 56), (128, 196, 255), (214, 140, 255), (120, 226, 170), (255, 100, 76), (232, 226, 160)]
RAY = np.array(['-', '\\', '|', '/'])
GOLD = np.array([255, 178, 84], 'f4')


class Eye:
    def __init__(s, x, y, k, tilt):
        s.x, s.y, s.k, s.tilt = x, y, k, tilt
        s.big = 0
        s.born = 1.0
        s.op = s.gx = s.gy = 0.0
        s.slit = False
        s.dil = 0.4
        s.col = np.array(IRIS[0], 'f4')


class Dark(noise.Bad):
    def __init__(s):
        s.n = 1
        s.col = 0
        s.t = 0.0
        s.key = None
        s.mouse = None
        s.last = None
        s.idle = 0.0
        s.blink = 5.0
        s.shy = 0.0
        s.eyes = []

    def layout(s, w, h):
        if (w, h, s.n) != s.key:
            s.key = (w, h, s.n)
            s.size = (w, h)
            k = min(w * 0.37, h * 0.62) if s.n == 1 else min(w * 0.19, h * 0.6)
            old = s.eyes
            s.eyes = (
                [Eye(w / 2, h * 0.52, k, 0)]
                if s.n == 1
                else [Eye(w * 0.26, h * 0.52, k, 0.10), Eye(w * 0.74, h * 0.52, k, -0.10)]
            )
            for e in s.eyes:
                e.op = old[0].op if old else 0.0
            yy, xx = np.mgrid[0 : h // 2, 0:w].astype('f4')
            s.X, s.Y = xx + 0.5, yy * 2 + 1
            s.noise = np.random.default_rng(7).random(xx.shape)
        return [(0, 0), (w, h)], 1

    def step(s, dt, mouse, centers, scale):
        s.t += dt
        w, h = s.size
        (x0, y0), (x1, y1) = centers
        mouse = ((mouse[0] - x0) / max(1, x1 - x0) * w, (mouse[1] - y0) / max(1, y1 - y0) * h)
        s.idle = (
            0.0
            if s.last is None or math.hypot(mouse[0] - s.last[0], mouse[1] - s.last[1]) > 0.4
            else s.idle + dt
        )
        s.last = mouse
        u = 1 - math.exp(-dt * 12)
        s.mouse = mouse if s.mouse is None else tuple(a + (b - a) * u for a, b in zip(s.mouse, mouse))
        s.blink -= dt
        s.shy = max(0, s.shy - dt)
        if s.blink < -0.18:
            s.blink = random.uniform(3, 10)
        if s.idle < 13 and any(
            math.hypot((mouse[0] - e.x) / 1.2, (mouse[1] - e.y) * 1.3) < e.k * 0.42 for e in s.eyes
        ):
            s.shy = 0.9
        for e in s.eyes:
            dx, dy = mouse[0] - e.x, mouse[1] - e.y
            r = math.hypot(dx, dy)
            q = math.atan(r / (e.k * 0.9)) / 1.5708 * 1.1
            tx, ty = (dx / r * q, dy / r * q) if r > 0.1 and s.idle < 13 else (0.0, 0.0)
            u = 1 - math.exp(-dt * 11)
            e.gx += (tx - e.gx) * u
            e.gy += (ty - e.gy) * u
            e.slit = s.col % 6 in (0, 4)
            e.col += (np.array(IRIS[s.col % 6], 'f4') - e.col) * (1 - math.exp(-dt * 4))
            goal = (
                0.0
                if s.t < e.born or s.blink < 0 or s.idle > 50
                else 0.16 if s.shy > 0 else 1.0 - 0.35 * ss((s.idle - 32) / 16)
            )
            e.op += (goal - e.op) * (
                1
                - math.exp(-dt * (18 if s.blink < 0 or s.shy > 0.6 else 1.1 if s.idle > 30 or s.t < 5 else 6))
            )
            e.dil += (0.34 + 0.18 / (1 + (r / e.k) ** 2) + 0.02 * math.sin(s.t * 1.3) - e.dil) * (
                1 - math.exp(-dt * 3)
            )

    def picture(s):
        w, h = s.size
        ch = np.full(s.X.shape, ' ', '<U1')
        L = np.zeros(s.X.shape + (3,), 'f4')
        fade = float(ss(s.t / 4))
        mx, my = s.mouse
        fl = 1 + 0.05 * math.sin(s.t * 9) + 0.04 * math.sin(s.t * 23.7)
        can = 1 / (1 + (np.hypot(s.X - mx, s.Y - my) / (h * 0.26 * fl)) ** 2 * 2.4)
        for n, e in enumerate(s.eyes):  # engraved strokes round the lids, they sink into the dark
            X, Y = (s.X - e.x) / e.k, (s.Y - e.y) / e.k
            Y = Y - e.tilt * X
            own = np.ones(X.shape, bool) if s.n == 1 else (s.X < w / 2) == (n == 0)
            hh = 0.66
            q = np.hypot(X, Y / hh)
            an = np.arctan2(Y / hh, X)
            f = (q - 1.10) / 0.115 - s.t * 0.05
            ln = np.abs(f % 1 - 0.5) * 2
            ring = np.floor(f)
            cut = np.sin(an * 7 + ring * 2.4) + 0.6 * np.sin(an * 17 - ring * 1.7)
            t = np.degrees(np.arctan2(Y / hh**2, X)) + 90
            m = own & (q > 1.10) & (ln > 0.42) & (cut > -0.75 + (q - 1.1) * 1.3)
            far = np.exp(-(((q - 1.1) / 0.42) ** 2))
            ch[m] = RAY[((t + 22.5) % 180 // 45).astype(int)][m]
            L[m] = (
                (e.col * 0.20 + np.array([22, 20, 34])) * (far * (0.55 + 0.45 * e.op) * 1.35)[..., None]
                + GOLD * (can * far * 0.85)[..., None]
            )[m] * fade
            s.eye(e, ch, L, fade)
        return ch, L

    def eye(s, e, ch, L, fade):
        if e.big and e.op < 0.02:
            return
        R = e.k * 1.25
        y0, y1 = max(0, int((e.y - R) / 2)), int((e.y + R) / 2) + 2
        x0, x1 = max(0, int(e.x - R)), int(e.x + R) + 2
        z = np.s_[y0:y1, x0:x1]
        c, l = ch[z], L[z]
        X, Y = (s.X[z] - e.x) / e.k, (s.Y[z] - e.y) / e.k
        Y = Y - e.tilt * X
        if not X.size:
            return

        def lid(u):
            u = np.clip(np.abs(u), 0, 1)
            b = (1 - u**2.2) ** 0.85
            return -(0.60 * e.op - 0.03) * b, (0.40 * e.op + 0.03) * b

        dx, dy = 1 / e.k, 2 / e.k
        top, bot = lid(X)
        sl = (lid(X + dx)[0] - lid(X - dx)[0]) / 2 / dy + e.tilt * 0.5
        sb = (lid(X + dx)[1] - lid(X - dx)[1]) / 2 / dy + e.tilt * 0.5
        ins = (np.abs(X) < 1) & (Y > top) & (Y < bot)
        own = 0.35 + 0.65 * fade
        calm = (np.abs(X) < 1.12) & (Y > top - 1.7 * dy) & (Y < bot + 1.3 * dy) & (e.op > 0.15)
        c[calm] = ' '
        if e.op > 0.10:
            c[ins] = ' '
            l[ins] = 0
            dep = np.clip((Y - top) / 0.3, 0, 1) * np.clip((1 - np.abs(X)) / 0.35, 0, 1)
            m = ins & (dep > 0.3)
            c[m] = np.where(dep[m] > 0.85, '.', ':')
            l[m] = (e.col * 0.22 + 34) * dep[m][:, None]
            ix, iy = e.gx * 0.52, e.gy * 0.22
            ex, ey = (X - ix) / math.cos(e.gx * 0.75), (Y - iy) / math.cos(e.gy * 0.5)
            r = np.hypot(ex, ey) / 0.40
            an = np.degrees(np.arctan2(ey, ex)) % 360
            fb = FIB[an.astype(int) % 360]
            pu = np.hypot(ex / 0.30, ey / 1.05) / 0.40 if e.slit else r
            m = ins & (r < 1)
            g = np.clip(0.42 + 0.75 * np.exp(-(((r - 0.52) / 0.26) ** 2)) + 0.20 * fb, 0.15, 1.25) * own
            c[m] = np.where(fb > 0.8, '*', RAY[((an + 22.5) % 180 // 45).astype(int)])[m]
            l[m] = (e.col * g[..., None])[m]
            m = ins & (r > 0.84) & (r < 1)
            c[m] = '#' if e.k > 9 else ':'
            l[m] = e.col * 0.42 * own
            m = ins & (pu < e.dil + (0.12 if e.k > 9 else 0)) & (r < 0.9)
            c[m] = '%'
            l[m] = e.col * 1.0 * own
            m = ins & (pu < e.dil) & (r < 0.9)
            c[m] = ' '
            q = (X - ix * 0.8 + 0.13) ** 2 + ((Y - iy * 0.8 + 0.12)) ** 2
            m = ins & (q < (0.075 if e.k > 9 else 0.11) ** 2)
            m |= ins & (q == q.min())
            c[m] = '@' if e.k > 9 else 'o'
            l[m] = 255
            sh = ins & (Y - top < 0.13) & (r < 1)
            l[sh] *= 0.5
        near = np.clip(1.2 - np.hypot(s.X[z] - s.mouse[0], s.Y[z] - s.mouse[1]) / (s.size[1] * 0.30), 0, 1)
        tone = (e.col * 0.42 + 46) * (0.75 + 0.5 * near[..., None]) * fade
        tl = lambda q, flat: np.where(q < -0.30, '/', np.where(q > 0.30, '\\', flat))
        if s.t < e.born - 0.8 and not e.big:
            return
        m = (
            (np.abs(X) < 1.02)
            & (np.abs(Y - bot) < np.maximum(dy * 0.5, np.abs(sb) * dy * 0.5))
            & (e.op > 0.12)
        )
        c[m] = tl(sb, '_')[m]
        l[m] = tone[m] * 0.8
        m = (np.abs(X) < 1.02) & (np.abs(Y - top) < np.maximum(dy * 0.52, np.abs(sl) * dy * 0.55))
        c[m] = tl(sl, '=')[m]
        l[m] = tone[m] * (1.15 if e.op > 0.2 else 0.8)
        if e.k > 9:  # a fold over the lid, and rays instead of lashes
            m = (np.abs(X) < 0.9) & (np.abs(Y - top + 0.17 + 0.05 * e.op) < dy * 0.5)
            c[m] = tl(sl, '-')[m]
            l[m] = tone[m] * 0.55


def draw(f, w, h, old):
    f.layout(w, h)

    def clean():
        ch, L = f.picture()
        c = np.clip(L, 0, 255).astype(int) // 8 * 8
        ch[c.max(-1) < 14] = ' '
        return ch, c

    return glyphs.send(*noise.through(f, h // 2, w, clean), old)


if __name__ == '__main__':
    import modes

    modes.run('3')
