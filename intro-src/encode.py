#!/usr/bin/env python3
"""Turn rendered frames into the videos and posters in public/intro/.

    python3 intro-src/encode.py                 # both cuts
    python3 intro-src/encode.py --cut desk
"""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

import layout as L

HERE = Path(__file__).resolve().parent
BUILD = HERE / 'build'
PUBLIC = HERE.parent / 'public' / 'intro'

# Frames over which the render eases into the exact page screenshot.
BLEND_START = 67
# Target file sizes in kilobytes.
TARGETS = {
    'desk': {'mp4': 310, 'webm': 250},
    'desk-portrait': {'mp4': 250, 'webm': 190},
}
POSTER_QUALITY = '4'

# Tag the colour matrix so browsers decode the same colours that were encoded.
TO_YUV = 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p'
TAGS = ['-colorspace', 'bt709', '-color_range', 'tv']


def ffmpeg(*args):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *map(str, args)], check=True)


def assemble(cut, work):
    """Lay out all 75 frames: rest, move, blend, hold."""
    rendered = BUILD / 'frames' / cut
    end = BUILD / 'screens' / f'end-{cut}.png'
    needed = [rendered / f'{f:03d}.png' for f in [0, *range(L.MOVE_START + 1, L.MOVE_END)]]
    missing = [p.name for p in [*needed, end] if not p.exists()]
    if missing:
        raise SystemExit(f'{cut}: missing {missing[:5]}; run screens.py and scene.py first')
    for frame in range(L.FRAMES):
        target = work / f'{frame:03d}.png'
        if frame <= L.MOVE_START:
            shutil.copy(rendered / '000.png', target)
        elif frame >= L.MOVE_END:
            shutil.copy(end, target)
        elif frame <= BLEND_START:
            shutil.copy(rendered / f'{frame:03d}.png', target)
        else:
            weight = (frame - BLEND_START) / (L.MOVE_END - BLEND_START)
            ffmpeg('-i', rendered / f'{frame:03d}.png', '-i', end, '-filter_complex',
                   f'[0]format=rgb24[a];[1]format=rgb24[b];[a][b]blend=all_expr=A*{1 - weight}+B*{weight}',
                   '-frames:v', '1', target)


def two_pass(work, target, kilobytes, codec_args):
    kilobits = kilobytes * 8 * 1000 / 1024 * 1.024 / (L.FRAMES / L.FPS)
    base = ['-framerate', L.FPS, '-i', work / '%03d.png', '-vf', TO_YUV, *TAGS, '-an',
            '-b:v', f'{kilobits:.0f}k', *codec_args, '-passlogfile', work / target.suffix[1:]]
    ffmpeg(*base, '-pass', '1', '-f', 'null', '-')
    ffmpeg(*base, '-pass', '2', target)


def encode(cut, frames=None, targets=None):
    """frames: a folder of all 75 finished frames, instead of the Blender renders."""
    work = Path(tempfile.mkdtemp(prefix=f'intro-{cut}-'))
    targets = targets or TARGETS[cut]
    try:
        if frames:
            for frame in range(L.FRAMES):
                shutil.copy(Path(frames) / f'{frame:03d}.png', work / f'{frame:03d}.png')
        else:
            assemble(cut, work)
        two_pass(work, PUBLIC / f'{cut}.mp4', targets['mp4'],
                 ['-c:v', 'libx264', '-preset', 'veryslow', '-profile:v', 'high', '-level', '3.1',
                  '-movflags', '+faststart'])
        two_pass(work, PUBLIC / f'{cut}.webm', targets['webm'],
                 ['-c:v', 'libvpx-vp9', '-deadline', 'best', '-cpu-used', '0', '-row-mt', '1'])
        ffmpeg('-i', work / '000.png', '-q:v', POSTER_QUALITY, '-frames:v', '1', PUBLIC / f'{cut}-poster.jpg')
    finally:
        shutil.rmtree(work, ignore_errors=True)
    for suffix in ('.mp4', '.webm', '-poster.jpg'):
        path = PUBLIC / f'{cut}{suffix}'
        print(f'{path.name}: {path.stat().st_size / 1024:.0f} KB')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cut', choices=sorted(TARGETS))
    parser.add_argument('--frames', help='folder of 75 finished frames (real-footage cuts)')
    parser.add_argument('--kb', type=int, nargs=2, metavar=('MP4', 'WEBM'), help='size targets in KB')
    args = parser.parse_args()
    targets = {'mp4': args.kb[0], 'webm': args.kb[1]} if args.kb else None
    if args.frames and not args.cut:
        parser.error('--frames needs --cut')
    for cut in [args.cut] if args.cut else TARGETS:
        encode(cut, args.frames, targets)


if __name__ == '__main__':
    main()
