"""A drawing of what a person would see: the look as a tool with its handles. Not a working screen.
    python make-panel.py"""
from PIL import Image, ImageDraw, ImageFont
P = Image.open('pictures/jewel-opened.jpg').resize((900, 1350), Image.LANCZOS)
im = Image.new('RGB', (1500, 1350), (20, 21, 22)); im.paste(P, (0, 0)); d = ImageDraw.Draw(im)
f = lambda s, b=False: ImageFont.truetype('C:/Windows/Fonts/' + ('seguisb.ttf' if b else 'segoeui.ttf'), s)
ink, dim, rule, gold = (226, 226, 222), (150, 152, 150), (70, 72, 72), (214, 178, 90)
x, w = 940, 520
d.text((x, 40), 'Opened', font=f(44, True), fill=ink)
d.text((x, 100), 'Shows a dark animal by its own surface.', font=f(26), fill=dim)
d.line((x, 150, x + w, 150), fill=rule, width=2)
rows = [('Even', 'large differences of light, halved', 0.5, '50 %'), ('Crisp', 'fine detail, as captured', 0.5, '100 %'), ('Flash', 'how far a glint stands out', 0.5, '50 %'),
        ('Level', 'where the skin sits below white', 0.42, '5 %'), ('Top', 'where bright begins to roll off', 0.9, '90 %')]
y = 185
for name, says, at, val in rows:
    d.text((x, y), name, font=f(32, True), fill=ink)
    d.text((x + w, y + 4), val, font=f(28), fill=ink, anchor='ra')
    d.text((x, y + 44), says, font=f(23), fill=dim)
    d.line((x, y + 98, x + w, y + 98), fill=rule, width=4)
    d.rectangle((x + at * w - 7, y + 82, x + at * w + 7, y + 114), fill=gold)
    y += 158
d.line((x, y, x + w, y), fill=rule, width=2)
for k, v in (('Light', 'tone: colour kept, hottest cores paler'), ('Found from', 'where some plane was sharp'), ('Written down', 'the skin\'s usual level, 8.8 stops down')):
    y += 22; d.text((x, y), k, font=f(23), fill=dim); d.text((x + w, y), v, font=f(23), fill=ink, anchor='ra'); y += 24
im.save('pictures/jewel-panel.png')
