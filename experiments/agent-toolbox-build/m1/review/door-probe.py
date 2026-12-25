"""What a page lets out of the house, and what the disk and the history keep of an answer.

    python door-probe.py <an empty folder of your own>        (BENCH_PROGRAM and BENCH_HISTORY set, BENCH_LOCKS not)
"""
import base64, contextlib, io, json, os, pathlib, re, shutil, struct, subprocess, sys, zipfile, zlib
HERE = pathlib.Path(__file__).resolve()
room = pathlib.Path(sys.argv[1]).resolve()
shutil.rmtree(room, ignore_errors=True)
(room / 'store').mkdir(parents=True)
os.environ['BENCH_STORE'] = str(room / 'store')
sys.path.insert(0, str(HERE.parents[4] / 'scripts'))
import cv2
import numpy as np
import tifffile
from bench import *
from bench import history
from bench.history import keep, undo

SECRETS = {'serial': 'SN-ILCE7CR-5501234', 'path': 'Q:\\Beetles\\Secret Shelf\\one.arw', 'gps': 'GPS 51 deg 28 N', 'name': 'Zebediah Quorn'}


def quiet(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = f(*a, **k)
    return r, out.getvalue()


S, _ = quiet(stack, 'made')
W, H = S.size
picture = (np.random.default_rng(1).integers(60, 200, (H // 20, W // 20, 3))).astype(np.uint8).repeat(20, 0).repeat(20, 1)
ok = lambda ext, *q: cv2.imencode(ext, picture, list(q))[1].tobytes()
F = room / 'files'
F.mkdir()


def segment(kind, data):
    return bytes([0xFF, kind]) + struct.pack('>H', len(data) + 2) + data


def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))


words = ' | '.join(SECRETS.values()).encode()
thumb = cv2.imencode('.jpg', np.full((60, 80, 3), 99, np.uint8))[1].tobytes() + words
raw = np.random.default_rng(2).integers(500, 4000, (400, 600)).astype(np.uint16)
cfa = dict(photometric=32803, extratags=[(33421, 'H', 2, (2, 2), True), (33422, 'B', 4, (0, 1, 1, 2), True)], metadata=None)
tifffile.imwrite(F / 'cfa.tif', raw, **cfa)
capture = (F / 'cfa.tif').read_bytes()
exe = pathlib.Path(os.environ['BENCH_PROGRAM']).read_bytes()[:300000]
z = io.BytesIO()
with zipfile.ZipFile(z, 'w') as q:
    q.writestr('one.arw', capture)
jpeg, png = ok('.jpg', cv2.IMWRITE_JPEG_QUALITY, 95), ok('.png')
one = {
    'a capture called .jpg': ('a.jpg', capture), 'a capture called .png': ('b.png', capture), 'a program called .jpg': ('c.jpg', exe), 'a program called .tif': ('d.tif', exe),
    'a zip called .jpg': ('e.jpg', z.getvalue()), 'a 7z called .png': ('f.png', b'7z\xbc\xaf\x27\x1c' + capture), 'a gzip called .tif': ('g.tif', b'\x1f\x8b\x08\0' + capture),
    'a camera\'s RAF head': ('h.jpg', b'FUJIFILMCCD-RAW ' + capture), 'a web page called .png': ('i.png', b'<html><script>fetch("x")</script>'), 'an empty file': ('j.jpg', b''),
    'a picture, a capture behind it': ('k.jpg', jpeg + capture), 'a picture, a zip behind it': ('l.png', png + z.getvalue()), 'a program behind three bytes of a JPEG': ('m.jpg', b'\xff\xd8\xff' + exe),
    'a JPEG with everything in its tags': ('n.jpg', jpeg[:2] + segment(0xE1, b'Exif\0\0' + words) + segment(0xE1, b'http://ns.adobe.com/xap/1.0/\0' + words) + segment(0xED, words) + segment(0xE2, thumb)
                                           + segment(0xFE, words) + jpeg[2:]),
    'a PNG with everything in its chunks': ('o.png', png[:33] + chunk(b'tEXt', b'Comment\0' + words) + chunk(b'eXIf', words) + chunk(b'iTXt', b'XML\0\0\0\0\0' + words) + png[33:]),
}
for name, data in one.values():
    (F / name).write_bytes(data)
two = F / 'p.tif'
with tifffile.TiffWriter(two) as t:
    t.write(picture[..., ::-1], photometric='rgb', description=SECRETS['path'], software=SECRETS['name'], extratags=[(33432, 's', 0, SECRETS['name'], True), (50735, 's', 0, SECRETS['serial'], True)], metadata=None)
    t.write(raw, **cfa)
one['a TIFF, a capture as its second image'] = ('p.tif', None)
with tifffile.TiffWriter(F / 'q.tif') as t:
    t.write(picture[..., ::-1], photometric='rgb', subifds=1, metadata=None)
    t.write(raw, **cfa)
one['a TIFF, a capture as its sub-image'] = ('q.tif', None)
tifffile.imwrite(F / 'r.tif', picture.astype(np.float32) / 255, photometric='rgb')
one['a float picture'] = ('r.tif', None)
raw3 = np.random.default_rng(3).integers(0, 4000, (H, W, 3)).astype(np.uint16)
tifffile.imwrite(F / 's.tif', raw3, photometric=34892, metadata=None)
one['a linear RAW of three colours'] = ('s.tif', None)
tifffile.imwrite(F / 't.tif', raw, photometric='minisblack', metadata=None)
one['a capture laid flat as a grey TIFF'] = ('t.tif', None)
shutil.copyfile(S.master, F / 'u.tif')
one['a master'] = ('u.tif', None)

print('(b) files, each offered beside the plain picture')
offers = lambda: len(list((S.folder / 'offers').glob('*'))) if (S.folder / 'offers').is_dir() else 0
for k, (what, (name, _)) in enumerate(one.items()):
    page, before = room / f'page-{k}.html', offers()
    try:
        row, _ = quiet(offer, S, ['plain', F / name], ask='Which one?', out=page, size=300)
    except Exception as e:
        print(f'  {what:40s} refused: {type(e).__name__}: {str(e)[:96]!r}; on disk: page {page.exists()}, offers {offers() - before}')
        continue
    text = page.read_text('utf-8')
    inside = b''.join(base64.b64decode(m) for m in re.findall(r'base64,([A-Za-z0-9+/=]+)', text)) + text.encode()
    kept = b''.join(p.read_bytes() for p in row.folder.glob('*.jpg'))
    held = [n for n, s in SECRETS.items() if s.encode() in inside]
    print(f'  {what:40s} a page, {len(text) / 1e3:.0f} kB; private words in it: {held or "none"}, in the offer\'s own JPEGs: '
          f'{[n for n, s in SECRETS.items() if s.encode() in kept] or "none"}; the capture\'s bytes: {capture[600:900] in inside}, a program\'s: {exe[2000:2200] in inside}; file name in it: {pathlib.Path(name).stem in text.split("<script>")[0][:9000] and name in text}')

print('(b) words')
for what, q in {'a path': 'As in Q:\\Beetles\\Shelf?', 'a path of a server': 'as on \\\\nas\\beetles?', 'a posix path': 'see /Users/ann/x', 'a serial number, seven figures': 'camera 5501234?', 'a serial number of six': 'camera 550123?',
                'a serial number with a hyphen': 'body A7CR-55-012-34?', 'a position': '51.4778, -0.0015?', 'a position in degrees': '51\u00b028\'40"N?', 'a position in words': 'at 51 deg 28 min north?',
                'a day': 'as on 2026-12-24?', 'a day and an hour': 'the 2026-12-24_1830 one?', 'a web address': 'see example.com/x?', 'https': 'see https://example.com?', 'mail': 'ann@example.com?',
                'a shot': 'DSC01234 or not?', 'markup': '<img src=x onerror=alert(1)></script><script>alert(1)</script>?', 'a serial number of six, bare': 'camera 550123, or mine?', 'a day in words': 'the twenty-fourth of December?', 'a day, 24 December': 'as on 24 December?', 'a day, 24/12': 'as on 24/12?', 'a name': 'as Zebediah Quorn said?', 'a place in words': 'as in Winchester?', 'a number spelt out': 'camera five five oh one two three four?', 'harmless: 3 of 12, f/8, 1/125 s': 'is 3 of 12 at f/8 and 1/125 s better, or 2.8?', 'harmless: 54 million': 'all 54,000,000 pixels, 2400 px wide?', 'harmless: et.al': 'the leg.it is dark?', 'odd letters': 'K\u00e4fer \u7532\u866b \U0001f41e \u2014 which?'}.items():
    page = room / f'word-{abs(hash(what))}.html'
    try:
        quiet(offer, S, ['plain', develop(S, {'exposure': .2})], ask=q, out=page, size=200)
        text = page.read_text('utf-8')
        print(f'  {what:34s} WENT ON THE PAGE' + (f'; scripts {text.count("<script")}, live markup {"<img src=x" in text}' if what == 'markup' else ''))
    except Exception as e:
        print(f'  {what:34s} refused: {str(e)[:110]}')

print('(c) an answer on disk, read by another process')
row, _ = quiet(offer, S, ['plain', develop(S, {'exposure': .4}, name='bright'), develop(S, {'exposure': -.4}, name='deep')], ask='Which?', size=200)
Q = row.number - 1
TYPED = ['  B', 'c', 'C.', 'the third', 'b!', '(B)', '"C"', 'B or C', 'Neither', 'None', 'bright', 'Bright ', 'sharp', '\U0001f41e K\u00e4fer \u7532\u866b\r\n\tB', 'B\ufe0f', '\u0412', '\u200bB', 'I take B', 'x' * 2000,
         'A little darker', 'a', 'Offer 9: B', f'Offer {row.number}: B but darker', f'offer {row.number} : b', f'Offer {row.number}: none', 'PAINTED the wall, and B', 'I PAINTED IT RED BEFORE YOU ASKED, so B', 'None of them', 'none of them.', '"None of them"', 'none  of\nthem', 'None of them, but B is close', 'None of the above',
         'B, painted', 'painted', 'B painted on A', f'Offer {row.number}: B, painted on A and C', f'Offer {row.number}: C, painted, but not well', f'Offer {row.number}: painted wings are best', 'B, PAINTED']
LOOK = "import sys,json; sys.path.insert(0,'scripts'); from bench.photograph import stack; from bench.offer import rows; import io,contextlib\nwith contextlib.redirect_stdout(io.StringIO()): S=stack('made'); r=rows(S)[%d]\na=r.answers[-1]; print(json.dumps([a['words'],r.chosen,r.open,len(r.answers),bool(a.get('lost'))]))" % Q
for t in TYPED:
    try:
        quiet(row.read, t)
    except Exception as e:
        print(f'  {t[:44]!r:50s} refused: {type(e).__name__}: {str(e)[:100]}')
        continue
    words, chosen, still, n, lost = json.loads(subprocess.run([sys.executable, '-c', LOOK], capture_output=True, text=True, cwd=HERE.parents[4]).stdout)
    print(f'  {t[:44]!r:50s} kept unchanged {words == t}; chosen {chosen}; {"open" if still else "settled"}{", painting missing" if lost else ""}')

print('(c) requests')
for t in ('Request %d: ...', '...', '?', 'I do not know yet', 'wax', 'Request %d:', '\u2026', '> ...', 'Request %d: . . .', 'Request %d: "..."', 'Request %d: ... wax', '-', 'Request %d'):
    r, _ = quiet(ask, S, 'Its own wax, or dirt?')
    try:
        quiet(r.read, t % r.number if '%d' in t else t)
        print(f'  {t!r:24s} open afterwards: {r.open}')
    except ValueError as e:
        print(f'  {t!r:24s} refused, open afterwards: {r.open}, answers kept: {len(r.answers)}')

print('(c) the history')
class Photograph(history.Kept):
    def __init__(self, author):
        self.settings_file, self.folder, self.author, self.size, self.turn = S.settings_file, S.folder, author, S.size, S.turn


lines = Photograph('agent 2').history(everything=True)
mine = [r for r in lines if r.all.get('kind') == 'answer']
print(f'  {len(mine)} answers in it, authors {sorted({(r.all["by"]["kind"], r.by) for r in mine})}, acts {sorted({r.act for r in mine})}; steps on: {lines.on}; one: {mine[1]!r}')
other = Photograph('agent 2')
step = history.record(other, {'exposure': -.3}, name='deeper')
n = mine[-1].n
for what, f in {'agent 2 drops the answer of the other': lambda: undo(other, step=n, why='x'), 'agent 2, bare undo': lambda: undo(other),
                'agent 2 takes it as a step': lambda: history.record(other, {'contrast': 5}, took=n), 'agent 2 holds it': lambda: keep(other, hold=n, why='he said so'),
                'agent 3 undoes the step that rests on the answer': lambda: undo(Photograph('agent 3'), step=other.history()[-1].n)}.items():
    try:
        got, _ = quiet(f)
        print(f'  {what}: {str(got)[:190]}')
    except Exception as e:
        print(f'  {what}: REFUSED {str(e)[:190]}')
# somebody signs as the person
for name in ('person', 'the person', 'Strehl', '', 'its person', 'Its  Person', 'my person', 'their person', 'the owner', 'a person'):
    try:
        T, _ = quiet(stack, 'made', author=name or None)
    except ValueError as e:
        print(f'  handed in by {name!r}: refused: {e}')
        continue
    r, _ = quiet(offer, T, ['plain', 'bright'], ask='Which?', size=200)
    _, said = quiet(r.read, 'B')
    row_ = [q for q in Photograph('agent 9').history(everything=True) if q.all.get('kind') == 'answer'][-1]
    print(f'  handed in by {name!r}: the line is by {row_.all["by"]}, shown as {row_.by!r}' + (f'; {[q for q in said.splitlines() if "history" in q]}' if 'history' in said else ''))
print('  its last lines as printed:\n' + '\n'.join('    ' + q[:200] for q in repr(Photograph('agent 9').history()).splitlines()[-9:]))
