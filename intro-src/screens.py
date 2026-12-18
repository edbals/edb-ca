#!/usr/bin/env python3
"""Screenshot the monitor contents with headless Chrome.

The left screen is the real intro page (public/intro/index.html) in its first
state, so the last rendered frame matches the live terminal it dissolves into.
The right screen is quotes.html.

    python3 intro-src/screens.py            # writes intro-src/build/screens/
"""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
INTRO_PAGE = HERE.parent / 'public' / 'intro' / 'index.html'
OUT = HERE / 'build' / 'screens'
CHROME = os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')

CLOCK = '08:27:20'
# Desktop viewport the landscape cut's last frame reproduces.
DESKTOP = (1920, 1080)
# Phone viewport for the portrait cut: 375x812 at 1.6x is the 600x1298 video.
PHONE = (375, 812)
# A 16:9 screen as tall as the phone viewport; the phone layout sits in its middle.
WIDE_PHONE = (1444, 812)

# Freeze the page in its empty-command-line state.
FREEZE = '#gl,.vig,.ctl,#ptr,#ring{display:none!important}.caret{animation:none!important}'
# Keep the phone layout in a centre column; strip, news band and status bar run full width.
CENTRE_COLUMN = (
    '#stage{font-size:.78rem!important}'
    f'.gut{{padding-left:calc(50vw - {PHONE[0] / 2 - 16}px)!important;'
    f'padding-right:calc(50vw - {PHONE[0] / 2 - 16}px)!important}}'
)


def frozen_intro(extra_css=''):
    html = INTRO_PAGE.read_text(encoding='utf-8')
    html, scripts = re.subn(r'<script>.*?</script>', '', html, flags=re.S)
    html, clocks = re.subn(r'<span id="clock"></span>', f'<span id="clock">{CLOCK}</span>', html)
    if scripts != 1 or clocks != 1:
        raise SystemExit('public/intro/index.html changed shape; update screens.py')
    return html.replace('</head>', f'<style>{FREEZE}{extra_css}</style></head>')


def screenshot(page, target, size, scale, profile):
    target.unlink(missing_ok=True)
    subprocess.run(
        [CHROME, '--headless=new', '--hide-scrollbars', '--no-first-run', f'--user-data-dir={profile}',
         f'--window-size={size[0]},{size[1]}', f'--force-device-scale-factor={scale}',
         '--virtual-time-budget=8000', f'--screenshot={target}', page.as_uri()],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120,
    )
    if not target.exists():
        raise SystemExit(f'Chrome did not write {target}')


def ffmpeg(source, target, video_filter):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(source), '-vf', video_filter,
                    '-frames:v', '1', str(target)], check=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='intro-screens-'))
    try:
        profile = work / 'profile'
        pages = {
            'desktop': frozen_intro(),
            'wide-phone': frozen_intro(CENTRE_COLUMN),
        }
        for name, html in pages.items():
            (work / f'{name}.html').write_text(html, encoding='utf-8')

        screenshot(work / 'desktop.html', OUT / 'left-desk.png', DESKTOP, 4 / 3, profile)
        screenshot(work / 'wide-phone.html', OUT / 'left-desk-portrait.png', WIDE_PHONE, 2.4, profile)
        screenshot(HERE / 'quotes.html', OUT / 'right.png', DESKTOP, 4 / 3, profile)

        # The exact frames each cut has to end on, at video resolution.
        ffmpeg(OUT / 'left-desk.png', OUT / 'end-desk.png', 'scale=1280:720:flags=lanczos')
        ffmpeg(OUT / 'left-desk-portrait.png', OUT / 'end-desk-portrait.png',
               'scale=-1:1298:flags=lanczos,crop=600:1298')
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f'screens written to {OUT}')


if __name__ == '__main__':
    main()
