"""Land a real camera clip on the terminal page.

The clip's left monitor is a dark screen. Over the last stretch the camera
keeps pushing in (a perspective warp that squares the screen up to the frame)
while the page fades in on the screen, so the shot ends on the page itself.

    python3 compose.py CLIP_FRAMES_DIR PAGE.png END.png OUT_DIR [--size 1280 720]
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.interpolate import PchipInterpolator

HERE = Path(__file__).resolve().parent
FPS_OUT = 30
FRAMES = 75
MOVE_END = 70          # last frame that moves; the rest hold on the page
ZOOM_FROM = 38         # the virtual push-in starts here
FADE_FROM = 30         # the page starts to come up here
FADE_TO = 62
SUPER = 2              # warp at 2x, then average down


def ease(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def homography(src, dst):
    """3x3 matrix taking four points to four points."""
    rows = []
    for (x, y), (u, v) in zip(src, dst):
        rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u])
        rows.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    _, _, vt = np.linalg.svd(np.asarray(rows, float))
    h = vt[-1].reshape(3, 3)
    return h / h[2, 2]


def warp(image, h_forward, size):
    """Resample image through a forward homography into a canvas of the given size."""
    inverse = np.linalg.inv(h_forward)
    inverse /= inverse[2, 2]
    coefficients = tuple(inverse.flatten()[:8])
    return image.transform(size, Image.PERSPECTIVE, coefficients, Image.BICUBIC)


def polygon_mask(quad, size):
    mask = Image.new('L', size, 0)
    ImageDraw.Draw(mask).polygon([tuple(p) for p in quad], fill=255)
    return mask


def load_quads(path):
    data = json.loads(Path(path).read_text())['frames']
    keys = sorted(int(k) for k in data)
    values = np.array([data[str(k)] for k in keys], float)
    return PchipInterpolator(keys, values, axis=0)


def source_position(frame, last):
    """Where in the clip an output frame lands: a gentle start, easing in to the end."""
    u = min(frame, MOVE_END) / MOVE_END
    return last * (0.28 * u + 0.72 * ease(u))


class Clip:
    def __init__(self, folder):
        self.files = sorted(Path(folder).glob('*.png'))
        self.cache = {}

    def frame(self, index):
        if index not in self.cache:
            self.cache = {k: v for k, v in self.cache.items() if abs(k - index) < 3}
            self.cache[index] = Image.open(self.files[index]).convert('RGB')
        return self.cache[index]

    def at(self, position):
        low = int(np.floor(position))
        high = min(low + 1, len(self.files) - 1)
        mix = position - low
        if mix < 1e-3 or low == high:
            return self.frame(low)
        return Image.blend(self.frame(low), self.frame(high), mix)


# The clip's monitor carries a garbled brand mark on the lower bezel. In panel
# coordinates (0..1 across and down) it sits just under the bottom edge.
LOGO_U = (0.47, 0.64)
LOGO_V = (1.012, 1.068)
LOGO_FROM = 40          # earlier frames show it too small to matter
PATCH = (240, 40)


def erase_logo(source, quad):
    """Fill the mark by blending the bezel on either side of it."""
    unit = [(0, 0), (1, 0), (1, 1), (0, 1)]
    to_source = homography(unit, quad)
    u_lo, u_hi = LOGO_U[0] - 0.05, LOGO_U[1] + 0.05
    to_uv = np.array([[(u_hi - u_lo) / PATCH[0], 0, u_lo],
                      [0, (LOGO_V[1] - LOGO_V[0]) / PATCH[1], LOGO_V[0]], [0, 0, 1]])
    patch_to_source = to_source @ to_uv
    patch = source.transform(PATCH, Image.PERSPECTIVE, tuple((patch_to_source / patch_to_source[2, 2]).flatten()[:8]),
                             Image.BICUBIC)
    data = np.asarray(patch, np.float32)
    left = int(PATCH[0] * 0.05 / (u_hi - u_lo))
    right = PATCH[0] - left
    a, b = data[:, max(left - 6, 0):left].mean(1), data[:, right:right + 6].mean(1)
    ramp = np.linspace(0, 1, right - left)[None, :, None]
    data[:, left:right] = a[:, None] * (1 - ramp) + b[:, None] * ramp
    mask = np.zeros(PATCH[::-1], np.float32)
    mask[3:-3, left:right] = 1
    patch = Image.fromarray(np.clip(data, 0, 255).astype(np.uint8))
    back = np.linalg.inv(patch_to_source)
    back /= back[2, 2]
    coefficients = tuple(back.flatten()[:8])
    fixed = patch.transform(source.size, Image.PERSPECTIVE, coefficients, Image.BICUBIC)
    soft = Image.fromarray((mask * 255).astype(np.uint8)).transform(
        source.size, Image.PERSPECTIVE, coefficients, Image.BILINEAR)
    return Image.composite(fixed, source, soft.filter(ImageFilter.GaussianBlur(2)))


def compose_frame(clip, quads, page, frame, size, grain_rng, view, column):
    width, height = size
    big = (width * SUPER, height * SUPER)
    position = source_position(frame, len(clip.files) - 1)
    source = clip.at(position)
    vx, vy, vw, vh = view or (0, 0, source.width, source.height)
    to_output = np.array([[big[0] / vw, 0, -vx * big[0] / vw], [0, big[1] / vh, -vy * big[1] / vh], [0, 0, 1]])
    quad_src = quads(position)
    if position >= LOGO_FROM:
        source = erase_logo(source, quad_src)
    quad_big = np.array([(to_output @ [x, y, 1])[:2] for x, y in quad_src])

    w = float(ease((frame - ZOOM_FROM) / (MOVE_END - ZOOM_FROM)))
    # Where the page ends up: the whole screen, or (phone cut) its middle column.
    span = big[0] / column
    left = (big[0] - span) / 2
    rect = np.array([[left, 0], [left + span, 0], [left + span, big[1]], [left, big[1]]], float)
    target = quad_big + (rect - quad_big) * w
    h_scene = homography(quad_big, target) @ to_output
    scene = warp(source, h_scene, big)

    alpha = float(ease((frame - FADE_FROM) / (FADE_TO - FADE_FROM)))
    if alpha > 0:
        corners = [(0, 0), (page.width, 0), (page.width, page.height), (0, page.height)]
        screen = warp(page, homography(corners, target), big)
        mask = polygon_mask(target, big).point(lambda v: int(v * alpha))
        # Screens carry the clip's own grain until the very end.
        if w < 1:
            noise = grain_rng.normal(0, 2.2 * (1 - w), (big[1], big[0], 1))
            arr = np.asarray(screen, np.float32) + noise
            screen = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        scene = Image.composite(screen, scene, mask)
    return scene.resize(size, Image.LANCZOS)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('clip')
    parser.add_argument('page')
    parser.add_argument('end')
    parser.add_argument('out')
    parser.add_argument('--quads', default=str(HERE / 'quads.json'))
    parser.add_argument('--size', type=int, nargs=2, default=(1280, 720))
    parser.add_argument('--only', type=int, nargs='*')
    parser.add_argument('--view', type=float, nargs=4, metavar=('X', 'Y', 'W', 'H'),
                        help='part of the source frame shown at the start')
    parser.add_argument('--column', type=float, default=1.0,
                        help='share of the page width that fills the last frame')
    args = parser.parse_args()
    size = tuple(args.size)
    clip = Clip(args.clip)
    quads = load_quads(args.quads)
    page = Image.open(args.page).convert('RGB')
    end = Image.open(args.end).convert('RGB')
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(5)
    for frame in args.only if args.only else range(FRAMES):
        if frame >= MOVE_END:
            image = end
        else:
            image = compose_frame(clip, quads, page, frame, size, rng, args.view, args.column)
        image.save(out / f'{frame:03d}.png')
    print('composed', out)


if __name__ == '__main__':
    main()
