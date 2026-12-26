"""Point E: main's program and this one on my made stack, card and processor, window kept or not: same bytes? And what each writes."""
import sys; from w import *
S = G/'made/mine'; O = G/'made/bytes'; O.mkdir(exist_ok=True); CUT = '0.62,0.70,0.80'
def run(tag, exe, dev, keep):
    o = O/tag; o.mkdir(exist_ok=True); (G/'local').mkdir(exist_ok=True); loc = O/f'local-{tag}'; loc.mkdir(exist_ok=True)
    sw = dict(STREHL_PIXEL_SHIFT='remosaic', STREHL_DEPTH_MAP='on', STREHL_GPU_FOLD='auto' if dev == 'card' else 'off', STREHL_OPTICAL_RESTORE_CUTOFF=CUT, STREHL_HIGHLIGHT_REPORT=str(o/'hl.jsonl'), LOCALAPPDATA=str(loc))
    k = ['--keep-window', '1300,1000,360,360', '--window-store', o/'store'] if keep else []
    r = call('stack', S, '--merge', 'pyramid', '--srgb', '--out', o/'photo.tiff', '--linear-master', o/'master.tiff', *k, exe=G/'bin'/exe, **sw); (o/'log.txt').write_text(r.stdout+r.stderr, encoding='utf8')
    f = {str(p.relative_to(o)): (p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()[:12]) for p in sorted(o.rglob('*')) if p.is_file() and p.stat().st_size < 2**31}
    l = sorted(str(p.relative_to(loc)) for p in loc.rglob('*') if p.is_file()); return f, l
res = {}
before = sorted(p.name for p in S.iterdir())
for dev in ('card', 'processor'):
    for exe in ('strehl-main.exe', 'strehl.exe'):
        for keep in (False, True):
            t = f'{dev}-{exe[:-4]}-{"keep" if keep else "plain"}'; res[t] = run(t, exe, dev, keep); print(t, 'said', len((O/t/'log.txt').read_text(encoding='utf8').splitlines()), flush=True)
            for n, v in res[t][0].items(): print('    ', n, *v)
            print('     under LOCALAPPDATA:', res[t][1], flush=True)
print('new in the stack folder', set(p.name for p in S.iterdir())-set(before))
P = {t: tifffile.imread(O/t/'photo.tiff') for t in res}
for dev in ('card', 'processor'):
    a = P[f'{dev}-strehl-main-plain']
    for t in res:
        if t.startswith(dev): print(t, 'photograph pixels differ from main\'s plain', int((P[t] != a).sum()), 'master the same bytes', res[t][0]['master.tiff'] == res[f'{dev}-strehl-main-plain'][0]['master.tiff'])
print('card against processor', int((P['card-strehl-plain'] != P['processor-strehl-plain']).sum()))
