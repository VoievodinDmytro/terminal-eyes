# An eye in the terminal that follows the mouse, also outside of the window.
# This file draws the coloured eye and keeps the main loop; the looks and the keys are in modes.py.
import ctypes, math, os, random, sys, time
from ctypes import wintypes
import numpy as np

IRIS = [
    ((44, 98, 120), (128, 190, 190)),
    ((62, 84, 34), (170, 170, 84)),
    ((70, 38, 18), (176, 112, 50)),
    ((66, 72, 84), (168, 178, 190)),
    ((92, 40, 110), (206, 140, 210)),
]
ss = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))


def mix(a, b, k):
    k = k.astype('f4')[..., None]
    return a + (np.asarray(b, 'f4') - a) * k


_r = np.random.default_rng(4)
FIB = np.convolve(np.tile(_r.normal(0, 1, 360), 3), np.ones(3) / 1.7, 'same')[360:720]
VEINS = [(_r.uniform(-0.5, 0.5), q, _r.uniform(0.5, 1), _r.uniform(0, 6)) for q in (-1, -1, -1, 1, 1, 1)]


def ball_of(X, Y, gx, gy, dil, col, top, sk, inside):
    ball = np.clip(1 - (X / 1.12) ** 2 - (Y / 0.95) ** 2, 0, 1) ** 0.5
    wh = np.array([236, 230, 222], 'f4') * (0.62 + 0.40 * ball)[..., None]
    wh = mix(wh, (214, 128, 118), 0.55 * ss((np.abs(X) - 0.74) / 0.25))
    for a, q, k, ph in VEINS:
        yv = a * (np.abs(X) - 0.2) + 0.03 * np.sin(X * 14 + ph)
        wh = mix(wh, (200, 92, 88), 0.38 * k * np.exp(-(((Y - yv) / 0.012) ** 2)) * ss((X * q - 0.5) / 0.4))
    ix, iy = gx * 0.50, gy * 0.24 + 0.01
    fx, fy = math.cos(gx * 0.75), math.cos(gy * 0.5)
    ex, ey = (X - ix) / fx, (Y - iy) / fy
    r = np.hypot(ex, ey) / 0.37
    an = np.degrees(np.arctan2(ey, ex)) % 360
    f = FIB[an.astype(int) % 360]
    a, b = np.array(col[0], 'f4'), np.array(col[1], 'f4')
    ir = a + (b - a) * ss(1.25 - r + 0.16 * f * (r > 0.3))[..., None]
    ir = ir * (1 + 0.10 * f)[..., None]
    ir = mix(ir, a * 0.35, ss((r - 0.84) / 0.15))
    ir = mix(ir, (6, 6, 10), ss((dil - r) / 0.07))
    ir = ir * (1.12 + 0.35 * np.clip(ey / 0.37, -1, 1))[..., None]
    wh = mix(wh, wh * 0.62, ss((1.13 - r) / 0.13))
    wh = np.where((r < 1.06)[..., None], mix(ir, wh, ss((r - 0.96) / 0.08)), wh)
    wh = mix(wh, (30, 18, 22), 0.62 * ss(1 - (Y - top) / 0.19))
    hl = ss((0.105 - np.hypot(X - ix * 0.72 + 0.13, (Y - iy * 0.7 + 0.14))) / 0.03)
    wh = mix(wh, (255, 255, 255), 0.95 * hl)
    wh = mix(
        wh, (220, 236, 246), 0.45 * ss((0.05 - np.hypot(X - ix * 0.8 - 0.14, Y - iy * 0.8 - 0.13)) / 0.03)
    )
    return mix(sk, wh, inside)


def eye(X, Y, img, gx, gy, op, dil, col, side=1):
    """X, Y: coordinates where the eye is about -1..1 wide; gx, gy: gaze -1..1; op: how open, 0..1.25; dil: pupil"""
    u = np.clip(X, -1, 1)
    top = -(0.60 * op - 0.05) * (1 - np.abs(u) ** 2.3) ** 0.8 + 0.10 * u * side - gy * -0.05 * op
    bot = (0.40 * min(1, 0.10 + 0.92 * op)) * (1 - np.abs(u) ** 2.1) ** 0.9 + 0.10 * u * side
    top = np.minimum(top, bot)
    w = 0.022
    inside = ss((Y - top) / w) * ss((bot - Y) / w) * ss((1 - np.abs(X)) / w)
    # skin: a hollow round the eye, a fold over it, a brow
    d = np.hypot(X, Y * 1.25)
    sk = mix(img, (206, 150, 120), ss((1.75 - d) / 0.5))
    fold = top - 0.17 - 0.05 * op
    sk = mix(sk, (150, 92, 76), 0.55 * np.exp(-(((Y - fold) / 0.045) ** 2)) * ss((1.05 - np.abs(X)) / 0.3))
    sk = mix(sk, (164, 106, 88), 0.5 * np.exp(-(((d - 1.05) / 0.22) ** 2)))
    sk = mix(
        sk, (232, 184, 152), 0.5 * np.exp(-(((Y - bot - 0.12) / 0.06) ** 2)) * ss((0.9 - np.abs(X)) / 0.4)
    )
    br = -0.98 - 0.16 * (op - 1) + 0.20 * (X * side - 0.15) ** 2
    th = 0.085 * ss((1.12 - np.abs(X)) / 0.5)
    hair = 0.75 + 0.25 * np.sin(X * 70 + Y * 38)
    sk = mix(sk, (66, 42, 34), ss((th - np.abs(Y - br)) / 0.05) * hair)
    # the ball: only the part of the picture where it can be seen
    out = sk.copy()
    ys = np.flatnonzero(np.abs(Y[:, 0] + 0.13) < 0.74)
    xs = np.flatnonzero(np.abs(X[0]) < 1.03)
    if len(ys) and len(xs):
        z = np.s_[ys[0] : ys[-1] + 1, xs[0] : xs[-1] + 1]
        out[z] = ball_of(X[z], Y[z], gx, gy, dil, col, top[z], sk[z], inside[z])
    edge = np.abs(X) < 1.0
    out = mix(out, (40, 22, 24), 0.9 * ss((0.040 - np.abs(Y - top)) / 0.03) * edge)
    out = mix(out, (140, 78, 70), 0.6 * ss((0.022 - np.abs(Y - bot)) / 0.02) * edge)
    up = -1 if op > 0.25 else 1
    root = X / 1.25  # lashes; on a closed eye they lie downwards
    out = mix(
        out,
        (34, 20, 22),
        0.85
        * ss((np.sin((X + (Y - top) * root * 1.4) * 46) - 0.15) / 0.5)
        * ss((up * (Y - top)) / 0.02)
        * ss((0.15 - 0.05 * np.abs(X) - np.abs(Y - top)) / 0.05)
        * edge,
    )
    return out


class Face:
    """Where it looks, how wide it is open; everything here is behaviour, not drawing"""

    TALL = 2.5

    def __init__(s, n=1):
        s.n = n
        s.g = [[0.0, 0.0] for _ in range(2)]
        s.op = 0.0
        s.dil = 0.42
        s.t = 0.0
        s.blink = 3.0
        s.idle = 0.0
        s.last = None
        s.wide = 0.0
        s.col = 0
        s.poke = 0.0
        s.wander = (0, 0, 0)

    def step(s, dt, mouse, centers, scale):
        """mouse and centers are in screen points, scale is half of the eye's width there"""
        s.t += dt
        moved = s.last is None or math.hypot(mouse[0] - s.last[0], mouse[1] - s.last[1]) > 2
        asleep = s.op < 0.12 and s.idle > 50
        if moved:
            if s.idle > 50:
                s.wide = 1.0
            s.idle = 0.0
        else:
            s.idle += dt
        s.last = mouse
        s.wide = max(0, s.wide - dt * 0.8)
        near = 9e9
        hit = 0
        if s.idle > 12 and s.t > s.wander[2]:
            s.wander = (
                (random.uniform(-0.7, 0.7), random.uniform(-0.4, 0.4), s.t + random.uniform(0.8, 3))
                if random.random() < 0.5
                else (None, None, s.t + random.uniform(1.5, 4))
            )
        for i in range(s.n):
            dx, dy = mouse[0] - centers[i][0], mouse[1] - centers[i][1]
            r = math.hypot(dx, dy)
            near = min(near, r / scale)
            q = math.atan(r / (scale * 1.1)) / 1.5708
            tx, ty = (dx / r * q * 1.15, dy / r * q * 1.15) if r > 1 else (0, 0)
            if s.idle > 12 and s.wander[0] is not None:
                tx, ty = s.wander[:2]  # bored: looks around
            hit = hit or (abs(dx) < scale * 0.8 and abs(dy) < scale * 0.38)
            k = 1 - math.exp(-dt * 16)
            s.g[i][0] += (max(-1, min(1, tx)) - s.g[i][0]) * k
            s.g[i][1] += (max(-1, min(1, ty)) - s.g[i][1]) * k
        s.poke += ((1.0 if hit and s.idle < 6 else 0.0) - s.poke) * (1 - math.exp(-dt * 9))
        s.blink -= dt
        if s.blink < -0.22:
            s.blink = random.choice([random.uniform(1.8, 6), random.uniform(1.8, 6), 0.15])
        sleepy = min(1, max(0, (s.idle - 28) / 22))
        goal = 1 - 0.97 * sleepy + 0.22 * s.wide - 0.58 * s.poke + (0.04 * math.sin(s.t * 31) * s.poke)
        if s.blink < 0 and sleepy < 0.9:
            goal = 0.03
        s.op += (goal - s.op) * (
            1
            - math.exp(
                -dt * (26 if goal < s.op and sleepy < 0.1 or s.wide > 0.5 else 14 if sleepy < 0.1 else 3)
            )
        )
        s.op = max(0.02, s.op)
        want = 0.34 + 0.20 / (1 + near * near * 0.35) + 0.10 * s.wide + 0.015 * math.sin(s.t * 2.1)
        s.dil += (want - s.dil) * (1 - math.exp(-dt * 4))

    def layout(s, w, h):
        """centers and half-width in picture points"""
        if s.n == 1:
            k = min(w / 2.9, h / s.TALL)
            return [(w / 2, h * 0.56)], k
        k = min(w / 5.3, h / 2.5)
        return [(w / 2 - 1.28 * k, h * 0.56), (w / 2 + 1.28 * k, h * 0.56)], k

    def draw(s, w, h):
        Q = 2
        yy, xx = (np.mgrid[0 : h * Q, 0 : w * Q].astype('f4') + np.float32(0.5)) / np.float32(Q)
        c, k = s.layout(w, h)
        img = np.empty((h * Q, w * Q, 3), 'f4')
        img[:] = (22, 18, 24)
        if s.n == 2:
            img = mix(
                img,
                (196, 140, 112),
                ss((1.0 - np.hypot((xx - w / 2) / (2.9 * k), (yy - h * 0.56) / (1.5 * k))) / 0.4),
            )
        for i, (cx, cy) in enumerate(c):
            side = 0 if s.n == 1 else (1 if i else -1)
            a, b = (
                (max(0, int((cx - 1.8 * k) * Q)), int((cx + 1.8 * k) * Q))
                if s.n == 1
                else (0, w * Q // 2) if i == 0 else (w * Q // 2, w * Q)
            )
            z = np.s_[:, a:b]
            img[z] = eye(
                (xx[z] - cx) / k,
                (yy[z] - cy) / k,
                img[z],
                s.g[i][0],
                s.g[i][1],
                s.op,
                s.dil,
                IRIS[s.col],
                -side * 0.8,
            )
        return np.clip(img.reshape(h, Q, w, Q, 3).mean((1, 3)), 0, 255)


def cells(img, old):
    """half blocks; only the cells that changed are written"""
    q = img.astype('i4') // 6 * 6 + 3
    a, b = q[0::2], q[1::2]
    new = np.concatenate([a, b], 2)
    ch = np.ones(new.shape[:2], bool) if old is None or old.shape != new.shape else (new != old).any(2)
    o = []
    pf = pb = None
    for y in np.flatnonzero(ch.any(1)):
        px = -9
        row = new[y].tolist()
        for x in np.flatnonzero(ch[y]).tolist():
            if x != px + 1:
                o.append('\x1b[%d;%dH' % (y + 1, x + 1))
            v = row[x]
            f, g = tuple(v[:3]), tuple(v[3:])
            if f == g:
                if g != pb:
                    o.append('\x1b[48;2;%d;%d;%dm' % g)
                    pb = g
                o.append(' ')
            else:
                if f != pf:
                    o.append('\x1b[38;2;%d;%d;%dm' % f)
                    pf = f
                if g != pb:
                    o.append('\x1b[48;2;%d;%d;%dm' % g)
                    pb = g
                o.append('▀')
            px = x
    return ''.join(o), new


class FONT(ctypes.Structure):
    _fields_ = [
        ('cb', wintypes.ULONG),
        ('n', wintypes.DWORD),
        ('size', wintypes._COORD),
        ('family', wintypes.UINT),
        ('weight', wintypes.UINT),
        ('face', wintypes.WCHAR * 32),
    ]


class Zoom:
    """Smaller letters, more of them, the window stays as big as it was. Only the classic console allows it; in Windows Terminal it is Ctrl and minus."""

    def __init__(s):
        s.k = ctypes.windll.kernel32
        s.k.CreateFileW.restype = wintypes.HANDLE
        s.h = wintypes.HANDLE(s.k.CreateFileW('CONOUT$', 0xC0000000, 3, None, 3, 0, None))
        s.was = s.get()
        z = os.get_terminal_size()
        s.cells = z.columns, z.lines
        s.px = z.columns * max(1, s.was.size.X), z.lines * max(1, s.was.size.Y)
        s.changed = False

    def get(s):
        f = FONT()
        f.cb = ctypes.sizeof(f)
        s.k.GetCurrentConsoleFontEx(s.h, 0, ctypes.byref(f))
        return f

    def window(s, w, h):
        s.k.GetLargestConsoleWindowSize.restype = wintypes._COORD
        m = s.k.GetLargestConsoleWindowSize(s.h)
        if m.X > 20:
            w, h = min(w, m.X), min(h, m.Y)
        one = wintypes.SMALL_RECT(0, 0, 0, 0)
        s.k.SetConsoleWindowInfo(s.h, True, ctypes.byref(one))
        s.k.SetConsoleScreenBufferSize(s.h, wintypes._COORD(w, h))
        r = wintypes.SMALL_RECT(0, 0, w - 1, h - 1)
        s.k.SetConsoleWindowInfo(s.h, True, ctypes.byref(r))

    def set(s, high):
        z = os.get_terminal_size()
        now = s.get()
        if s.changed:
            s.px = z.columns * max(1, now.size.X), z.lines * max(1, now.size.Y)
        f = FONT()
        f.cb = ctypes.sizeof(f)
        f.size.X = 0
        f.size.Y = max(6, min(28, high))
        f.family = 54
        f.weight = 400
        f.face = 'Consolas'
        if not s.k.SetCurrentConsoleFontEx(s.h, 0, ctypes.byref(f)):
            return
        g = s.get()
        s.changed = True
        if g.size.X > 0 and g.size.Y > 0:
            s.window(s.px[0] // g.size.X, s.px[1] // g.size.Y)

    def back(s):
        if s.changed:
            s.k.SetCurrentConsoleFontEx(s.h, 0, ctypes.byref(s.was))
            s.window(*s.cells)


def paint(f, w, h, old):
    im = f.draw(w, h)
    im[-2:, -1] = im[-2:, -2]
    return cells(im, old)


def main(modes, start, limit=None, report=None):
    import msvcrt

    os.system('')
    u = ctypes.windll.user32
    k32 = ctypes.windll.kernel32
    k32.GetConsoleWindow.restype = wintypes.HWND
    u.GetClientRect.argtypes = u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    u.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
    try:
        u.SetProcessDPIAware()
    except AttributeError:
        pass
    win = k32.GetConsoleWindow()
    f = None
    old = None
    size = None
    last = time.perf_counter()
    start_t = last
    n = 0
    zoom = Zoom()
    sys.stdout.write('\x1b[?25l\x1b[2J')

    def place(w, h):  # where the eyes are on the screen
        c, k = f.layout(w, h)
        r = wintypes.RECT()
        p = wintypes.POINT(0, 0)
        if win:
            u.GetClientRect(win, ctypes.byref(r))
            u.ClientToScreen(win, ctypes.byref(p))
        if r.right < 80 or r.bottom < 60:
            v = u.GetForegroundWindow()
            u.GetWindowRect(v, ctypes.byref(r))
            p.x, p.y = r.left, r.top
            r.right -= r.left
            r.bottom -= r.top  # Windows Terminal hides the real window
        z = max(1, r.right) / w
        return [(p.x + x * z, p.y + y * max(1, r.bottom) / h) for x, y in c], k * z

    mode = None
    want = start
    faces = {}
    sizes = {}
    log = []
    try:
        while limit is None or time.perf_counter() - start_t < limit:
            if want != mode:
                name, face, paint, font, extra = modes[want]
                if mode:
                    sizes[mode] = zoom.get().size.Y
                mode = want
                f = faces.setdefault(face, None) or face()
                faces[face] = f
                old = None
                high = sizes.get(mode, font)
                log.append(mode)
                for k, v in extra.items():
                    setattr(f, k, v)
                if high and high != zoom.get().size.Y:
                    zoom.set(high)
                sys.stdout.write('\x1b]0;Eye: %s %s\x07\x1b[0m\x1b[2J' % (mode, name))
            s = os.get_terminal_size()
            w, h = s.columns, s.lines * 2
            if (w, h) != size:
                size = (w, h)
                old = None
                sys.stdout.write('\x1b[0m\x1b[2J')
            while msvcrt.kbhit():
                c = msvcrt.getwch().lower()
                if c in '\x1bqй\x03':
                    return
                if c in modes:
                    want = c
                if c == '0':
                    f.n = 3 - f.n
                    old = None
                if c in '+=':
                    zoom.set(zoom.get().size.Y + 1)
                if c in '-_':
                    zoom.set(zoom.get().size.Y - 1)
                if hasattr(f, 'press'):
                    f.press(c)
                if c in 'cс':
                    f.col = (f.col + 1) % len(IRIS)
            now = time.perf_counter()
            dt = min(0.1, now - last)
            last = now
            p = wintypes.POINT()
            u.GetCursorPos(ctypes.byref(p))
            f.step(dt, (p.x, p.y), *place(w, h))
            t, old = paint(f, w, h, old)
            sys.stdout.write(t)
            sys.stdout.flush()
            n += 1
            time.sleep(max(0, 0.04 - (time.perf_counter() - now)))
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write('\x1b[0m\x1b[2J\x1b[H\x1b[?25h')
        sys.stdout.flush()
        zoom.back()
        if report:
            report(n / (time.perf_counter() - start_t), size, log)


if __name__ == '__main__':
    import modes

    modes.run('1')
