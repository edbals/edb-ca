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

## Real-footage cut (what ships now)

The videos in `public/intro/` are a real-looking camera clip generated with
Seedance, with the terminal page composited on its left monitor. The Blender
scene above is the alternative source and still works.

The clip itself is not committed (it is a 5 MB mp4). Keep the original; the
prompt that produced it was a night-time dual-monitor trading desk, slow push-in
ending square-on to the left monitor, left screen near-black with no text.

```bash
mkdir -p /tmp/clip && ffmpeg -i CLIP.mp4 -an /tmp/clip/%03d.png
python3 intro-src/screens.py
python3 intro-src/footage/compose.py /tmp/clip intro-src/build/screens/left-desk.png intro-src/build/screens/end-desk.png intro-src/build/frames/real
python3 intro-src/encode.py --cut desk --frames intro-src/build/frames/real --kb 520 430
```

The phone cut uses a 9:16 crop of the same clip until a native vertical take
exists:

```bash
python3 intro-src/footage/compose.py /tmp/clip intro-src/build/screens/left-desk-portrait.png intro-src/build/screens/end-desk-portrait.png intro-src/build/frames/real-portrait --size 600 1298 --view 360 0 499.2 1080 --column 0.2597
python3 intro-src/encode.py --cut desk-portrait --frames intro-src/build/frames/real-portrait --kb 400 310
```

`footage/quads.json` holds the left monitor's corners in the clip's frames,
read by eye, so a new clip needs new numbers (and the `ZOOM_FROM`/`FADE_*`
timing in `compose.py` may want a nudge). The compositor squares the screen up
to the frame over the last second while the page fades in, erases the clip's
garbled bezel logo, and ends on the page screenshot itself.

## Files

| File | What it holds |
| --- | --- |
| `screens.py` | Screenshots the monitor contents with headless Chrome |
| `quotes.html` | The right-hand monitor (illustrative numbers) |
| `layout.py` | Sizes, camera positions, move timing, background lights |
| `scene.py` | Camera, lights, render settings; the Blender entry point |
| `models.py`, `materials.py` | The objects and their surfaces |
| `footage/compose.py` | Composites the page onto a real clip and pushes in to it |
| `footage/quads.json` | The monitor's corners in the clip's frames |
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
