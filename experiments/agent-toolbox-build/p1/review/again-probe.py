"""The blockers again, each with a case that the lane has not seen. On the made shell; no lock needed.

    BENCH_PROGRAM=<strehl> BENCH_STORE=<an empty folder of your own> python again-probe.py
"""
import contextlib, io, json, os, pathlib, shutil, subprocess, sys
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
import cv2
import numpy as np
import tifffile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'scripts'))
from bench import offer as O, photograph as ph, small
from bench.picture import develop, field, look, renders, stack

WORK = ph.home() / 'work'
WORK.mkdir(exist_ok=True)


def quiet(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = f(*a, **k)
    return r, out.getvalue()


# 1. renders: a blurred master with a black hole and three cures; the note in the old form, then in the engine's
CURES = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_SITE_HITS': 'reject'}
good = small.light()
soft = cv2.GaussianBlur(good, (0, 0), 6)
soft[300:500, 200:400] = 0
for form in ('old', 'engine', 'mixed debts'):
    room = WORK / f'renders-{form.split()[0]}'
    shutil.rmtree(room, ignore_errors=True)
    a, b = small.write(room / 'sharp' / 'master.tiff', good), small.write(room / 'blurred-with-a-hole' / 'master.tiff', soft)
    for f, switches in ((a, {}), (b, CURES)):
        if form == 'old':
            (f.parent / 'run.json').write_text(json.dumps({'set': switches, 'master_sha256': ph.fingerprint(f), 'exe_sha256': 'x'}))
        else:       # one switch cleared, one with a debt in `owed` alone, one with a mark in its row alone
            rows = ''.join(f'[[switch]]\nname = "{k}"\nvalue = "{v}"\n' + ('marks = ["NOT TIMED"]\n' if form != 'engine' and 'HITS' in k else '')
                           for k, v in switches.items())
            owed = '["haze = relative-contrast: NOT CLEARED: a stack"]' if form != 'engine' and switches else '[]'
            f.with_name('master.tiff.made.toml').write_text(f'format = 1\npicture_sha256 = "{ph.fingerprint(f)}"\nmarks = []\nowed = {owed}\n{rows}')
    r, said = quiet(renders, quiet(stack, room)[0])
    print(f'1. note in the {form} form:', next(l.strip() for l in said.splitlines() if 'Begin with' in l)[:250])
    best = next(q for q in r.rows if 'hole' in q.name)
    print(f'   cures counted {len(best.cures)}, marks {best.marks}, cleared {best.cleared}; anything said of the hole: {"BLACK" in said.upper().replace("WITHOUT BLACK", "")}; '
          f'places of the sheet {r.between}: in the hole {sum(200 <= x < 400 and 300 <= y < 500 or 300 <= y < 500 and 200 <= x < 400 for x, y in r.between)}')
shutil.copyfile(r.files[0], WORK / 'renders.png')

# 2. true: reduced wholes, other files
S, _ = quiet(stack, 'made')
for size in (300, 599, 600, 900):
    h, said = quiet(look, S, at='whole', size=size)
    print(f'2. the whole at size {size}: array {h.arrays[0][0].shape[1::-1]} of {S.size}, called {h.kinds}')


def typed(name, *extra):
    r, out = WORK / 'r.json', WORK / name
    r.write_text('{"version": 1}')
    out.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | {'LOCALAPPDATA': str(WORK)}
    subprocess.run([os.environ['BENCH_PROGRAM'], 'develop', str(S.master), '--recipe', str(r), '--seed-ground-key', '--out', str(out), *extra],
                   check=True, env=env, capture_output=True)
    return out


plain = np.rot90(develop(S).whole(), -S.turn)
for name, extra in (('p3.tiff', ('--color-space', 'display-p3')), ('p3.png', ('--color-space', 'display-p3')), ('r2020.tiff', ('--color-space', 'rec2020')),
                    ('small.tiff', ('--long-edge', '450')), ('bare.tiff', None), ('srgb.tiff', ())):
    if extra is None:
        f = WORK / name                             # the same pixels with no profile at all
        tifffile.imwrite(f, plain, photometric='rgb')
    else:
        try:
            f = typed(name, *extra)
        except subprocess.CalledProcessError as e:
            print(f'2. {name}: strehl refuses, {e.stderr.decode(errors="replace").strip()[-90:]}')
            continue
    try:
        h, said = quiet(look, f, at=(420, 220), size=100)
        a = np.asarray(h.arrays[0][0], np.float32)
        a = a / 257 if a.max() > 255 else a
        same = np.abs(a - plain[170:270, 370:470].astype(np.float32) / 257).max(2) if name != 'small.tiff' else np.zeros(1)
        print(f'2. {name}: {h.kinds} | against the sRGB picture there {np.median(same):.2f} at the middle, {same.max():.1f} at most | first line: {said.splitlines()[0][:110]}')
    except Exception as e:
        print(f'2. {name}: {type(e).__name__} {str(e)[:140]}')

# 3. code that leans on its whole surroundings, away from the diagonal
corner = quiet(field, S, 'corner', [(0, 700), (56, 700), (56, 899), (0, 899)], edge=0)[0]
level = lambda p: p.light + p.light.mean() * .2
for places in ([(30, 800)], [(30, 800), (300, 100)], [(300, 100), (30, 800), (300, 500)], [(300, 100), (30, 800), (560, 60), (300, 500), (90, 90)]):
    h, said = quiet(look, level, at=places, size=100, inside=corner)
    print(f'3. {len(places)} places: .kinds {h.kinds[0][:9]!r}, each:', [l.split(', ')[-1][:9] if 'NOT' not in l else 'NOT TRUE' for l in said.splitlines() if l.startswith('  x ')])
_, said = quiet(develop, level, inside=corner, out=WORK / 'one.tiff')
print('   the file written from it warns:', 'may have seams' in said or 'NOT TRUE' in said)

# 4. answers
pictures = [{'letter': 'A', 'name': 'plain'}, {'letter': 'B', 'name': 'bright'}, {'letter': 'C', 'name': 'soft light'}]
meant = lambda t: (O._meant(t, pictures, False) or {}).get('letter')
no = ['B is the worst', 'B? never', 'I hate B', 'anything except B', 'B looks fake', 'less of B please', 'B is not good', 'the bright one is too much',
      'I would take B if it were darker', 'B is better than nothing but no', 'Bright is not my favourite', 'B, the worst of them', 'B with regret, no',
      'I want B gone', 'I like B less', 'B but honestly none', 'go without B', 'With B the wing is dead', 'B is the one I like least', 'A bright picture is what I want']
yes = {'B!!': 'B', 'the soft light one': 'C', 'I think B': 'B', 'bright please': 'B', 'B for sure': 'B', 'B it is': 'B', "let's go with B": 'B', 'C. Lovely.': 'C',
       'my favourite is A': 'A', 'I would keep C': 'C', 'plain': 'A', 'number B': 'B', 'B - much nicer': 'B', 'Second one, B': 'B', 'B, great picture': 'B'}
wrong = {t: meant(t) for t in no if meant(t)}
print(f'4. {len(no)} refusals and doubts: {len(wrong)} taken as a choice: {wrong}')
missed = {t: meant(t) for t, l in yes.items() if meant(t) != l}
print(f'   {len(yes)} plain choices: {len(missed)} not taken: {missed}')
