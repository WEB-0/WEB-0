"""Draw the four woven motifs inside proportional language bands."""
from functools import lru_cache

from PIL import Image, ImageDraw


def mix(first, second, amount):
    return tuple(round(a + (b - a) * amount) for a, b in zip(first, second))


@lru_cache(maxsize=4)
def motif_tile(index):
    # A repeating mask keeps every stitch on the pixel grid.
    tile = Image.new("L", (32, 26))
    d = ImageDraw.Draw(tile)
    if index == 0:  # Curling cloud
        d.line([(3,17),(2,16),(2,13),(5,10),(9,10),(9,8),(12,5),(16,5),
                (18,7),(18,9),(22,9),(25,12),(25,15),(23,17),(10,17),
                (8,15),(9,13),(14,13)], fill=205, width=2)
        d.line([(12,10),(14,8),(16,9),(16,11)], fill=160)
        d.line([(20,20),(25,20),(27,18)], fill=140)
    elif index == 1:  # Five-petal plum blossom
        for cx, cy in [(15,7),(21,11),(19,17),(12,17),(9,11)]:
            d.ellipse((cx-3,cy-3,cx+3,cy+3), fill=178)
        d.ellipse((12,10,18,16), fill=160)
        for px, py in [(15,10),(12,12),(18,12),(13,15),(17,15)]:
            d.point((px,py), fill=35)
        d.rectangle((14,12,16,14), fill=255)
        d.line([(4,21),(6,20),(8,20)], fill=140)
    elif index == 2:  # Diamond lattice with small centered lozenges
        for cx in (0,16,32):
            cy = 2 if cx == 16 else 15
            for oy in (cy-26,cy,cy+26):
                d.line([(cx,oy-12),(cx+15,oy),(cx,oy+12),(cx-15,oy),(cx,oy-12)], fill=170)
                d.polygon([(cx,oy-3),(cx+4,oy),(cx,oy+3),(cx-4,oy)], fill=200)
    else:  # Nested ripples
        for cx, cy in ((0,15),(32,15),(16,28),(16,2)):
            for r in (5,10,15):
                d.arc((cx-r,cy-r,cx+r,cy+r), 207, 333, fill=180, width=1)
    return tile


def fabric(width, height, color, variant):
    # Draw on a separate band so a seam or motif cannot cross a language boundary.
    band = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(band)
    if width < 13:
        draw.rectangle((0,0,width-1,height-1), fill=color)
        return band

    base = tuple(bytes.fromhex(color[1:]))
    shadow = mix(base, (31,32,49), .32)
    highlight = mix(base, (255,238,202), .28)
    thread = mix(base, (255,244,212), .70)
    seam = mix(base, (38,33,43), .53)
    sx = width * (3 if variant % 2 else 2) // 5
    sy = height * (3 if variant % 2 else 2) // 5
    patches = [(0,0,sx,height,.45),(sx,0,width,sy,.81),(sx,sy,width,height,.63)]
    for x0, y0, x1, y1, tone in patches:
        # Small discrete tonal steps echo the silk gradation in the lanterns.
        for y in range(y0, y1):
            strength = round((tone - .24 * (y-y0)/max(1,y1-y0-1)) * 14) / 14
            draw.line((x0,y,x1-1,y), fill=mix(shadow,highlight,strength))

    tile = motif_tile(variant)
    for row, y in enumerate(range(-9, height, tile.height)):
        offset = 0 if variant in (2,3) else row % 2 * 16
        for x in range(-32 + offset,width,tile.width):
            band.paste(thread, (x,y,x+tile.width,y+tile.height), tile)

    for x0,y0,x1,y1,_ in patches:
        draw.line((x0,y0,x1-1,y0), fill=seam)
        draw.line((x0,y0,x0,y1-1), fill=seam)
        for x in range(x0+3,x1-2,7):
            draw.line((x,y0+2,x+2,y0+2), fill=highlight)
        if x1-x0 >= 4:
            for y in range(y0+4,y1-2,7):
                draw.line((x0+2,y,x0+2,y+2), fill=highlight)
    return band
