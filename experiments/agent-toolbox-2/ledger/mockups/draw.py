"""Mock-ups for the ledger note, in the desktop's own colours and face. Every
number and name in them is invented; the photograph is a published screenshot
of Develop in this repository. Nothing here is built.
  python draw.py <develop screenshot 1680x1050> <out folder>"""
import random
import sys

from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1:]
BG, PANEL, RAISED, CONTROL = "#0b0b0c", "#111112", "#171718", "#1e1e20"
LINE, LINE2, INK, INK2, INK3 = "#232326", "#37373c", "#e9e6de", "#a19f98", "#807e77"
ACCENT, OK, WARN, BAD, INFO, PLANE = "#e6b450", "#a9c779", "#f08a4b", "#e5604c", "#8ab4e8", "#55d6c4"


def font(size, weight="Regular"):
    f = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", size)
    try:
        f.set_variation_by_name(weight)
    except OSError:
        pass
    return f


S, M, B, H = font(12), font(14), font(14, "SemiBold"), font(11, "SemiBold")


def text(d, x, y, s, fill=INK, f=M, right=False):
    d.text((x - d.textlength(s, font=f) if right else x, y), s, fill=fill, font=f)


def head(d, x, y, s, fill=INK3):
    for ch in s:
        d.text((x, y), ch, fill=fill, font=H)
        x += d.textlength(ch, font=H) + 1.6


def switch(d, x, y, on=True):
    d.rectangle([x, y, x + 13, y + 13], outline=LINE2 if not on else ACCENT)
    if on:
        d.rectangle([x + 3, y + 3, x + 10, y + 10], fill=ACCENT)


def hatch(d, box, colour):
    x0, y0, x1, y1 = box
    for k in range(x0 - (y1 - y0), x1, 5):
        a, b = max(k, x0), min(k + (y1 - y0), x1)
        if a < b:
            d.line([a, y0 + a - k, b, y0 + b - k], fill=colour)
    d.rectangle(box, outline=colour)


def changes():
    im = Image.open(src).convert("RGB")
    photo = im.copy()
    d = ImageDraw.Draw(im)
    # Canvas: one square tick for each change.
    random.seed(4)
    body = photo.crop((54, 130, 1322, 976)).convert("L")
    ticks = []
    while len(ticks) < 150:
        x, y = random.randint(90, 1290), random.randint(150, 950)
        box = body.crop((max(0, x - 84), max(0, y - 160), x - 24, y - 100))
        if box.width and max(box.tobytes() or [0]) > 40:
            ticks.append((x, y))
    for i, (x, y) in enumerate(ticks):
        seen = i % 5 != 0
        c = INK3 if seen else ACCENT
        r = 3 if seen else 4
        d.rectangle([x - r, y - r, x + r, y + r], outline=c)
    hatch(d, (1218, 440, 1246, 466), INFO)
    d.rectangle([232, 372, 318, 408], outline=ACCENT, width=2)
    d.rectangle([54, 80, 1322, 129], fill=BG)
    x = 66
    for c, s in ((ACCENT, "not yet on your screen at full size"), (INK3, "seen"), (INFO, "generated")):
        (hatch(d, (x, 98, x + 11, 109), c) if s == "generated" else d.rectangle([x, 98, x + 11, 109], outline=c))
        text(d, x + 18, 96, s, INK2, S)
        x += 34 + int(d.textlength(s, font=S))
    text(d, 1310, 96, "N  next unseen place     \\  without this change     X  turn down", INK3, S, True)
    # Panel.
    d.rectangle([1333, 44, 1680, 1025], fill=PANEL)
    head(d, 1348, 56, "ADJUST")
    head(d, 1414, 56, "LAYERS")
    head(d, 1480, 56, "CHANGES · 187", INK)
    d.line([1480, 78, 1582, 78], fill=ACCENT, width=2)
    d.line([1333, 80, 1680, 80], fill=LINE)
    y = 92
    head(d, 1348, y, "SINCE YOU LAST LOOKED")
    text(d, 1652, y - 2, "all on", INK3, S, True)
    text(d, 1348, y + 20, "187 changes by your agent, in 6 kinds", INK, B)
    text(d, 1348, y + 41, "30 places have not been on your screen", INK2)
    text(d, 1348, y + 59, "at full size since they changed", INK2)
    d.rectangle([1348, y + 84, 1652, y + 112], outline=ACCENT, fill=CONTROL)
    text(d, 1360, y + 89, "Walk the 30 places", INK, B)
    text(d, 1640, y + 90, "about 2 minutes", INK3, S, True)
    y += 128
    head(d, 1348, y, "KIND")
    text(d, 1552, y - 1, "light moved", INK3, S, True)
    text(d, 1620, y - 1, "seen", INK3, S, True)
    y += 20
    rows = [
        ("Dust dots cleared", "163", 0.10, "139", True, None),
        ("Glint discs held to their plane", "12", 0.42, "9", True, None),
        ("Legs lifted from the ground", "6", 0.65, "4", True, "sel"),
        ("Tone of the whole picture", "4", 1.00, "all", True, None),
        ("Relief measured again", "1", 0.03, "all", True, None),
        ("Antenna tip, generated", "1", 0.01, "no", True, "gen"),
    ]
    for name, n, light, seen, on, mark in rows:
        if mark == "sel":
            d.rectangle([1334, y, 1679, y + 40], fill=RAISED)
            d.rectangle([1334, y, 1336, y + 40], fill=ACCENT)
        d.line([1348, y, 1652, y], fill=LINE)
        text(d, 1348, y + 4, name, INFO if mark == "gen" else INK)
        text(d, 1348, y + 22, n + (" change" if n == "1" else " changes"), INK3, S)
        w = int(70 * light)
        (hatch(d, (1482, y + 27, 1492, y + 34), INFO) if mark == "gen" else d.rectangle([1482, y + 28, 1482 + max(w, 1), y + 33], fill=INK2))
        text(d, 1620, y + 20, seen, WARN if seen == "no" else INK2, S, True)
        switch(d, 1638, y + 19, on)
        y += 41
    d.line([1348, y, 1652, y], fill=LINE)
    # The chosen kind.
    y += 12
    head(d, 1348, y, "LEGS LIFTED FROM THE GROUND · 6")
    y += 20
    cells = [((232, 372, 318, 408), "most"), ((690, 176, 776, 212), "typical"), ((1186, 700, 1240, 723), "oddest")]
    for i, (box, label) in enumerate(cells):
        x = 1348 + i * 103
        a = photo.crop(box).resize((97, 41), Image.LANCZOS)
        im.paste(a.point(lambda v: int(v * 0.55)), (x, y))
        im.paste(a, (x, y + 43))
        d.rectangle([x, y, x + 96, y + 83], outline=ACCENT if i == 0 else LINE2)
        text(d, x, y + 87, label, INK2, S)
    y += 108
    text(d, 1348, y, "before above, after below; one light for all", INK3, S)
    y += 20
    text(d, 1348, y, "Says: skin at the leg nearer its sharp plane;", INK2, S)
    text(d, 1348, y + 15, "ground stays exact black", INK2, S)
    text(d, 1348, y + 33, "Checked: 0.61 to 0.94 of the plane's light", INK2, S)
    text(d, 1348, y + 48, "Would be wrong if: the outline moves", INK2, S)
    y += 70
    for i, (s, w) in enumerate((("Keep these 6", 100), ("Turn down", 84), ("Hold here", 84))):
        x = 1348 + sum((100, 84, 84)[:i]) + i * 9
        d.rectangle([x, y, x + w, y + 26], outline=LINE2, fill=CONTROL)
        text(d, x + 10, y + 5, s, INK, S)
    y += 40
    d.line([1348, y, 1652, y], fill=LINE)
    head(d, 1348, y + 10, "YOUR RULES")
    text(d, 1652, y + 8, "7 hold · 1 set aside", OK, S, True)
    text(d, 1348, y + 28, "You turned down 3 that dimmed glints.", INK2, S)
    text(d, 1348, y + 43, "Make it a rule: glints keep 95 % ?", INK, S)
    text(d, 1652, y + 43, "YES   NO", ACCENT, S, True)
    # Foot: time, one tick a change.
    d.rectangle([0, 980, 1332, 1050], fill=BG)
    d.line([0, 984, 1332, 984], fill=LINE)
    head(d, 16, 994, "TIME")
    for x0, x1, who in ((70, 120, "you"), (132, 560, "agent, first look"), (572, 606, "you"), (618, 1190, "agent, dust and legs"), (1202, 1300, "agent, antenna")):
        mine = who == "you"
        d.line([x0, 1016, x1, 1016], fill=ACCENT if mine else LINE2, width=2)
        for x in range(x0, x1, 9 if not mine else 14):
            d.line([x, 1008 if x % 7 else 1002, x, 1014], fill=ACCENT if mine else INK3)
        text(d, x0, 1022, who, ACCENT if mine else INK3, S)
    d.line([1300, 990, 1300, 1036], fill=INK)
    text(d, 1308, 992, "now", INK, S)
    d.rectangle([1333, 1026, 1680, 1050], fill=BG)
    text(d, 1660, 1031, "9504 × 6336 · 187 changes · head signed by this PC", INK3, S, True)
    im.save(f"{out}/changes.png", optimize=True)


def trust():
    im = Image.new("RGB", (1000, 470), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([20, 20, 560, 450], fill=PANEL, outline=LINE2)
    head(d, 40, 38, "WORK BY SOMEONE YOU HAVE NOT TRUSTED")
    text(d, 40, 62, "The picture is open. Nothing here has run.", INK, B)
    rows = [
        ("Signed by", "a key you have not met", WARN),
        ("Says its name is", "“moth-bench”; not checked", INK2),
        ("Fingerprint", "SHA256:SIgk yMUY 3pQe 71Vd", INK2),
        ("Also contains", "work by 1 other key", INK2),
        ("Changes", "41; 38 of them this Strehl can make by itself", INK),
        ("Needs its own code", "3, all glint discs; shown now from kept pixels", INK),
        ("Generated", "none", INK2),
        ("Spot check", "20 of 20 places remade here, equal", OK),
    ]
    y = 96
    for a, b, c in rows:
        d.line([40, y, 540, y], fill=LINE)
        text(d, 40, y + 7, a, INK3, S)
        text(d, 200, y + 6, b, c)
        y += 31
    d.line([40, y, 540, y], fill=LINE)
    text(d, 40, y + 12, "Trusting lets this author's code run on this PC, with your rights.", INK2, S)
    text(d, 40, y + 28, "You can take it back. It does not say that the picture is good.", INK2, S)
    d.rectangle([40, y + 54, 270, y + 82], fill=CONTROL, outline=LINE2)
    text(d, 54, y + 59, "Go on without its code", INK, B)
    d.rectangle([282, y + 54, 540, y + 82], fill=CONTROL, outline=ACCENT)
    text(d, 296, y + 59, "Trust the author, as", INK, B)
    text(d, 432, y + 59, "name…", INK3)
    d.rectangle([590, 20, 980, 450], fill=PANEL, outline=LINE2)
    head(d, 610, 38, "WHAT THE FILE WILL SAY")
    y = 66
    rows = (("Captured", "31.12 %", INK), ("Set to black by the ground key", "68.34 %", INK2), ("Taken from elsewhere in the picture", "0.27 %", INK), ("Taken from other light", "0.25 %", INK), ("Generated", "0.02 %", INFO))
    for i, (a, b, c) in enumerate(rows):
        d.line([610, y, 960, y], fill=LINE)
        text(d, 610, y + 7, a, c)
        text(d, 960, y + 7, b, c, right=True)
        y += 32
    d.line([610, y, 960, y], fill=LINE)
    switch(d, 610, y + 16, True)
    text(d, 634, y + 14, "Keep what was under them in the file", INK)
    text(d, 634, y + 33, "0.7 MB more; anyone can take the edits off", INK3, S)
    switch(d, 610, y + 62, True)
    text(d, 634, y + 60, "Mark on the plate", INK)
    text(d, 634, y + 79, "always on while anything is generated", INK3, S)
    # The plate mark, beside a scale bar.
    d.rectangle([610, y + 108, 960, y + 180], fill="#000000", outline=LINE)
    d.rectangle([790, y + 146, 930, y + 149], fill=INK)
    text(d, 842, y + 126, "1 mm", INK, S)
    hatch(d, (630, y + 138, 642, y + 150), INK)
    text(d, 650, y + 137, "part generated", INK, S)
    im.save(f"{out}/trust-and-export.png", optimize=True)


changes()
trust()
