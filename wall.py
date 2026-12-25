# A dark wall drawn with characters. Its lines flow round something, like the grain of wood round a knot, and the knots are eyes.
# The mouse is a candle: it lights the pattern, everybody looks at it, but whoever is too close to the light shuts his eyes.
import math, random
import numpy as np
import eye
from eye import ss, FIB
import glyphs
import noise

PAINT = [
    ((28, 46, 96), (30, 104, 116), (92, 52, 128)),
    ((84, 24, 40), (120, 62, 30), (60, 26, 84)),
    ((22, 74, 58), (54, 96, 44), (24, 60, 96)),
]
IRIS = [(255, 176, 56), (120, 226, 170), (128, 196, 255), (214, 140, 255), (255, 112, 84), (232, 226, 160)]
RAY = np.array(['-', '\\', '|', '/'])
GOLD = np.array([255, 178, 84], 'f4')


class Eye:
    def __init__(s, x, y, k, born, big=0):
        s.x, s.y, s.k, s.big = x, y, k, big
        s.op = 0.0
        s.gx = s.gy = 0.0
        s.born = born
        s.blink = random.uniform(2, 9)
        s.shy = 0.0
        s.col = np.array(random.choice(IRIS), 'f4')
        s.slit = random.random() < 0.35
        s.tilt = random.uniform(-0.22, 0.22) * (not big)
        s.lag = random.uniform(5, 14)
        s.dil = 0.4


class Wall(noise.Bad):
    def __init__(s):
        s.n = 1
        s.col = 0
        s.t = 0.0
        s.size = None
        s.mouse = (-99, -99)
        s.idle = 0.0
        s.last = None
        s.eyes = []
        s.made = 1
        s.quiet = 0.0

    def layout(s, w, h):
        if (w, h) != s.size or s.n != s.made:
            s.size = (w, h)
            s.made = s.n
            s.build(w, h)
        return [(0, 0), (w, h)], 1

    def build(s, w, h):
        s.t = 0.0
        s.idle = 0.0
        s.eyes = []
        m = min(w, h * 1.5)
        sizes = [m * 0.19, m * 0.155, m * 0.13] + [m * 0.10] * 4 + [m * 0.075] * 6 + [m * 0.055] * 8
        for k in sizes:
            for _ in range(60):
                x, y = random.uniform(k * 1.15, w - k * 1.15), random.uniform(k * 0.75, h - k * 0.75)
                if all(math.hypot((x - e.x) / 1.15, (y - e.y) * 1.25) > (k + e.k) * 1.12 for e in s.eyes):
                    s.eyes.append(Eye(x, y, max(3.6, k), 1.2 + len(s.eyes) * 0.45 + random.uniform(0, 0.5)))
                    break
        s.small = len(s.eyes)
        g = Eye(w / 2, h / 2, min(w * 0.44, h * 0.74), 0, 1)
        g.col = np.array(IRIS[random.randrange(3)], 'f4')
        g.slit = False
        s.eyes.append(g)
        yy, xx = np.mgrid[0 : h // 2, 0:w].astype('f4')
        s.X, s.Y = xx + 0.5, yy * 2 + 1
        s.noise = np.random.default_rng(random.randrange(9999)).random(xx.shape)
        # the grain: a soft minimum of the distances to all the eyes, bent a little by slow waves
        q = 0
        for e in s.eyes[:-1]:
            d = np.hypot((s.X - e.x) / 1.25, (s.Y - e.y) * 1.15) / e.k
            q = q + np.exp(-d * 2.6)
        s.phi = (
            -np.log(q + 1e-9) / 2.6
            + 0.10 * np.sin(s.X * 0.11 + s.Y * 0.05)
            + 0.08 * np.sin(s.Y * 0.17 - s.X * 0.04)
        )
        gy, gx = np.gradient(s.phi)
        s.ray = RAY[((np.degrees(np.arctan2(gy / 2, gx)) + 90 + 22.5) % 180 // 45).astype(int)]

    def step(s, dt, mouse, centers, scale):
        s.t += dt
        (x0, y0), (x1, y1) = centers
        w, h = s.size
        m = ((mouse[0] - x0) / max(1, x1 - x0) * w, (mouse[1] - y0) / max(1, y1 - y0) * h)
        if s.last is None or math.hypot(mouse[0] - s.last[0], mouse[1] - s.last[1]) > 2:
            s.idle = 0.0
        else:
            s.idle += dt
        s.last = mouse
        k = 1 - math.exp(-dt * 12)
        s.mouse = (
            m
            if s.mouse[0] < -90
            else (s.mouse[0] + (m[0] - s.mouse[0]) * k, s.mouse[1] + (m[1] - s.mouse[1]) * k)
        )
        s.quiet += ((1.0 if s.idle > 24 else 0.0) - s.quiet) * (
            1 - math.exp(-dt * (0.8 if s.idle > 24 else 5))
        )
        for i, e in enumerate(s.eyes):
            dx, dy = m[0] - e.x, m[1] - e.y
            r = math.hypot(dx, dy)
            q = math.atan(r / (e.k * 1.3)) / 1.5708 * 1.12
            tx, ty = (dx / r * q, dy / r * q) if r > 0.1 else (0, 0)
            if s.idle > 13:
                tx = ty = 0.0  # nobody moves the candle: all of them look at you
            u = 1 - math.exp(-dt * e.lag)
            e.gx += (tx - e.gx) * u
            e.gy += (ty - e.gy) * u
            e.blink -= dt
            if e.blink < -0.2:
                e.blink = random.uniform(2.5, 11)
            if not e.big:
                if math.hypot(dx / 1.3, dy * 1.2) < e.k * 0.95 and s.idle < 13:
                    e.shy = 1.3
                e.shy = max(0, e.shy - dt)
                goal = (
                    0.0
                    if s.t < e.born or e.shy > 0 or s.idle > 20 + (i * 7 % s.small) * 0.22 or e.blink < 0
                    else 1.0
                )
                v = 16 if e.blink < 0 or e.shy > 1.2 else 3.2
            else:
                goal = 1.0 if s.idle > 27 else 0.0
                goal *= not (e.blink < 0 and s.idle > 32)
                v = 1.0 if goal and s.idle < 32 else 14
            e.op += (goal - e.op) * (1 - math.exp(-dt * v))
            e.dil += (
                (0.30 + 0.22 / (1 + (r / e.k / 2) ** 2) if not e.big else 0.42 + 0.05 * math.sin(s.t * 1.3))
                - e.dil
            ) * (1 - math.exp(-dt * 3))

    def picture(s):
        X, Y = s.X, s.Y
        w, h = s.size
        pal = np.array(PAINT[s.col % len(PAINT)], 'f4')
        fade = ss(s.t / 5)
        f = s.phi * 4.2 * max(1, w / 150) - s.t * 0.10
        ln = np.abs(f % 1 - 0.5) * 2
        line = ln > 0.52
        ch = np.where(line, s.ray, np.where((s.noise > 0.93) & (ln < 0.3), '.', ' '))
        a = (0.5 + 0.5 * np.sin(s.phi * 2.2 + X * 0.02))[..., None]
        b = (0.5 + 0.5 * np.sin(s.phi * 1.1 - Y * 0.05 + 2))[..., None]
        col = (pal[0] * (1 - a) + pal[1] * a) * (1 - b * 0.6) + pal[2] * b * 0.6
        mx, my = s.mouse
        fl = 1 + 0.05 * math.sin(s.t * 9) + 0.04 * math.sin(s.t * 23.7)
        d = np.hypot(X - mx, Y - my) / (h * 0.30 * fl)
        can = 1 / (1 + d * d * 2.6) * (1 - 0.75 * s.quiet)
        vig = 1 - 0.55 * ss(np.hypot(X / w - 0.5, Y / h - 0.5) * 1.5 - 0.1)
        base = (0.62 + 0.20 * (ln - 0.5)) * vig * fade * (1 - 0.55 * s.quiet)
        L = col * base[..., None] + GOLD * (can * (0.45 + 0.55 * line))[..., None] * 0.95 * fade
        spark = (s.noise > 0.985) & line
        L[spark] += GOLD * (0.35 + 0.35 * np.sin(s.t * 1.7 + s.noise[spark] * 900))[:, None] * fade
        for e in s.eyes[:-1]:  # the wall sinks into darkness round an open eye, so the eye stands out
            r = e.k * 1.7
            z = np.s_[
                max(0, int((e.y - r) / 2)) : int((e.y + r) / 2) + 2, max(0, int(e.x - r)) : int(e.x + r) + 2
            ]
            q = np.hypot(X[z] - e.x, (Y[z] - e.y - e.tilt * (X[z] - e.x)) / 0.66) / e.k
            L[z] *= (1 - 0.93 * e.op * ss((1.62 - q) / 0.45))[..., None]
        for e in s.eyes:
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
            l[m] = (e.col * 0.16 + 88) * dep[m][:, None]
            ix, iy = e.gx * 0.52, e.gy * 0.22
            ex, ey = (X - ix) / math.cos(e.gx * 0.75), (Y - iy) / math.cos(e.gy * 0.5)
            r = np.hypot(ex, ey) / 0.40
            an = np.degrees(np.arctan2(ey, ex)) % 360
            fb = FIB[an.astype(int) % 360]
            pu = np.hypot(ex / 0.30, ey / 1.05) / 0.40 if e.slit else r
            m = ins & (r < 1)
            g = np.clip(0.42 + 0.75 * np.exp(-(((r - 0.52) / 0.26) ** 2)) + 0.20 * fb, 0.3, 1.25) * 1.2 * own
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
        tone = (e.col * 0.55 + 78) * (0.75 + 0.5 * near[..., None]) * fade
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
    if f.size != (w, h):
        f.layout(w, h)

    def clean():
        ch, L = f.picture()
        ch = ch.copy()
        c = np.clip(L, 0, 255).astype(int) // 12 * 12
        ch[c.max(-1) < 14] = ' '
        return ch, c

    return glyphs.send(*noise.through(f, h // 2, w, clean), old)


if __name__ == '__main__':
    import modes

    modes.run('6')
