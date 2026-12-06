"""Pixel glyphs for repository and activity totals."""
from math import cos, pi, sin
from PIL import Image, ImageDraw


def glyph(kind, color):
    icon = Image.new("RGBA", (24,24))
    d = ImageDraw.Draw(icon)
    if kind == "stars":
        points = []
        for i in range(10):
            a, r = i * pi/5 - pi/2, 10 if i % 2 == 0 else 4.7
            points.append((round(11+r*cos(a)),round(12+r*sin(a))))
        d.line(points+points[:1], fill=color, width=2)
    elif kind == "repos":
        d.rectangle((4,3,19,19), outline=color, width=2)
        d.line((8,4,8,16), fill=color)
        d.line((4,16,18,16), fill=color, width=2)
        d.line((13,6,16,6), fill=color)
        d.line((4,20,19,20), fill=color)
    else:
        for row in range(3):
            for col in range(3):
                x, y = 3+col*6, 4+row*6
                d.rectangle((x,y,x+3,y+3), fill=color if col+row>=2 else "#797b8e")
    return icon
