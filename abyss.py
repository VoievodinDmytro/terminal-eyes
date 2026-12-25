# A slow descent to the bottom of the sea, drawn with characters. The mouse holds a lamp.
# While the lamp is on there is nobody here: they put out their own lights and swim away. Switch it off (Space, or just leave the mouse alone) and look.
# Keys: Space lamp, Down sinks faster, + and - size of the letters, Esc or Q quits.
import ctypes, math, os, random, sys, time
from ctypes import wintypes
import numpy as np

RAY = np.array(['-', '\\', '|', '/'])
TAU = math.tau
RU = '--ru' in sys.argv
A = lambda *c: np.array(c, 'f4')
ss = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))


def ray(dx, dy):
    return RAY[((np.degrees(np.arctan2(dy, dx)) + 22.5) % 180 // 45).astype(int)]


def hue(h):
    h = np.asarray(h, 'f4')[..., None] * TAU
    return 140 + 115 * np.cos(h - np.array([0, 2.1, 4.2], 'f4'))


SEA = [
    A(90, 230, 255),
    A(120, 255, 200),
    A(255, 130, 210),
    A(150, 150, 255),
    A(255, 190, 110),
    A(190, 255, 120),
]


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


FLIP = str.maketrans('/\\()<>[]{}', '\\/)(><][}{')


def sprite(text, flip=False):
    """characters with their places, the middle of the picture is 0, 0"""
    L = [l.rstrip() for l in text.strip('\n').split('\n')]
    w = max(map(len, L))
    L = [l.ljust(w) for l in L]
    if flip:
        L = [l[::-1].translate(FLIP) for l in L]
    p = [(x - w / 2, (y - len(L) / 2) * 2, c) for y, l in enumerate(L) for x, c in enumerate(l) if c != ' ']
    return np.array([q[0] for q in p], 'f4'), np.array([q[1] for q in p], 'f4'), np.array([q[2] for q in p])


ANGLER = r"""
          ___.---~~~---.__
      _.-'    (o)         '-._      _
   ,-'  /\ /\ /\            )   '-._/ |
  <  \/  V  V  V   ~  ~      )      _  |
   \  /\ /\ /\ /\        /   _.-' \_|
    '._V__V__V______...--'\_/
          '~~-..__..-~'
"""
SQUID = r"""
      _/|
 ___./  '--------.___
<____  .  .  .  . (o) >=~-~-~~
     '\__.-------'---' >~-~~-~-
      '\|              '~-~~
"""
THINGS = {
    ('A kettle.', 'Чайник.'): r"""
      __o__
  __.'     '.  __
 \  |       |-'  )
  \_|       |  _/
    '.______.'-'
""",
    ('A door. Locked from the inside.', 'Дверь. Закрыта изнутри.'): r"""
 .___________.
 |  .-----.  |
 |  |     |  |
 |  '-----'  |
 |        o  |
 |  .-----.  |
 |  |     |  |
 |__'-----'__|
""",
    ('A bicycle. It got here.', 'Велосипед. Доехал.'): r"""
         __o      ,
          \______/_
   .---.  /\    / \ .---.
  /  |  \/  \  /   /  |  \
 (  -o-  )---(+)  (  -o-  )
  \  |  /          \  |  /
   '---'            '---'
""",
    ('A phone box. Engaged.', 'Телефонная будка. Занято.'): r"""
  .=========.
  | TELEFON |
  |=========|
  | |  _  | |
  | | (_) | |
  | | /|\ | |
  | |  |  | |
  |_|_/_\_|_|
""",
    ('An armchair. Still warm.', 'Кресло. Ещё тёплое.'): r"""
     .-------.
    /  .   .  \
   |     .     |
  _|  .     .  |_
 ( |___________| )
 | |___________| |
 |_|___________|_|
  "             "
""",
    ('A grand piano. The lid is up.', 'Рояль. Крышка открыта.'): r"""
            ______-----.
      __---'            )
  _--'     .           /
 |_____________________|
 |||:||:|||:||:||:|||:|
 '-.-----------------.-'
   |                 |
   "                 "
""",
    ('A letter box. The letters are dry.', 'Почтовый ящик. Письма сухие.'): r"""
    .---------.
   /    POST   \
  |  =========  |
  |             |
  |    _____    |
  |   |_____|   |
  '-------------'
""",
}
SAY = [
    (190, ('The evening still gets this far.', 'Сюда ещё доходит вечер.')),
    (420, ('While you shine, there is nobody here.  (Space puts the lamp out)', 'Пока светишь, здесь никого нет.  (пробел гасит фонарь)')),
    (1000, ('No more light from here on. Only for those who bring their own.', 'Дальше света не будет. Только у тех, у кого есть свой.')),
    (2100, ('A lamp does not show the dark. It hides it.', 'Фонарь не показывает темноту. Он её прячет.')),
    (3800, ('The Titanic lies this deep. Nobody down here knows it is famous.', 'На этой глубине лежит «Титаник». Здесь никто не знает, что он знаменит.')),
    (5600, ('Everything here falls from the very top. For weeks.', 'Сюда всё падает с самого верха. Неделями.')),
    (8200, ('Fish end at eight kilometres. Below swim those who were not told.', 'Рыбы кончаются на восьми километрах. Дальше плавают те, кому не сказали.')),
    (10200, ('Soon.', 'Скоро.')),
]


class Thing:
    glow = 1.0
    bold = False

    def __init__(s, w, h, side=None):
        s.way = side or random.choice((-1, 1))
        s.t = random.uniform(0, 50)
        s.col = random.choice(SEA)
        s.x = -30.0 if s.way > 0 else w + 30.0
        s.y = random.uniform(h * 0.15, h * 0.85)
        s.vx = s.way * random.uniform(3, 7)
        s.vy = 0.0
        s.on = 1.0
        s.r = 10.0

    def move(s, dt, W):
        s.t += dt
        dx, dy = s.x - W.mx, s.y - W.my
        d = math.hypot(dx, dy) + 0.1
        fear = W.lamp * max(0, 1 - d / (W.h * 0.55 + s.r))
        k = 60 * fear * (0.25 if s.bold else 1)
        s.vx += (dx / d * k + (s.way * abs(s.speed()) - s.vx) * 0.8) * dt
        s.vy += (dy / d * k * 0.7 - s.vy * 0.8) * dt
        s.x += s.vx * dt
        s.y += (s.vy - W.sink * 0.35) * dt
        s.on += ((1 - W.lamp * 0.55 if fear < 0.06 else 0.06) - s.on) * (
            1 - math.exp(-dt * (6 if fear > 0.06 else 0.8))
        )

    def speed(s):
        return 5.0

    def gone(s, W):
        return (
            (s.x < -40 - s.r * 3 and s.vx < 0)
            or (s.x > W.w + 40 + s.r * 3 and s.vx > 0)
            or s.y < -60 - s.r
            or s.y > W.h + 80 + s.r
        )


class Jelly(Thing):
    def __init__(s, w, h, **k):
        super().__init__(w, h, **k)
        s.r = random.uniform(6, 15)
        s.n = random.randint(4, 7)
        s.long = random.uniform(1.8, 3.6) * s.r
        s.x = random.uniform(w * 0.08, w * 0.92)
        s.y = h + s.r + 8
        s.beat = random.uniform(1.2, 2.2)

    def speed(s):
        return 1.2

    def move(s, dt, W):
        super().move(dt, W)
        s.y -= (1.5 + 3.5 * max(0, math.sin(s.t * s.beat))) * dt

    def points(s, W):
        p = 0.5 + 0.5 * math.sin(s.t * s.beat)
        a = np.linspace(math.pi, TAU, int(s.r * 3))
        rx, ry = s.r * (0.86 + 0.22 * p), s.r * (0.92 - 0.2 * p)
        x, y = np.cos(a) * rx, np.sin(a) * ry
        W.put(s.x + x, s.y + y, ray(-np.sin(a) * rx, np.cos(a) * ry), s.col, s.on * 0.9)
        x = np.linspace(-rx, rx, int(rx * 2))
        W.put(s.x + x, s.y + np.sin(x * 0.9 + s.t * 2) * 1.1, '~', s.col, s.on * 0.8)
        for q in (-0.45, 0, 0.45):
            b = np.linspace(0.15, 0.92, int(ry * 0.55) + 1)
            W.put(
                s.x + rx * q * np.sin(b * 1.57),
                s.y - ry * np.cos(b * 1.57) * (1 - q * q * 0.5),
                '.',
                s.col,
                s.on * 0.45,
            )
        W.put(
            s.x + np.array([-0.3, 0.3, 0]) * rx,
            s.y + np.array([-0.42, -0.42, -0.28]) * ry,
            'o',
            A(255, 255, 255) * 0.5 + s.col * 0.5,
            s.on * (0.7 + 0.4 * p),
        )
        for i in range(s.n):
            u = np.arange(1, s.long, 1.0)
            f = u / s.long
            x0 = (i / (s.n - 1) - 0.5) * 1.7 * rx
            dx = np.sin(s.t * 1.3 - u * 0.24 + i * 0.9) * f * s.r * 0.42
            x = x0 * (1 - 0.25 * f) + dx - s.vx * f * 0.5
            W.put(
                s.x + x,
                s.y + 1 + u,
                ray(np.gradient(x) if len(x) > 1 else x * 0, 1 + 0 * x),
                s.col,
                s.on * (0.22 + 0.8 * np.maximum(0, np.sin(s.t * 2.4 - u * 0.35 + i)) ** 5) * (1 - f * 0.5),
            )


class Chain(Thing):
    """a siphonophore: one animal made of a hundred, longer than a whale"""

    def __init__(s, w, h, **k):
        super().__init__(w, h, **k)
        s.a = 0.0 if s.way > 0 else math.pi
        s.tr = []
        s.r = 60
        s.n = random.randint(90, 190)
        s.acc = 0.0

    def speed(s):
        return 11

    def move(s, dt, W):
        super().move(dt, W)
        s.y += math.sin(s.t * 0.45) * 6 * dt
        s.tr = [(x, y - W.sink * 0.35 * dt) for x, y in s.tr]
        if not s.tr or math.hypot(s.x - s.tr[0][0], s.y - s.tr[0][1]) > 1.1:
            s.tr.insert(0, (s.x, s.y))
            del s.tr[s.n :]

    def gone(s, W):
        return super().gone(W) and (not s.tr or not -20 < s.tr[-1][0] < W.w + 20)

    def points(s, W):
        if len(s.tr) < 3:
            return
        q = np.array(s.tr, 'f4')
        k = np.arange(len(q))
        x, y = q[:, 0], q[:, 1] + np.sin(k * 0.16 + s.t) * np.minimum(k * 0.05, 2.2)
        wave = np.maximum(0, np.sin(k * 0.13 + s.t * 3)) ** 6
        W.put(x, y, ray(np.gradient(x), np.gradient(y)), s.col, s.on * (0.3 + 0.5 * wave))
        b = k % 6 == 0
        W.put(x[b], y[b], 'o', s.col * 0.6 + A(100, 100, 100), s.on * (0.55 + 0.8 * wave[b]))
        b = k % 6 == 3
        W.put(x[b], y[b] + 2, "'", s.col, s.on * 0.4)
        W.put(x[:1], y[:1], '@', A(255, 255, 255), s.on)


class School(Thing):
    def __init__(s, w, h, **k):
        super().__init__(w, h, **k)
        n = random.randint(14, 34)
        s.ox = np.random.normal(0, 13, n)
        s.oy = np.random.normal(0, 7, n)
        s.p = np.random.uniform(0, TAU, n)
        s.r = 16
        s.k = random.uniform(0.1, 0.25)

    def speed(s):
        return 13

    def points(s, W):
        x, y = s.x + s.ox + np.sin(s.t * 0.9 + s.p) * 3, s.y + s.oy + np.cos(s.t * 0.7 + s.p * 2) * 2
        f = np.maximum(0, np.sin(s.t * 1.7 + s.ox * s.k)) ** 5
        d = 1 if s.vx > 0 else -1
        W.put(x, y, '>' if d > 0 else '<', s.col, s.on * (0.14 + 1.0 * f))
        W.put(x - d, y, '-', s.col, s.on * (0.08 + 0.5 * f))


class Comb(Thing):
    def __init__(s, w, h, **k):
        super().__init__(w, h, **k)
        s.r = random.uniform(5, 11)

    def speed(s):
        return 4

    def points(s, W):
        v = np.linspace(-1.45, 1.45, int(s.r * 2.2))
        a = math.sin(s.t * 0.3) * 0.5
        for j in range(7):
            q = math.sin((j / 6 - 0.5) * math.pi)
            x = np.cos(v) * s.r * 0.66 * q
            y = np.sin(v) * s.r
            W.put(
                s.x + x * math.cos(a) - y * math.sin(a),
                s.y + x * math.sin(a) + y * math.cos(a),
                ':' if 0 < j < 6 else '.',
                hue(v * 0.35 + s.t * 0.35 + j * 0.09),
                s.on * (0.35 + 0.75 * np.maximum(0, np.sin(v * 3 - s.t * 5 + j * 0.4)) ** 2),
            )


class Angler(Thing):
    bold = True

    def __init__(s, w, h, **k):
        super().__init__(w, h, **k)
        s.q = sprite(ANGLER, s.way > 0)
        s.r = 18
        s.col = A(255, 236, 150)

    def speed(s):
        return 2.6

    def points(s, W):
        x, y, c = s.q
        W.put(s.x + x, s.y + y, c, A(190, 150, 130), 0.035 * s.on, 1.0)
        f = s.way
        u = np.linspace(0, 1, 9)
        lx, ly = f * (7 + u * 14), -7 - np.sin(u * 2.4) * 6
        W.put(s.x + lx, s.y + ly, ray(np.gradient(lx), np.gradient(ly)), A(150, 130, 110), 0.06 * s.on, 0.8)
        g = 0.75 + 0.25 * math.sin(s.t * 2.2) + 0.15 * math.sin(s.t * 7)
        W.put(s.x + lx[-1:] + f, s.y + ly[-1:] + 1.5, 'O', s.col, 1.5 * g * max(0.5, s.on), 1.0)


class Squid(Thing):
    def __init__(s, w, h, **k):
        super().__init__(w, h, **k)
        s.q = sprite(SQUID, s.way > 0)
        s.r = 14

    def speed(s):
        return 3 + 15 * max(0, math.sin(s.t * 1.1)) ** 4

    def points(s, W):
        x, y, c = s.q
        b = (c == '.') | (c == 'o')
        W.put(s.x + x, s.y + y, c, s.col, s.on * np.where(b, 0.9 + 0.3 * np.sin(s.t * 4 + x), 0.30), 0.7)


class Whale(Thing):
    bold = True

    def __init__(s, w, h, **k):
        super().__init__(w, h, **k)
        s.L = w * random.uniform(0.8, 1.15)
        s.r = s.L * 0.5
        s.x = -s.L * 0.62 if s.way > 0 else w + s.L * 0.62
        s.y = random.uniform(h * 0.35, h * 0.65)
        s.col = A(120, 160, 200)

    def speed(s):
        return 9

    def gone(s, W):
        return (s.x < -s.L * 0.7 and s.vx < 0) or (s.x > W.w + s.L * 0.7 and s.vx > 0) or s.y < -s.L * 0.3

    def points(s, W):
        u = np.linspace(0, 1, int(s.L * 1.1))
        e = s.L * 0.13
        bend = np.sin(s.t * 0.7 + u * 2.4) * u * u * s.L * 0.045
        top = -e * np.sin(np.minimum(1, u * 1.02) * math.pi) ** 0.55 * (1 - 0.55 * u) * 1.1
        bot = e * np.sin(np.minimum(1, u * 1.02) * math.pi) ** 0.7 * (1 - 0.75 * u) * 1.35
        X = s.x + s.way * (0.5 - u) * s.L
        put = lambda x, y, c, k: W.put(x, y, c, s.col, 0.20 * k * (1 - W.lamp * 0.5), 0.9 * k)
        put(X, s.y + top + bend, ray(np.gradient(X), np.gradient(top + bend)), 1)
        put(X, s.y + bot + bend, ray(np.gradient(X), np.gradient(bot + bend)), 1)
        for j in range(1, 6):
            m = u < 0.5 - j * 0.03
            put(X[m], (s.y + bend + bot * (0.32 + j * 0.13))[m], '-', 0.5)
        t = np.linspace(0, 1, int(s.L * 0.11))
        hx = s.x - s.way * s.L * 0.49
        for q in (-1, 1):
            x = hx - s.way * t * s.L * 0.09
            y = s.y + bend[-1] + q * t**0.7 * s.L * 0.055
            put(x, y, ray(np.gradient(x), np.gradient(y)), 1)
        x = s.x + s.way * (0.18 - t * 0.13) * s.L
        y = s.y + e * 0.75 + t * s.L * 0.09 * (1 + 0.3 * math.sin(s.t * 0.7))
        put(x, y, ray(np.gradient(x), np.gradient(y)), 0.9)
        W.put(A(s.x + s.way * s.L * 0.33), A(s.y + e * 0.22), 'o', A(255, 240, 210), 0.55, 1.0)


class Giant(Thing):
    """it is so big that its lights look like a sky"""

    bold = True

    def __init__(s, w, h, **k):
        super().__init__(w, h, **k)
        s.L = w * 2.4
        s.r = s.L * 0.5
        s.x = -s.L * 0.55 if s.way > 0 else w + s.L * 0.55
        s.y = h * 0.42
        g = np.random.default_rng()
        n = int(w * 7.5)
        s.u = g.random(n)
        s.v = np.concatenate([g.uniform(-1, 1, n - n // 2), np.round(g.uniform(-3, 3, n // 2)) / 3.2])
        s.p = g.uniform(0, TAU, n)
        s.c = np.stack([A(150, 200, 255), A(255, 225, 180), A(170, 255, 235), A(210, 170, 255)])[
            g.integers(0, 4, n)
        ]
        s.on = 0.0

    def speed(s):
        return s.L / 26

    def move(s, dt, W):
        s.t += dt
        s.x += s.way * s.speed() * dt
        s.on += ((1 - W.lamp) - s.on) * (1 - math.exp(-dt * 1.2))

    def gone(s, W):
        return (s.x > W.w + s.L * 0.56) if s.way > 0 else (s.x < -s.L * 0.56)

    def points(s, W):
        e = W.h * 0.40 * np.sin(np.clip(s.u, 0.01, 0.99) * math.pi) ** 0.5
        X = s.x + s.way * (0.5 - s.u) * s.L
        Y = s.y + s.v * e + np.sin(s.t * 0.5 + s.u * 6) * 4
        m = (X > -2) & (X < W.w + 2)
        br = (0.22 + 0.55 * np.maximum(0, np.sin(s.t * 0.9 - s.u * 22 + s.p * 0.25)) ** 3) * (
            0.6 + 0.4 * np.sin(s.t * 2 + s.p)
        )
        W.put(
            X[m],
            Y[m],
            np.where(s.p[m] < 1, '*', np.where(s.p[m] < 2.4, '+', '.')),
            s.c[m],
            s.on * br[m] * 1.7,
            0.0,
        )
        ex, ey = s.x + s.way * s.L * 0.34, s.y + 2
        for q, c, k in ((W.h * 0.17, '(', 0.5), (W.h * 0.11, '#', 0.9), (W.h * 0.05, 'O', 1.2)):
            a = np.linspace(0, TAU, int(q * 5))
            W.put(
                ex + np.cos(a) * q,
                ey + np.sin(a) * q * 0.8,
                ray(-np.sin(a), np.cos(a) * 0.8) if c == '(' else c,
                A(255, 214, 130),
                s.on * k * (0.7 + 0.1 * math.sin(s.t)),
                0.0,
            )


class World:
    def __init__(s):
        s.w = s.h = 0
        s.t = 0.0
        s.depth = 150.0
        s.mx = s.my = 0.0
        s.lamp = 0.0
        s.want = True
        s.idle = 0.0
        s.last = None
        s.all = []
        s.wait = 1.0
        s.said = 0
        s.text = ''
        s.tt = 99.0
        s.boost = 0.0
        s.floor = 0.0
        s.item = None
        s.giant = 0
        s.sink = 6.0
        s.up = False
        s.stay = 0.0

    def size(s, w, h):
        if (w, h) == (s.w, s.h):
            return
        s.w, s.h = w, h
        n = int(w * h / 75)
        s.sx = np.random.uniform(0, w, n)
        s.sy = np.random.uniform(0, h, n)
        s.sz = np.random.uniform(0.3, 1, n)
        s.X, s.Y = np.meshgrid(np.arange(w) + 0.5, np.arange(h // 2) * 2 + 1.0)
        s.grain = np.random.random(s.X.shape)
        s.ground = np.cumsum(np.random.normal(0, 0.35, w))
        s.ground -= np.linspace(s.ground[0], s.ground[-1], w)
        s.ground = np.clip(s.ground, -4, 4)
        s.stuff = np.random.choice(list('.,_~.:'), w)

    def say(s, t):
        s.text, s.tt = t, 0.0

    def new(s):
        d = s.depth
        c = (
            [School, School, Jelly, Jelly, Comb]
            if d < 900
            else (
                [Jelly, Chain, Comb, Squid, Angler, School]
                if d < 4200
                else [Jelly, Chain, Comb, Angler, Squid] if d < 8200 else [Comb, Jelly, Chain]
            )
        )
        if d < 1300 and random.random() < 0.22 and not any(isinstance(a, Whale) for a in s.all):
            return Whale(s.w, s.h)
        k = random.choice(c)
        if k in (Angler, Chain) and sum(isinstance(a, k) for a in s.all) > 1:
            k = Comb
        return k(s.w, s.h)

    def step(s, dt, mouse):
        s.t += dt
        s.tt += dt
        mv = s.last is None or math.hypot(mouse[0] - s.last[0], mouse[1] - s.last[1]) > 0.5
        s.idle = 0.0 if mv else s.idle + dt
        s.last = mouse
        k = 1 - math.exp(-dt * 9)
        s.mx += (mouse[0] - s.mx) * k
        s.my += (mouse[1] - s.my) * k
        on = 1.0 if s.want and s.idle < 7 else 0.0
        s.lamp += (on - s.lamp) * (1 - math.exp(-dt * (9 if on else 2.6)))
        s.boost = max(0, s.boost - dt)
        if s.up:
            s.sink = -34.0
            s.depth -= 340 * dt
            if s.depth < 160:
                s.__dict__.update(up=False, depth=150.0, said=0, giant=0, item=None, stay=0.0, sink=6.0)
        elif s.depth < 10920:
            v = 1 + 7 * (s.boost > 0)
            s.depth = min(10920, s.depth + dt * (16 + s.depth * 0.0075) * v)
            s.sink = 6.0 * (1 + 0.8 * (v > 1))
        else:
            s.sink *= math.exp(-dt)
            s.stay += dt
            if s.item is None:
                name = random.choice(list(THINGS))
                s.item = name, sprite(THINGS[name]), random.uniform(0.25, 0.75)
                s.say((('The bottom. ', 'Дно. ')[RU]) + name[RU])
            if s.giant == 0 and s.stay > 16 and s.lamp < 0.1 or s.giant == 0 and s.stay > 60:
                s.giant = 1
                s.all.append(Giant(s.w, s.h))
            if (
                s.giant == 1
                and s.lamp < 0.1
                and any(isinstance(a, Giant) and abs(a.x - s.w / 2) < s.w * 0.5 for a in s.all)
            ):
                s.giant = 2
                s.say(('This is not the sky.', 'Это не небо.')[RU])
            if s.giant and not any(isinstance(a, Giant) for a in s.all):
                s.up = True
                s.say(('Time to go. It is still evening up there.', 'Пора. Наверху всё ещё вечер.')[RU])
        s.floor += ((1.0 if s.depth > 10700 and not s.up else 0.0) - s.floor) * (
            1 - math.exp(-dt * (0.6 if not s.up else 2))
        )
        if not s.up and s.said < len(SAY) and s.depth > SAY[s.said][0]:
            s.say(SAY[s.said][1][RU])
            s.said += 1
        s.wait -= dt
        full = 7 if s.depth < 8200 else 3
        if s.wait < 0 and len(s.all) < full and not s.up and s.giant == 0:
            s.all.append(s.new())
            s.wait = random.uniform(0.6, 3.5)
        for a in s.all:
            a.move(dt, s)
        s.all = [a for a in s.all if not a.gone(s)]
        s.sy = (s.sy + (1.1 - s.sink) * s.sz * dt + s.h) % s.h
        s.sx = (s.sx + np.sin(s.t * 0.3 + s.sz * 9) * dt * 1.2) % s.w

    def light(s, x, y):
        """how much of the lamp gets to a place: a beam from above and a round spot at the mouse"""
        ax, ay = s.w * 0.5, -s.h * 0.35
        bx, by = s.mx - ax, s.my - ay
        L = math.hypot(bx, by) + 1
        u = ((x - ax) * bx + (y - ay) * by) / L
        v = np.abs((x - ax) * by - (y - ay) * bx) / L
        R = s.h * 0.25
        beam = (
            np.exp(-((v / (2 + R * np.clip(u / L, 0, 1.4))) ** 2) * 2.2)
            * ss((L * 1.35 - u) / (L * 0.5))
            * 0.34
        )
        return s.lamp * np.maximum(beam, np.exp(-(((x - s.mx) ** 2 + (y - s.my) ** 2) / (R * R)) * 1.1))

    def put(s, x, y, c, col, glow, refl=0.8):
        x = np.asarray(x, 'f4')
        n = len(x)
        s.P.append(
            (
                x,
                np.asarray(y, 'f4'),
                np.full(n, c) if isinstance(c, str) else c,
                np.broadcast_to(col, (n, 3)),
                np.broadcast_to(np.asarray(glow, 'f4'), n),
                np.broadcast_to(np.asarray(refl, 'f4'), n),
            )
        )

    def picture(s):
        w, rows = s.w, s.h // 2
        ch = np.full((rows, w), ' ', '<U1')
        s.P = []
        s.put(
            s.sx,
            s.sy,
            np.where(s.sz > 0.75, '*', np.where(s.sz > 0.5, "'", '.')),
            A(200, 215, 225),
            0.055 * s.sz,
            0.8 * s.sz,
        )
        for a in s.all:
            a.points(s)
        if s.floor > 0.02:
            y0 = s.h - s.floor * 17
            x = np.arange(w) + 0.5
            for j in range(9):
                s.put(
                    x,
                    y0 + s.ground + j * 2,
                    np.roll(s.stuff, j * 37),
                    A(150, 140, 120),
                    0.05 / (1 + j * 0.3),
                    0.75 / (1 + j * 0.25),
                )
            if s.item:
                ix, iy, ic = s.item[1]
                X = s.item[2] * w
                s.put(X + ix, y0 + s.ground[int(X)] - iy.max() - 1 + iy, ic, A(235, 205, 160), 0.10, 1.2)
        x, y, c, col, gl, rf = (np.concatenate(q) for q in zip(*s.P))
        m = (x >= 0) & (x < w) & (y >= 0) & (y < rows * 2)
        x, y, c, col, gl, rf = x[m], y[m], c[m], col[m], gl[m], rf[m]
        lit = s.light(x, y)
        b = gl * (1 - 0.8 * lit) + rf * lit
        o = np.argsort(b, kind='stable')
        xi, yi = x[o].astype(int), (y[o] / 2).astype(int)
        L = np.zeros((rows, w, 3), 'f4')
        ch[yi, xi] = c[o]
        L[yi, xi] = col[o] * b[o][:, None]
        # the glow in the water round every light
        g = gl > 0.3
        H = np.zeros((rows + 8, w + 16, 3), 'f4')
        np.add.at(
            H,
            ((y[g] / 2).astype(int) + 4, x[g].astype(int) + 8),
            col[g] * (gl[g] * (1 - 0.8 * lit[g]))[:, None],
        )
        for _ in range(2):
            H = (H[:, 2:-2] * 2 + H[:, 4:] + H[:, :-4] + (H[:, 1:-3] + H[:, 3:-1]) * 1.6) / 7.2
            H = np.pad(H, ((0, 0), (2, 2), (0, 0)))
            H[1:-1] = (H[1:-1] * 2 + H[2:] + H[:-2]) / 4
        H = H[4:-4, 8:-8]
        e = ch == ' '
        hm = H.max(-1)
        water = s.light(s.X, s.Y)
        dusk = max(0, 1 - s.depth / 900) * np.clip(1 - s.Y / s.h * 1.1, 0, 1) * 0.5
        v = hm / 255 * 2.6 + water * 0.62 + dusk * 0.7
        k = e & (v > 0.10 + s.grain * 0.55)
        ch[k] = np.where(v > 0.75, ':', '.')[k]
        L[k] = (H * 1.7 + (water * 0.42)[..., None] * A(150, 190, 200) + dusk[..., None] * A(40, 90, 150))[k]
        if s.tt < 9 and s.text:
            f = float(ss(s.tt / 1.2) * ss((9 - s.tt) / 1.8))
            q = s.text[: w - 2]
            x = (w - len(q)) // 2
            ch[rows - 3, x - 1 : x + len(q) + 1] = list(' ' + q + ' ')
            L[rows - 3, x - 1 : x + len(q) + 1] = A(215, 225, 230) * f
        q = ('%d m', '%d м')[RU] % s.depth
        ch[rows - 2, 2 : 2 + len(q)] = list(q)
        L[rows - 2, 2 : 2 + len(q)] = A(110, 130, 140)
        return ch, L


def draw(W, w, h, old):
    W.size(w, h)
    ch, L = W.picture()
    m = np.maximum(L.max(-1), 1) / 255
    L = L * (np.minimum(m, 1) ** -0.42 * 1.08)[..., None]
    c = np.clip(L, 0, 255).astype(int) // 10 * 10
    ch[c.max(-1) < 30] = ' '
    ch[-1, -1] = ' '
    return send(ch, c, old)


def main(limit=None, report=None):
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
    W = World()
    old = None
    size = None
    last = start = time.perf_counter()
    n = 0
    zoom = Zoom()
    sys.stdout.write('\x1b[?25l\x1b[2J')
    zoom.set(10)
    try:
        while limit is None or time.perf_counter() - start < limit:
            z = os.get_terminal_size()
            w, h = z.columns, z.lines * 2
            if (w, h) != size:
                size = (w, h)
                old = None
                W.size(w, h)
                sys.stdout.write('\x1b[0m\x1b[2J')
            while msvcrt.kbhit():
                c = msvcrt.getwch()
                if c in '\x00\xe0':
                    if msvcrt.getwch() == 'P':
                        W.boost = 1.2
                    continue
                c = c.lower()
                if c in '\x1bqй\x03':
                    return
                if c == ' ':
                    W.want = not (W.want and W.idle < 7)
                    W.idle = 0.0
                if c in '+=':
                    zoom.set(zoom.get().size.Y + 1)
                if c in '-_':
                    zoom.set(zoom.get().size.Y - 1)
            r = wintypes.RECT()
            p = wintypes.POINT(0, 0)
            m = wintypes.POINT()
            u.GetCursorPos(ctypes.byref(m))
            if win:
                u.GetClientRect(win, ctypes.byref(r))
                u.ClientToScreen(win, ctypes.byref(p))
            if r.right < 80 or r.bottom < 60:
                v = u.GetForegroundWindow()
                u.GetWindowRect(v, ctypes.byref(r))
                p.x, p.y = r.left, r.top
                r.right -= r.left
                r.bottom -= r.top  # Windows Terminal hides the real window
            now = time.perf_counter()
            dt = min(0.1, now - last)
            last = now
            W.step(dt, ((m.x - p.x) * w / max(1, r.right), (m.y - p.y) * h / max(1, r.bottom)))
            t, old = draw(W, w, h, old)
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
            report('fps %.1f size %s depth %d' % (n / (time.perf_counter() - start), size, W.depth))


if __name__ == '__main__':
    main()
