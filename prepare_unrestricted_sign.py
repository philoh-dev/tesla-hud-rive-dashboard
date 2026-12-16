"""Rasterize the supplied unrestricted-speed SVG for smooth Rive playback."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'assets/unrestricted-speed.svg'
OUTPUT = ROOT / 'assets/optimized/unrestricted-speed.png'
SIZE = 432
SUPERSAMPLE = 4


def main():
    svg = ET.parse(SOURCE).getroot()
    x0, y0, width, height = (float(value) for value in svg.get('viewBox').split())
    factor = SIZE * SUPERSAMPLE / width
    canvas = Image.new('RGBA', (SIZE * SUPERSAMPLE, SIZE * SUPERSAMPLE))
    draw = ImageDraw.Draw(canvas)

    def bounds(cx, cy, radius):
        return ((cx - radius - x0) * factor,
                (cy - radius - y0) * factor,
                (cx + radius - x0) * factor,
                (cy + radius - y0) * factor)

    for element in svg:
        kind = element.tag.rsplit('}', 1)[-1]
        if kind == 'circle':
            cx, cy = float(element.get('cx')), float(element.get('cy'))
            radius = float(element.get('r'))
            stroke = element.get('stroke')
            thickness = float(element.get('stroke-width', '0'))
            fill = element.get('fill', 'none')
            if fill != 'none':
                if stroke:
                    draw.ellipse(bounds(cx, cy, radius + thickness / 2), fill=stroke)
                    draw.ellipse(bounds(cx, cy, radius - thickness / 2), fill=fill)
                else:
                    draw.ellipse(bounds(cx, cy, radius), fill=fill)
            elif stroke:
                ring = Image.new('RGBA', canvas.size)
                ring_draw = ImageDraw.Draw(ring)
                ring_draw.ellipse(bounds(cx, cy, radius + thickness / 2), fill=stroke)
                ring_draw.ellipse(bounds(cx, cy, radius - thickness / 2), fill=(0, 0, 0, 0))
                canvas.alpha_composite(ring)
                draw = ImageDraw.Draw(canvas)
        elif kind == 'path':
            values = [float(value) for value in re.findall(r'-?\d+(?:\.\d+)?', element.get('d'))]
            if len(values) != 4:
                raise ValueError(f'Unsupported SVG path: {element.get("d")}')
            points = [((values[i] - x0) * factor, (values[i + 1] - y0) * factor)
                      for i in (0, 2)]
            draw.line(points, fill=element.get('stroke'),
                      width=round(float(element.get('stroke-width')) * factor))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.resize((SIZE, SIZE), Image.Resampling.LANCZOS).save(OUTPUT, optimize=True)


if __name__ == '__main__':
    main()
