# All the eyes in one program, a digit chooses the look.
# Keys: 1 to 7 looks, 0 one eye or two (on the wall: another wall), C colour, G tear, + and - size of the letters, Esc or Q quits.
import sys
import eye, glyphs, wall, dark

MODES = {
    '1': (('colour', 'цветной'), eye.Face, eye.paint, 16, {}),
    '2': (('characters', 'из символов'), glyphs.Signs, glyphs.paint, 10, {}),
    '3': (('in the dark', 'в темноте'), dark.Dark, dark.draw, 10, {'bad': 0, 'tear': None}),
    '4': (('in the dark, bad signal', 'в темноте, помехи'), dark.Dark, dark.draw, 10, {'bad': 1, 'tear': None}),
    '5': (('wall', 'стена'), wall.Wall, wall.draw, 10, {'bad': 0, 'tear': None}),
    '6': (('wall, bad signal', 'стена, помехи'), wall.Wall, wall.draw, 10, {'bad': 1, 'tear': None}),
    '7': (('wall, falling apart', 'стена, всё ломается'), wall.Wall, wall.draw, 10, {'bad': 2, 'tear': None}),
}


def run(start='1', ru=False, **k):
    names = {key: (m[0][ru],) + m[1:] for key, m in MODES.items()}
    eye.main(names, start if start in MODES else '1', **k)


if __name__ == '__main__':
    digits = [a for a in sys.argv[1:] if a in MODES]
    run(digits[0] if digits else '1', ru='--ru' in sys.argv)
