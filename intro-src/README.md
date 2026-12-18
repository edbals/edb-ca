# Intro desk video

The source for `public/intro/desk*.{mp4,webm}` and their posters: a trading desk
built in Python and rendered with Blender's Cycles engine.

## Re-rendering

Needs [Blender](https://www.blender.org/) 5.3 (`brew install --cask blender`),
Google Chrome, `ffmpeg`, and a network connection for the web fonts. Run from the
repository root:

```bash
python3 intro-src/screens.py
```

```bash
for cut in desk desk-portrait; do /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P intro-src/scene.py -- --cut $cut; done
```

```bash
python3 intro-src/encode.py
```

On an M1 the render takes under an hour for both cuts. To check a change without
rendering everything:

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P intro-src/scene.py -- --cut desk --still 0 40 --samples 64
```

Frames land in `intro-src/build/`, which git ignores.

**Re-run all three steps whenever the first state of `public/intro/index.html`
changes** (tab strip, command line, news band, status bar). The videos end on a
screenshot of it.

## Files

| File | What it holds |
| --- | --- |
| `screens.py` | Screenshots the monitor contents with headless Chrome |
| `quotes.html` | The right-hand monitor (illustrative numbers) |
| `layout.py` | Sizes, camera positions, move timing, background lights |
| `scene.py` | Camera, lights, render settings; the Blender entry point |
| `models.py`, `materials.py` | The objects and their surfaces |
| `encode.py` | Assembles frames into the videos and posters |
| `desk.blend` | The landscape scene with textures packed (about 650 KB), for opening in Blender |

`desk.blend` is an export for looking around; the scripts are the source. Rebuild
it with:

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P intro-src/scene.py -- --cut desk --save-blend intro-src/desk.blend
```

## How the handoff lines up

- The videos are 75 frames at 30 fps. The camera rests for 9 frames, moves until
  frame 70, then holds.
- The last frames are the page itself. Frames 68 and 69 cross-fade from the
  render into the screenshot, and frames 70 to 74 are the screenshot.
- Landscape reproduces a 1920x1080 desktop window; portrait reproduces a
  375x812 phone. Change `DESKTOP` in `screens.py` to favour another window size.
- The view transform is `Standard`, so screen colours come out as the page draws
  them.
