"""Render-check the live LED accent in both themes."""
import os
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / 'designs/model-y-juniper-stealth-grey'
OUTPUT = ROOT / 'build/ambient-led-validation'


def capture(cli, name, dark, available, color='FF30D5C8', brightness=100, gear=4):
    path = OUTPUT / f'{name}.png'
    subprocess.run([cli, str(PROJECT), f'--screenshot={path}',
                    '--viewport=1800x1080', '--fit=layout', '--advance=35',
                    f'--data=gear={gear}', f'--data=darkMode={str(dark).lower()}',
                    f'--data=ambientLightingAvailable={str(available).lower()}',
                    f'--data=ambientLightingColor={color}',
                    f'--data=ambientLightingBrightness={brightness}'],
                   check=True, stdout=subprocess.DEVNULL)
    return Image.open(path).convert('RGB')


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    local = ROOT / '.tooling' / ('rive.exe' if os.name == 'nt' else 'rive')
    cli = str(local) if local.exists() else shutil.which('rive')
    if not cli:
        raise SystemExit('Install Rive CLI or set the local .tooling/rive executable.')
    for theme, dark in (('dark', True), ('light', False)):
        off = capture(cli, theme + '-off', dark, False)
        on = capture(cli, theme + '-on', dark, True)
        # Text and icons above the accent stay exactly on the theme backdrop.
        assert ImageChops.difference(off.crop((0, 0, 1800, 1030)),
                                     on.crop((0, 0, 1800, 1030))).getbbox() is None
        assert on.getpixel((20, 1060)) != off.getpixel((20, 1060))
        # The power rail remains visible beneath the LED line.
        assert on.getpixel((20, 1072)) == off.getpixel((20, 1072))
        parked = capture(cli, theme + '-park', dark, True, gear=1)
        for y in (1060, 1072):
            assert parked.getpixel((20, y)) == on.getpixel((20, y)), \
                f'{theme} Park LED differs from Drive at y={y}'
        print(f'{theme}: LED visible; upper footer and power rail preserved')
    dim = capture(cli, 'dark-brightness-zero', True, True, brightness=0)
    assert ImageChops.difference(dim, Image.open(OUTPUT / 'dark-on.png').convert('RGB')).getbbox() is None
    red = capture(cli, 'dark-red', True, True, color='FFFF0000')
    assert red.getpixel((20, 1060)) != dim.getpixel((20, 1060))
    print('live ambient color changes the LED; brightness does not')


if __name__ == '__main__':
    main()
