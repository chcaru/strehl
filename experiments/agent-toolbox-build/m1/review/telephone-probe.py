"""The page in an iframe of a telephone's width, driven by touches, and the mask against a landmark that I see on the glass.

    python telephone-probe.py <an empty folder of your own>      (BENCH_PROGRAM and BENCH_HISTORY set, BENCH_LOCKS not)

Edge, headless, offline, its profile in that folder. The place to paint is found in a screenshot, as an eye finds it, and not
by the page's own numbers.
"""
import contextlib, io, os, pathlib, shutil, sys
HERE = pathlib.Path(__file__).resolve()
room = pathlib.Path(sys.argv[1]).resolve()
shutil.rmtree(room, ignore_errors=True)
(room / 'store').mkdir(parents=True)
os.environ['BENCH_STORE'] = str(room / 'store')
sys.path.insert(0, str(HERE.parents[4] / 'scripts'))
import cv2
import numpy as np
from playwright.sync_api import sync_playwright
from bench import *
from bench import painted
from bench.small import write
EDGE = pathlib.Path(os.environ['ProgramFiles(x86)']) / 'Microsoft/Edge/Application/msedge.exe'
MARKS = {'red': (1210., 640.), 'green': (420., 1980.), 'blue': (1500., 2300.)}        # in the upright master, x, y


def quiet(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = f(*a, **k)
    return r, out.getvalue()


def master():
    W, H = 1800, 2700
    r = np.random.default_rng(2)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    shell = np.hypot((x - 900) / 640, (y - 1350) / 1130) < 1
    a = np.where(shell[..., None], .03 * np.exp(.3 * cv2.GaussianBlur(r.normal(size=(H, W)).astype(np.float32), (0, 0), 1.2) * 3)[..., None], .0006)
    a = np.repeat(a, 3, 2).astype(np.float32) if a.shape[2] == 1 else a.astype(np.float32)
    for k, (cx, cy) in enumerate(MARKS.values()):
        a[np.hypot(x + .5 - cx, y + .5 - cy) < 16] = [.9 if i == k else .0 for i in range(3)]
    return write(room / 'beetle' / 'one.tiff', a)


S, _ = quiet(stack, master())
S.turn = 1
S.frame = dict(turn=4, crop=(150, 300, 1500, 2200), margin=40)
kinds = [develop(S, {'exposure': e}, name=n) for e, n in ((.3, 'lighter'), (-.3, 'darker'), (.5, 'lightest'), (-.6, 'darkest'))]
LONG = ('Which of these comes nearest to how he looked to you under the lamp, with the shell as black as lacquer, the blue still blue '
        'at the shoulders, and the left hind leg to be seen against the ground without the ground turning grey?')
pages = {}
pages['three'] = quiet(offer, S, ['plain', 'lighter', 'darker'], ask='Which one?', out=room / 'three.html', paint='Paint where it still looks wrong',
                       at=[MARKS['green']], mb=.3, size=300)[0]
pages['five'] = quiet(offer, S, ['plain', 'lighter', 'darker', 'lightest', 'darkest'], ask=LONG, out=room / 'five.html', mb=.6, size=300)[0]
pages['over'] = quiet(offer, S, ['plain', 'lighter'], ask='Where should it be lighter?', out=room / 'over.html', paint=True, mb=.4, size=300)[0]
frame = S.frame
S.frame = dict(crop=(100, 1000, 1600, 700))
pages['wide'] = quiet(offer, S, ['plain', 'lighter', 'darker'], ask='Which one?', out=room / 'wide.html', mb=.4, size=300)[0]
S.frame = frame.note()
pages['ask'] = quiet(ask, S, 'Are the white flocks its own wax, or dirt?', out=room / 'ask.html')[0]
SHOTS = room / 'shots'
SHOTS.mkdir()


def seen(image, colour):
    a = image.astype(int)
    k = ['red', 'green', 'blue'].index(colour)
    rest = np.delete(a, k, 2).max(2)
    m = (a[..., k] > 150) & (rest < 90)
    n, _, st, mid = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    return tuple(mid[1 + np.argmax(st[1:, 4])] + .5) if n > 1 else None


class Telephone:
    def __init__(self, context, name, w=390, h=760, dpr=3):
        self.page, self.w, self.h, self.dpr = context.new_page(), w, h, dpr
        self.asked, self.errors = [], []
        self.page.on('request', lambda r: self.asked.append(r.url[:80]) if not r.url.startswith(('file:', 'data:')) else None)
        self.page.on('pageerror', lambda e: self.errors.append(str(e)))
        shell = room / f'shell-{name}-{w}x{h}.html'
        shell.write_text(f'<!doctype html><body style="margin:0;background:#444"><iframe src="{name}.html" allow="clipboard-write" style="border:0;width:{w}px;height:{h}px"></iframe>')
        self.page.goto(shell.as_uri())
        self.page.wait_for_timeout(700)
        self.f = self.page.frames[1]
        self.touch = context.new_cdp_session(self.page)

    def see(self, file=None):
        b = self.page.screenshot(clip={'x': 0, 'y': 0, 'width': self.w, 'height': self.h})
        if file:
            (SHOTS / f'{file}.png').write_bytes(b)
        return cv2.imdecode(np.frombuffer(b, np.uint8), 1)[..., ::-1]

    def finger(self, *points):
        send = lambda kind, p: self.touch.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': p})
        dot = lambda p: [{'x': p[0], 'y': p[1], 'id': 1}]
        send('touchStart', dot(points[0]))
        for p in points[1:]:
            send('touchMove', dot(p))
            self.page.wait_for_timeout(15)
        send('touchEnd', [])
        self.page.wait_for_timeout(120)

    def press(self, text):
        b = self.f.evaluate("""t => { const b = [...document.querySelectorAll('button')].find(b => b.offsetParent && b.textContent.startsWith(t));
                               if (!b) return null; const q = b.getBoundingClientRect(); return [q.x + q.width / 2, q.y + q.height / 2]; }""", text)
        if not b:
            raise RuntimeError(f'no button {text!r}')
        self.finger(b)
        self.page.wait_for_timeout(500)

    def text(self):
        return self.f.evaluate("document.getElementById('text').value")

    def buttons(self):
        return self.f.evaluate("""() => [...document.querySelectorAll('button')].filter(b => b.offsetParent).map(b => { const q = b.getBoundingClientRect();
            return [b.textContent, Math.round(q.x), Math.round(q.y), Math.round(q.width), Math.round(q.height), b.scrollWidth > b.clientWidth + 1]; })""")

    def layout(self, name):
        B = self.buttons()
        over = [b for b in B if b[1] < 0 or b[1] + b[3] > self.w + 1 or b[2] + b[4] > self.h + 1]
        v = self.f.evaluate("(() => { const q = document.getElementById('view').getBoundingClientRect(), a = document.getElementById('ask').getBoundingClientRect(); return [q.width, q.height, a.height, document.documentElement.scrollWidth]; })()")
        print(f'(d) {name:44s} picture {v[0]:.0f} x {v[1]:.0f}, question {v[2]:.0f} high, page {v[3]:.0f} wide; {len(B)} buttons, the smallest '
              f'{min(b[3] for b in B)} x {min(b[4] for b in B)}; outside the glass: {[b[0] for b in over]}; words cut: {[b[0] for b in B if b[5]]}', flush=True)


with sync_playwright() as pw:
    def browser(tag, **k):
        return pw.chromium.launch_persistent_context(str(room / f'profile-{tag}'), executable_path=str(EDGE), headless=True, offline=True,
                                                     viewport={'width': 1000, 'height': 900}, device_scale_factor=3, has_touch=True, is_mobile=False, **k)
    c = browser('a')
    # 1. the mask where the eye saw the landmark
    for colour, way in (('red', 'whole'), ('green', 'Look 1'), ('blue', 'whole')):
        t = Telephone(c, 'three')
        t.press('C'), t.press('Take C'), t.press('Paint')
        if way != 'whole':
            t.press(way)
        im = t.see(f'paint-{colour}')
        at = seen(im, colour)
        at = tuple(v / 3 for v in at)
        note = t.f.evaluate("document.getElementById('note').textContent")
        t.finger(at)
        t.see(f'painted-{colour}')
        t.press('Done')
        answer = t.text()
        row, _ = quiet(pages['three'].read, answer, by='its person')
        m = np.asarray(row.mask)
        y, x = np.mgrid[0:m.shape[0], 0:m.shape[1]]
        mid = float((m * (x + .5)).sum() / m.sum()), float((m * (y + .5)).sum() / m.sum())
        px = t.f.evaluate('1 / window.bench.view.s')
        p = np.asarray(row.painted)
        print(f'(a) {colour:5s} {way:7s} [{note}]: mask {m.shape} in the upright master, its middle {mid[0]:.1f}, {mid[1]:.1f}, the landmark at {MARKS[colour]}: '
              f'{np.hypot(mid[0] - MARKS[colour][0], mid[1] - MARKS[colour][1]):.1f} px apart; one point of the glass is {px:.1f} px; .painted {p.shape}, frame {S.frame.size}; '
              f'chose {row.answers[-1]["chose"]}', flush=True)
        t.page.close()
    # 2. painted on B, then C is taken
    t = Telephone(c, 'three')
    t.press('B'), t.press('Take B'), t.press('Paint')
    t.finger((190, 300), (240, 330), (280, 380))
    t.press('Done'), t.press('Back'), t.press('C'), t.press('Take C')
    row, _ = quiet(pages['three'].read, t.text())
    on = {q: None if row.mask_on(q) is None else int(np.asarray(row.mask_on(q)).sum()) for q in 'ABC'}
    print(f'(a) its first line {t.text().splitlines()[0]!r}; painted, by version: {on}, all {int(np.asarray(row.mask).sum())}; head of the sheet '
          f'{t.f.evaluate("document.getElementById(\'taken\').textContent")!r}')
    t.press('Paint'), t.finger((120, 500), (150, 520)), t.press('Done')
    first = t.text().splitlines()[0]
    row, _ = quiet(pages['three'].read, t.text())
    print(f'(a) and more on C: {first!r}; painted, by version: '
          f'{ {q: None if row.mask_on(q) is None else int(np.asarray(row.mask_on(q)).sum()) for q in "ABC"} }; {row.answers[-1]["painted"]}')
    for cut in (first, first[:len('Offer 1: C')], '\n'.join(t.text().splitlines()[:3])):
        row, said = quiet(pages['three'].read, cut)
        print(f'(a) only {cut!r} came: chosen {row.chosen}, mask {row.mask is not None}; {[q.strip()[:60] for q in said.splitlines() if "PAINT" in q or "DAMAGED" in q or "No painting" in q]}')
    print(f'(a) painted while B was shown, then C was taken: the answer says {row.answers[-1]["letter"]}, painted on {row.answers[-1].get("painted")}; the sheet says '
          f'{t.f.evaluate("document.getElementById(\'more\').textContent")!r}')
    t.see('b-then-c')
    print('(b) asked of the network:', t.asked, '; errors:', t.errors, '; kept:', t.f.evaluate("""async () => { let d = 'none'; try { d = (await indexedDB.databases()).length } catch (e) { d = 'refused' }
        let l = 0, s = 0; try { l = localStorage.length; s = sessionStorage.length } catch (e) { l = 'refused' } return [document.cookie, l, s, d]; }"""))
    # 3. the clipboard
    for tag, spoil in (('as it is', ''), ('the clipboard refused', "navigator.clipboard.writeText = () => Promise.reject(1);"),
                       ('both ways refused', "navigator.clipboard.writeText = () => Promise.reject(1); document.execCommand = () => false;")):
        t.f.evaluate('() => { ' + spoil + ' }')
        t.press('Copy')
        print(f'(b) Copy, {tag}: the button says {t.f.evaluate("[...document.querySelectorAll(\'#send button\')][0].textContent")!r}, chosen signs '
              f'{t.f.evaluate("(() => { const q = document.getElementById(\'text\'); return q.selectionEnd - q.selectionStart; })()")} of {len(t.text())}')
        t.page.wait_for_timeout(4200)
    t.page.close()
    # 4. the layout
    for name, w, h in (('three', 390, 760), ('five', 390, 760), ('five', 360, 560), ('five', 320, 500), ('wide', 390, 760), ('three', 760, 340), ('ask', 390, 760)):
        t = Telephone(c, name, w, h)
        t.see(f'{name}-{w}x{h}')
        t.layout(f'{name}, {w} x {h}')
        if name in ('three', 'five') and name == 'three':
            t.press('Take'), t.see(f'{name}-{w}x{h}-sheet'), t.layout(f'{name}, {w} x {h}, the answer')
            t.press('Paint'), t.see(f'{name}-{w}x{h}-painting'), t.layout(f'{name}, {w} x {h}, painting')
        if name == 'ask':
            print(f'(b) an empty box: {t.text()!r}, {t.f.evaluate("document.getElementById(\'copyit\').textContent")!r}')
        t.page.close()
    if len(sys.argv) > 2:                                   # a page of the first form, read only
        shutil.copyfile(sys.argv[2], room / 'old.html')
        t = Telephone(c, 'old')
        t.press('C'), t.press('Take C'), t.press('Paint'), t.finger((150, 300), (190, 340), (230, 330)), t.press('Done')
        letter, strokes = painted.unpack(t.text())
        print(f'(2) the page he has: {t.text().splitlines()[0]!r}, {t.text().splitlines()[2]!r}; read now as {letter}, {len(strokes)} stroke of '
              f'{len(strokes[0][2])} points, on {strokes[0].on}, first {tuple(round(v) for v in strokes[0][2][0])}')
        t.page.close()
    c.close()
    # 5. its script off
    c = browser('b', java_script_enabled=False)
    p = c.new_page()
    (room / 'off.html').write_text('<!doctype html><body style="margin:0"><iframe src="three.html" style="border:0;width:390px;height:2600px"></iframe>')
    p.goto((room / 'off.html').as_uri())
    p.wait_for_timeout(500)
    p.screenshot(path=str(SHOTS / 'off.png'), full_page=True, scale='css')
    print('(b) script off:', p.frames[1].locator('main').inner_text()[:600].replace('\n', ' | '))
    c.close()
