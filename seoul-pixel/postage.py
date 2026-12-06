"""Scene signage and postal stationery for feature, release and merged-PR records."""
from PIL import Image, ImageDraw, ImageOps


def fit_text(draw, value, font, width):
    if draw.textlength(value, font=font) <= width:
        return value
    while value and draw.textlength(value + "…", font=font) > width:
        value = value[:-1]
    return value + "…"


FOCUS = {"gwanghwamun": .53, "jongno": .55, "yeouido": .54, "namsan": .78, "seochon": .16}
# Pavement or path in the foreground, leaving each district's landmark visible.
SIGN = {"gwanghwamun": (984, 315), "jongno": (46, 310), "yeouido": (281, 319),
        "namsan": (973, 314), "seochon": (41, 314)}


def storefront(card, theme, feature, small, medium):
    if not feature:
        return
    x,y = SIGN[theme]
    d = ImageDraw.Draw(card)
    w = min(268, max(170, round(d.textlength(feature["name"], font=medium)) + 36))
    def rect(coords, fill):
        x0,y0,x1,y1 = coords
        d.rectangle((x+x0,y+y0,x+x1,y+y1),fill)
    # Timber legs, brass fittings, and a green painted shop board.
    d.polygon([(x+5,y+8),(x+w-5,y+8),(x+w+10,y+87),(x+w+3,y+87)],fill="#42353a")
    rect((6,64,13,91),"#563d39")
    rect((w-14,64,w-7,91),"#563d39")
    rect((6,73,8,90),"#a7744d")
    rect((w-14,73,w-12,90),"#a7744d")
    rect((1,4,w,72),"#3b2d31")
    rect((0,1,w-2,68),"#a9754e")
    rect((1,1,w-3,3),"#dba56e")
    rect((5,6,w-7,64),"#354944")
    rect((9,10,w-11,11),"#59665a")
    rect((10,60,w-12,61),"#657162")
    for pin_x in (7,w-10):
        rect((pin_x,5,pin_x+1,6),"#f0ce93")
    d.text((x+15,y+14),"Featured",font=small,fill="#d9bb8b",anchor="lt")
    d.text((x+15,y+35),fit_text(d,feature["name"],medium,w-32),font=medium,fill="#fff3d6",anchor="lt")


def draw_mail(card, scene, theme, release, mail, joined, small, medium):
    x,y,w,h = 705,801,518,176
    ink, red, teal = "#41444a", "#995244", "#597471"
    postcard = Image.new("RGB",(w,h),"#e6d7bb")
    d=ImageDraw.Draw(postcard)
    # Antique airmail edge. The postmark carries the real merge date.
    for xx in range(-10,w,32):
        for yy in (0,h-5):
            d.polygon([(xx,yy+4),(xx+5,yy),(xx+13,yy),(xx+8,yy+4)],fill=red)
            d.polygon([(xx+16,yy+4),(xx+21,yy),(xx+29,yy),(xx+24,yy+4)],fill=teal)
    if mail:
        repo = mail["repository"]
        heading = "Sent to" if mail["external"] else "Merged PR"
        d.text((16,22),heading,font=small,fill=red,anchor="lt")
        owner = repo["nameWithOwner"].split("/")[0]
        d.text((16,49),fit_text(d,owner+" /",small,243),font=small,fill=ink,anchor="lt")
        d.text((16,72),fit_text(d,repo["name"],medium,247),font=medium,fill=ink,anchor="lt")
        d.line((16,107,258,107),fill="#b7a890")
        d.text((16,130),f'#{mail["number"]}',font=small,fill=ink,anchor="lt")
        d.text((259,130),mail["mergedAt"][:10],font=small,fill=teal,anchor="rt")
    else:
        d.text((16,39),"On GitHub since",font=small,fill=ink,anchor="lt")
        d.text((16,76),joined,font=medium,fill=teal,anchor="lt")
    for yy in range(12,h-13,6):
        d.line((273,yy,273,yy+2),fill="#b4a48d")

    sw,sh = 220,145
    stamp=Image.new("RGBA",(sw,sh),"#fbefd4")
    sd=ImageDraw.Draw(stamp)
    cx=round(scene.width*FOCUS[theme])
    crop=scene.crop((max(0,cx-230),0,min(scene.width,cx+230),scene.height))
    miniature=ImageOps.fit(crop,(90,64),method=Image.Resampling.LANCZOS)
    gray=ImageOps.posterize(ImageOps.grayscale(miniature),3)
    stamp.paste(ImageOps.colorize(gray,"#344d59","#f6e9cb",mid="#9d9d86"),(10,10))
    sd.rectangle((9,9,100,74),outline=ink)
    sd.text((111,15),"Release" if release else "SEOUL",font=small,fill=red,anchor="lt")
    if release:
        tag=release["tagName"]
        tag_font=medium if sd.textlength(tag,font=medium)<=sw-122 else small
        sd.text((111,43),fit_text(sd,tag,tag_font,sw-119),font=tag_font,fill=ink,anchor="lt")
        name_font = small if sd.textlength(release["name"], font=small) <= sw-20 else small.font_variant(size=13)
        sd.text((10,88),fit_text(sd,release["name"],name_font,sw-20),font=name_font,fill=ink,anchor="lt")
        sd.text((10,115),release["publishedAt"][:10],font=small,fill=red,anchor="lt")
    else:
        sd.text((10,94),theme.capitalize(),font=medium,fill=ink,anchor="lt")
    for xx in range(7,sw,12):
        for yy in (0,sh-1):
            sd.ellipse((xx-3,yy-3,xx+3,yy+3),fill=(0,0,0,0))
    for yy in range(7,sh,12):
        for xx in (0,sw-1):
            sd.ellipse((xx-3,yy-3,xx+3,yy+3),fill=(0,0,0,0))
    postcard.paste(stamp,(285,16),stamp)
    card.paste(postcard,(x,y))
