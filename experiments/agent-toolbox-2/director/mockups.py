"""Draws the three mock-ups of the note from the probes' own pictures and numbers. Not product code; no Strehl is started.

    python -B mockups.py PROBE_OUT_DIR HTML_DIR        then render each page with a headless browser

The figures on the screens are the probes' where a probe gave one; the rest (minutes, words) is drawn, not measured.
"""
import base64
import io
import json
import pathlib
import sys

from PIL import Image

CSS = """
*{box-sizing:border-box;border-radius:0}body{margin:0;background:#10141c;color:#c8c6be;font:14px/1.45 'Segoe UI'}
.mono{font-family:Consolas,monospace}.mut{color:#8d96a2}.acc{color:#e6b450}.am{color:#df9c63}.gr{color:#a9c779}
.eb{font-size:11px;letter-spacing:.14em;color:#8d96a2;text-transform:uppercase}
h1{font-size:26px;font-weight:400;line-height:1.2;margin:6px 0 8px;color:#e8e6de}
.bar{height:40px;border-bottom:1px solid #2c3340;display:flex;align-items:center;padding:0 16px;gap:22px}
.bar b{font-weight:600;color:#e6b450;border-bottom:2px solid #e6b450;padding:9px 0}
table{border-collapse:collapse;width:100%}td,th{border-top:1px solid #2c3340;padding:7px 6px;text-align:left;font-weight:400;vertical-align:top}
th{font-size:11px;color:#8d96a2}td.n{font-family:Consolas,monospace;text-align:right;white-space:nowrap}
.btn{display:inline-block;border:1px solid #2c3340;padding:7px 12px;margin-right:8px;color:#c8c6be;background:#141821}
.btn.p{border-color:#e6b450;color:#e6b450}img{display:block}
"""


def uri(im):
    b = io.BytesIO()
    im.convert('RGB').save(b, 'JPEG', quality=90)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


def page(body, w, h):
    return '<!doctype html><meta charset=utf-8><style>%s body{width:%dpx;height:%dpx;overflow:hidden}</style>%s' % (CSS, w, h, body)


def meter(w, now, goal, start, unit='&deg;'):
    """A ruled meter: ticks, the band that closes the ask, where it stood and where it stands."""
    full = 16
    x = lambda q: 10 + (w - 20) * q / full
    t = ''.join('<line x1="%.1f" x2="%.1f" y1="%d" y2="34" stroke="#59616e"/>' % (x(i / 2), x(i / 2), 24 if i % 4 else 16) for i in range(0, 2 * full + 1))
    lab = ''.join('<text x="%.1f" y="50" fill="#8d96a2" font-size="11" text-anchor="middle" font-family="Consolas">%d%s</text>' % (x(i), i, unit) for i in range(0, full + 1, 2))
    return ('<svg width="%d" height="58"><rect x="%.1f" y="8" width="%.1f" height="26" fill="#2b3524"/>%s<line x1="8" x2="%d" y1="34" y2="34" stroke="#59616e"/>%s'
            '<line x1="%.1f" x2="%.1f" y1="4" y2="38" stroke="#59616e" stroke-dasharray="3 3"/><line x1="%.1f" x2="%.1f" y1="0" y2="40" stroke="#e6b450" stroke-width="3"/></svg>'
            % (w, x(0), x(goal) - x(0), t, w - 8, lab, x(start), x(start), x(now), x(now)))


def main(probe, out):
    probe, out = pathlib.Path(probe), pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    g = Image.open(probe / 'ghost-jsurvey.png')
    now, then = g.crop((0, 0, 398, 597)), g.crop((g.width - 398, 0, g.width, 597))
    d = Image.open(probe / 'draft-plate.png')
    plate = d.crop((404, 0, 802, 580))
    ra = json.loads((probe / 'rehearse-jsurvey.json').read_text())['body']
    share = ra['depth_after_the_surveys_turn'] / ra['depth_now']
    planes = round(107 * share)
    big = now.resize((464, 696), Image.LANCZOS)
    free = ('<div style="position:absolute;left:0;right:0;bottom:0;height:62px;border-top:1px solid #2c3340;padding:9px 16px"><span class="eb">Who is needed</span>'
            '<svg width="1248" height="24" style="display:block;margin-top:2px"><rect x="0" y="4" width="52" height="14" fill="#e6b450"/><rect x="54" y="4" width="900" height="14" fill="#38414f"/>'
            '<rect x="956" y="4" width="52" height="14" fill="#e6b450"/><text x="62" y="15" font-size="11" fill="#c8c6be">%s</text><text x="1016" y="15" font-size="11" fill="#8d96a2">%s</text></svg></div>')
    desk = ('<div class="bar"><span>Library</span><b>Stage</b><span>Capture</span><span>Stack</span><span>Develop</span><span>Export</span><span class="mut" style="margin-left:auto">hands seen at the stage &middot; lens and lamp wait</span></div>'
            '<div style="position:absolute;left:0;top:40px;width:496px;height:698px;border-right:1px solid #2c3340;padding:0 0 0 16px"><img src="%s"></div>'
            '<div style="position:absolute;left:516px;top:54px;width:744px"><div class="eb">One thing for your hands</div><h1>Level the beetle: about 12&deg; from head to tail.</h1>'
            '<div class="mut">Turn it until the needle is in the green. The amber outline is where it will lie. It closes by itself.</div>'
            '<div style="margin:12px 0 2px">%s</div><div class="mut mono" style="font-size:12px">asked at 12.5&deg; &middot; now 5.4&deg; &middot; closes under 2&deg;</div>'
            '<div style="display:flex;gap:18px;margin-top:14px"><div><img src="%s" width="150"><div class="mut" style="font-size:12px;margin-top:4px">as it stood</div></div><div><img src="%s" width="150"><div class="mut" style="font-size:12px;margin-top:4px">after the turn, rehearsed</div></div>'
            '<div style="flex:1"><table><tr><th>What it buys</th><th></th><th></th></tr><tr><td>Planes</td><td class="n">107</td><td class="n acc">about %d</td></tr><tr><td>Light a plane, same hour</td><td class="n">6 s</td><td class="n acc">about 10 s</td></tr>'
            '<tr><td>What changes in the view</td><td colspan="2">hardly anything: compare the two</td></tr></table></div></div>'
            '<div style="margin-top:16px"><span class="btn">Leave it as it is</span><span class="btn">You choose</span><span class="btn">Another way</span></div>'
            '<div style="margin-top:14px"><div class="eb">While you are there</div><table><tr><td>Brush the fibre off the thorax</td><td class="mut">20 s, saves a repair</td></tr><tr><td>Bring the left antenna into the frame, or let it go</td><td class="mut">your taste, not mine</td></tr></table></div>'
            '<div class="mut" style="margin-top:12px">If you do nothing: shot as it stands, 107 planes, from 5 minutes after your hands leave.</div></div>'
            % (uri(big), meter(740, 5.4, 2, 12.5), uri(now), uri(then), planes)) + free % ('then about 1 h 10 min without you', 'turn it on its side')
    (out / 'stage-ask.html').write_text(page(desk, 1280, 800), encoding='utf-8')
    phone = ('<div style="padding:12px 14px"><div class="eb">Strehl &middot; at the stage</div><div style="position:relative;margin-top:8px;height:400px;overflow:hidden"><img src="%s" width="362"></div>'
             '<div style="font-size:19px;line-height:1.25;margin-top:12px;color:#e8e6de">Level it, head to tail.</div><div style="display:flex;align-items:baseline;gap:10px"><span class="mono acc" style="font-size:54px;line-height:1.1">3.4&deg;</span><span class="mut">to go</span>'
             '<span style="margin-left:auto" class="btn p">Sound on</span></div>%s<div class="mut" style="font-size:12px">The tone slows as you come near and stops when it is right. Look at the beetle, not here.</div>'
             '<div style="margin-top:12px"><span class="btn">Leave it</span><span class="btn">You choose</span></div></div>' % (uri(now.resize((724, 1086), Image.LANCZOS)), meter(362, 5.4, 2, 12.5)))
    (out / 'phone-ask.html').write_text(page(phone, 390, 760), encoding='utf-8')
    v = [r for r in json.loads((probe / 'verdict.json').read_text()) if r['subject'] == 'second beetle' and r['set'] == 'survey' and r['frames'] == 17][0]
    k = 696 / 597
    marks = ''
    for c in v['cuts']:
        a, b = c['from'] / 16 * k, c['to'] / 16 * k
        if c['side'] in ('left', 'right'):
            y = 676 if c['side'] == 'left' else 0
            marks += '<div style="position:absolute;left:%.0fpx;width:%.0fpx;top:%.0fpx;height:5px;background:#e6b450"></div>' % (a, b - a, y)
        else:
            marks += '<div style="position:absolute;top:%.0fpx;height:%.0fpx;left:%dpx;width:5px;background:#e6b450"></div>' % (696 - b, b - a, 0 if c['side'] == 'top' else 459)
    last = ('<div class="bar"><span>Library</span><b>Stage</b><span>Capture</span><span>Stack</span><span>Develop</span><span>Export</span><span class="mut" style="margin-left:auto">draft of 17 frames &middot; about a minute &middot; the long capture has not begun</span></div>'
            '<div style="position:absolute;left:16px;top:44px;width:464px;height:682px;overflow:hidden"><img src="%s">%s</div>'
            '<div style="position:absolute;left:516px;top:54px;width:744px"><div class="eb">Last call</div><h1>Before you go: two things only you can do.</h1><div class="mut">This is the finished plate as I expect it. The amber edges are where the beetle leaves the frame.</div>'
            '<table style="margin-top:14px"><tr><th>What the plate will lack</th><th>Who can mend it</th><th>How</th></tr>'
            '<tr><td class="acc">The rear of the body, six legs and one antenna are cut</td><td class="acc">your hands, 3 min</td><td>Go to a smaller magnification. I will say when it fits.</td></tr>'
            '<tr><td class="acc">Two mirrors hold half the light; the skin lies 8.5 stops under full scale</td><td class="acc">your hands, 5 min</td><td>A paper drum round it, lamps outside.</td></tr>'
            '<tr><td>The skin is dim</td><td>me</td><td class="mut">Two exposures on ten planes first, 11 min. I keep what shows.</td></tr>'
            '<tr><td>A scratched patch on the right wing case</td><td>nobody</td><td class="mut">It is the beetle&rsquo;s.</td></tr></table>'
            '<div style="margin-top:18px"><span class="btn p">I have ten minutes</span><span class="btn">Shoot it as it is</span><span class="btn">Wait for me</span></div>'
            '<div style="margin-top:22px" class="eb">After you leave I may</div><table><tr><td>Light the lamp, move the lens, hold the heating</td><td class="n">for 3 h 35 min at most</td></tr><tr><td>Fill the disk</td><td class="n">to 130 GB</td></tr>'
            '<tr><td>Stop and wait for you</td><td class="n">if the light moves 3 %%, or it moves 0.5 px twice</td></tr><tr><td>At the end, whatever happens</td><td class="n">camera and lamp off, heating as found</td></tr></table></div>' % (uri(plate.resize((464, 676), Image.LANCZOS)), marks)) \
        + free % ('about 3 h 35 min without you', 'the side view')
    (out / 'last-call.html').write_text(page(last, 1280, 800), encoding='utf-8')
    print('planes after the turn', planes)


if __name__ == '__main__':
    main(*sys.argv[1:])
