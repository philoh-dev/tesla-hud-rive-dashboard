#!/usr/bin/env python3
"""Render the approved dashboard at narrow, native, and wide widths."""
import os
import shutil
import subprocess

from PIL import Image
from generate import ROOT


def main():
    output = ROOT / 'build' / 'layout-validation'
    output.mkdir(parents=True, exist_ok=True)
    local = ROOT / '.tooling' / ('rive.exe' if os.name == 'nt' else 'rive')
    cli = os.environ.get('RIVE_CLI') or (str(local) if local.exists() else shutil.which('rive'))
    if not cli:
        raise SystemExit('Install Rive CLI or set RIVE_CLI.')
    project = ROOT / 'designs' / 'model-y-juniper-stealth-grey'

    def has_content(image, box, threshold=32):
        crop = image.crop(box).convert('RGB')
        return any(max(pixel) > threshold for pixel in crop.get_flattened_data())

    for width, height in ((1440, 1080), (1800, 1080), (2340, 1080), (3120, 1440)):
        boundary = round(width * 2 / 3)
        for gear in (1, 4):
            path = output / f'{width}x{height}-gear-{gear}.png'
            result = subprocess.run([
                cli, str(project), f'--screenshot={path}',
                f'--viewport={width}x{height}', '--fit=layout',
                f'--data=gear={gear}', '--data=egoSpeed=130',
                '--data=adasOn=true', '--data=darkMode=true', '--advance=35',
            ], capture_output=True, text=True)
            if result.returncode:
                raise RuntimeError(result.stdout + result.stderr)
            image = Image.open(path)
            assert has_content(image, (0, round(height * .28), boundary, round(height * .85))), \
                f'road scene missing from left pane at {width}px, gear {gear}'
            assert has_content(image, (boundary, 0, width, round(height * .3))), \
                f'speed-limit sign missing from right pane at {width}px, gear {gear}'
            assert has_content(image, (0, height - 100, width, height)), \
                f'footer missing at {width}px, gear {gear}'
            if gear == 4:
                assert has_content(image, (boundary, round(height * .38), width, round(height * .75))), \
                    f'current speed missing from right pane at {width}px'
                # Check the two-digit anchor at the logical app viewport.
                if (width, height) == (2340, 1080):
                    rgb = image.convert('RGB')
                    speed_pixels = [(x, y) for y in range(430, 660)
                                    for x in range(boundary, 2160)
                                    if min(rgb.getpixel((x, y))) > 220]
                    assert speed_pixels, 'speed digits missing at S26 Ultra layout size'
                    vertical_center = (min(y for _, y in speed_pixels) +
                                       max(y for _, y in speed_pixels)) / 2
                    assert abs(vertical_center - height / 2) <= 8, \
                        f'speed digits are {vertical_center - height / 2:.1f}px off vertical center'
                    unit_pixels = [(x, y) for y in range(580, 665)
                                   for x in range(2140, width - 30)
                                   if (lambda r, g, b: 120 < r < 220 and r <= g <= b and b - g < 15)
                                   (*rgb.getpixel((x, y)))]
                    sign_pixels = [(x, y) for y in range(40, 300)
                                   for x in range(2050, width)
                                   if (lambda r, g, b: r > 150 and g < 75 and b < 75)
                                   (*rgb.getpixel((x, y)))]
                    assert unit_pixels and sign_pixels, 'unit or speed-limit sign missing'
                    assert abs(max(x for x, _ in unit_pixels) - max(x for x, _ in sign_pixels)) <= 5, \
                        'speed unit and sign have different right insets'
    print('Rive split layout passed at four viewports, including S26 Ultra logical 2340 x 1080, in Park and Drive.')


if __name__ == '__main__':
    main()
