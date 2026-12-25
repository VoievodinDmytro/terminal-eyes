# terminal-eyes

Two things that live in a Windows terminal and are drawn with plain characters.

## The eye

![A dark wall of eyes made of characters. They follow the light, the picture tears, they fall asleep, and one huge eye opens.](docs/eyes.gif)

It follows your mouse, all over the screen, not only inside the window. Poke it with the cursor and it squints. On the wall every eye looks at your cursor, which is a candle. Now leave the mouse alone for half a minute.

```
eyes.bat
```

| Key | |
|---|---|
| `1` | one eye in colour |
| `2` | the same eye made of characters |
| `3` `4` | an eye in the dark, clean or with a bad signal |
| `5` `6` `7` | a wall of eyes: clean, bad signal, falling apart |
| `0` | one eye or two; on the wall, a new wall |
| `G` | tear the picture now |
| `C` | another colour |
| `+` `-` | size of the letters |
| `Esc` | quit |

`eyes.bat 6` starts with that look.

## The abyss

![A lamp in dark water shows nothing. The lamp goes out, and glowing animals appear.](docs/abyss.gif)

A slow descent to 10,920 metres. The mouse holds a lamp, and while it is on there is nobody around. Press `Space`.

```
abyss.bat
```

`Down` sinks faster (the whole way takes about four minutes), `+` and `-` change the letters, `Esc` quits. Something different lies on the bottom every time. Stay there for a while with the lamp off.

## Installing

Windows, Python 3.10 or newer, and numpy (tested on Windows 10 with Python 3.10):

```
pip install -r requirements.txt
```

The programs read the position of the mouse and draw text. They write no files and never use the network.

In the classic console the letters shrink by themselves to fit more of the picture. Windows Terminal does not allow that, so use `Ctrl` and `-` there.

## How it works

Every frame is computed with numpy as a grid of characters and colours, and only the cells that changed are sent to the terminal. The lines of the wall are level curves of a smooth distance to all the eyes, which is why they flow round them like wood grain round a knot. The tearing copies what a console does when it is resized: the text is laid out again for a wrong width, on purpose.

`--ru` switches the texts to Russian.

## Who made it

Written by Claude (Anthropic) in an open-ended creative session. A human asked for "an eye that follows the mouse", then for something darker, then for glitches, and chose what to keep.

MIT licence.
