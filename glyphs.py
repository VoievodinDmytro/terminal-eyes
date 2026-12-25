# The same eye, but drawn with plain characters. The behaviour comes from eye.py, here is only the drawing.
import numpy as np
import eye
from eye import ss, FIB, VEINS, IRIS

COLS = [tuple(tuple(min(255, int(v * 1.15 + 25)) for v in c) for c in q) for q in IRIS]
LID, LASH, BROW, FOLD, WHITE, SHADE, VEIN, GLINT = (
    (236, 214, 196),
    (190, 164, 150),
    (176, 140, 118),
    (112, 92, 86),
    (150, 150, 158),
    (92, 92, 104),
    (196, 96, 92),
    (255, 255, 255),
)


class Signs(eye.Face):
    TALL = 2.15  # characters are coarse, so the eye is bigger


def one(ch, co, X, Y, k, gx, gy, op, dil, col, side):
    """ch: characters, co: colours, X and Y: coordinates of the cells, k: cells in half an eye"""

    def put(m, c, color):
        ch[m] = c if isinstance(c, str) else c[m]
        co[m] = color if isinstance(color, tuple) else color[m]

    def lines(u):  # the edges of both lids
        u = np.clip(u, -1, 1)
        t = -(0.62 * op - 0.05) * (1 - np.abs(u) ** 2.3) ** 0.8 + 0.10 * u * side + gy * 0.05 * op
        b = 0.42 * min(1, 0.10 + 0.92 * op) * (1 - np.abs(u) ** 2.1) ** 0.9 + 0.10 * u * side
        return np.minimum(t, b), b

    dx, dy = 1 / k, 2 / k
    top, bot = lines(X)
    slope = (lines(X + dx)[0] - lines(X - dx)[0]) / 2 / dy
    sb = (lines(X + dx)[1] - lines(X - dx)[1]) / 2 / dy
    inw = np.abs(X) < 1
    tilt = lambda s: np.where(s < -0.32, '/', np.where(s > 0.32, '\\', '='))
    # white of the eye: dots, thicker in the shadow of the lid and in the corners
    ins = inw & (Y > top) & (Y < bot)
    sh = 0.5 * ss((np.abs(X) - 0.55) / 0.45) + 0.8 * ss(1 - (Y - top) / 0.22)
    put(ins, np.where(sh > 0.55, ':', np.where(sh > 0.25, '.', ' ')), SHADE)
    put(ins & (sh <= 0.25) & ((np.round(X * k) + np.round(Y * k / 2) * 2) % 4 == 0), '.', WHITE)
    for a, q, v, ph in VEINS:
        put(
            ins
            & (np.abs(Y - a * (np.abs(X) - 0.2) - 0.03 * np.sin(X * 14 + ph)) < dy * 0.45)
            & (X * q > 0.62),
            '~',
            VEIN,
        )
    # iris: every character lies along its ray
    ix, iy = gx * 0.50, gy * 0.24 + 0.01
    ex, ey = (X - ix) / np.cos(gx * 0.75), (Y - iy) / np.cos(gy * 0.5)
    r = np.hypot(ex, ey) / 0.38
    an = np.degrees(np.arctan2(ey, ex)) % 360
    f = FIB[an.astype(int) % 360]
    h = ((an + 22.5) % 180 // 45).astype(int)
    ray = np.array(['-', '\\', '|', '/'])[h]
    a, b = np.array(col[0]), np.array(col[1])
    tone = np.clip(1.15 - r + 0.22 * f, 0, 1)
    c = (a + (b - a) * tone[..., None]).astype(int)
    m = ins & (r < 1)
    put(m, np.where(f > 0.75, '*', np.where(f < -0.8, ':', ray)), c)
    put(m & (r < dil + 0.13), '%', (b * 0.8).astype(int) * np.ones(c.shape, int))
    put(m & (r > 0.84), '#', (a * 0.8).astype(int) * np.ones(c.shape, int))
    put(m & (r < dil), ' ', GLINT)
    put(ins & (np.hypot(X - ix * 0.75 + 0.13, Y - iy * 0.7 + 0.13) < 0.085), '@', GLINT)
    put(ins & (np.hypot(X - ix * 0.85 - 0.12, Y - iy * 0.8 - 0.13) < 0.04), 'o', GLINT)
    # lids, fold, brow
    fold = top - 0.20 - 0.05 * op
    put(
        (np.abs(X) < 0.92) & (np.abs(Y - fold) < dy * 0.5),
        np.where(slope < -0.3, '/', np.where(slope > 0.3, '\\', '-')),
        FOLD,
    )
    bag = bot + 0.17
    put((np.abs(X) < 0.62) & (np.abs(Y - bag) < dy * 0.5) & (np.round(X * k) % 3 > 0), '-', FOLD)
    by = -1.04 - 0.16 * (op - 1) + (0.20 * (X * side - 0.15) ** 2 if side else 0.17 * X**2)
    th = 0.085 * ss((1.05 - np.abs(X)) / 0.75)
    put(
        np.abs(Y - by) < np.maximum(th, 0) * (np.abs(X) < 1.12),
        np.where(
            (np.round(X * k) + np.round(Y * k / 2)) % 3 == 0,
            '\\' if side > 0 else '/',
            '/' if side <= 0 else '\\',
        ),
        BROW,
    )
    put(
        inw & (np.abs(Y - bot) < np.maximum(dy * 0.5, np.abs(sb) * dy * 0.5)),
        np.where(np.abs(sb) < 0.32, '_', tilt(sb)),
        LID,
    )
    put(
        inw & (np.abs(Y - top) < np.maximum(dy * 0.55, np.abs(slope) * dy * 0.6)),
        np.where(np.abs(slope) < 0.32, '=', tilt(slope)),
        LID,
    )
    n = 13
    up = -1 if op > 0.25 else 1  # lashes, one by one; on a closed eye they hang down
    for i in range(n):
        u = -0.90 + 1.80 * i / (n - 1)
        t0 = float(lines(np.array([u]))[0][0])
        d = u * 0.85
        g = '|' if abs(d) < 0.28 else '/' if (d > 0) == (up < 0) else '\\'
        for j in range(1, int(max(2, 0.17 * k / 2)) + 1):
            y = t0 + up * j * dy
            x = u + d * j * dy * 0.62
            q = np.unravel_index(np.argmin((X - x) ** 2 + ((Y - y) / 2) ** 2), X.shape)
            ch[q] = g
            co[q] = LASH


def picture(f, w, h):
    rows = h // 2
    ch = np.full((rows, w), ' ', '<U1')
    co = np.zeros((rows, w, 3), int)
    yy, xx = np.mgrid[0:rows, 0:w].astype('f4')
    c, k = f.layout(w, h)
    for i, (cx, cy) in enumerate(c):
        z = np.s_[:, :] if f.n == 1 else np.s_[:, : w // 2] if i == 0 else np.s_[:, w // 2 :]
        one(
            ch[z],
            co[z],
            (xx[z] + 0.5 - cx) / k,
            (yy[z] * 2 + 1 - cy) / k,
            k,
            f.g[i][0],
            f.g[i][1],
            f.op,
            f.dil,
            COLS[f.col],
            0 if f.n == 1 else (-0.8 if i else 0.8),
        )
    return ch, co


def paint(f, w, h, old):
    ch, co = picture(f, w, h)
    ch[-1, -1] = ' '
    return send(ch, co, old)


def send(ch, co, old):
    """writes only what has changed"""
    key = np.where(ch == ' ', 0, co[..., 0] * 65536 + co[..., 1] * 256 + co[..., 2])
    new = (ch, key)
    d = (
        np.ones(ch.shape, bool)
        if old is None or old[0].shape != ch.shape
        else (ch != old[0]) | (key != old[1])
    )
    o = []
    pc = -1
    for y in np.flatnonzero(d.any(1)):
        px = -9
        for x in np.flatnonzero(d[y]).tolist():
            if x != px + 1:
                o.append('\x1b[%d;%dH' % (y + 1, x + 1))
            v = int(key[y, x])
            if v and v != pc:
                o.append('\x1b[38;2;%d;%d;%dm' % (v >> 16, v >> 8 & 255, v & 255))
                pc = v
            o.append(ch[y, x])
            px = x
    return ''.join(o), new


if __name__ == '__main__':
    import modes

    modes.run('2')
