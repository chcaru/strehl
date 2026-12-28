"""Recipes, by --recipe-check only: python -B refuse.py <main exe> <my exe>"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, pathlib, re, subprocess
G = pathlib.Path('G:/strehl-work/tb-review-engine-recipe'); T = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-engine-recipe')
os.environ.update(BENCH_STORE=str(G/'store'), BENCH_HOME=str(G/'home'), BENCH_LANE='tb-review-engine-recipe', BENCH_PROGRAM=sys.argv[2])
for d in ('store', 'home', 'rec'): (G / d).mkdir(exist_ok=True)
sys.path.insert(0, str(T/'scripts'))
import bench; from bench.render import identity
m = bench.made_stack(); st = str(m.stack); I = identity(st); print('made stack', len(I))
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
A = ['--merge', 'pyramid', '--srgb']
B = f'format = 0\n[stack]\nlabel = "drawn"\nfiles = "{I}"\n[engine]\narguments = ["--merge", "pyramid", "--srgb"]\n[engine.settings]\npixel_shift = "remosaic"\n[merge]\nhaze = "relative-contrast"\n[merge.why]\nhaze = "a try"\n'
c = {'good': B, 'format 1': B.replace('format = 0', 'format = 1'), 'format -1': B.replace('format = 0', 'format = -1'), 'format "0" as text': B.replace('format = 0', 'format = "0"'),
     'format 0.0': B.replace('format = 0', 'format = 0.0'), 'no format': B.replace('format = 0\n', ''), 'empty': '', 'only format 0': 'format = 0\n', 'only format 1': 'format = 1\n',
     'unknown section': B + '[[step]]\ndo = "mix"\n', 'unknown top key': B.replace('format = 0', 'format = 0\nneeds = ["mix"]'), 'unknown key in stack': B.replace('label', 'lable'),
     'key in wrong section: switch under stack': B.replace('label = "drawn"', 'label = "drawn"\nhaze = "relative-contrast"'),
     'key in wrong section: merge switch in settings': B.replace('pixel_shift = "remosaic"', 'pixel_shift = "remosaic"\nstrikes = "reject"'),
     'key in wrong section: setting in merge': B.replace('haze = "relative-contrast"', 'haze = "relative-contrast"\npixel_shift = "remosaic"', 1),
     'machine switch': B.replace('pixel_shift = "remosaic"', 'pixel_shift = "remosaic"\nSTREHL_DECODE_THREADS = "4"'),
     'unknown switch': B.replace('haze = "rel', 'hase = "rel'), 'unknown value': B.replace('relative-contrast', 'relative'), 'reason for no switch': B + 'hase = "x"\n',
     'reason for a switch not set': B + 'strikes = "x"\n', 'format 1, broken inside': B.replace('format = 0', 'format = 1').replace('label = "drawn"', 'label = 5'),
     'unknown key under why': B.replace('haze = "a try"', 'haze = { reason = "x", att = [1, 2] }'), 'develop, fold, hand, made, owed': B + '[fold]\nprogram = "a"\n[develop]\nprogram = "b"\n[[hand]]\nwhat = "x"\nhangs_on = "master"\n[made]\nmaster = "x"\n[owed]\nwhatever = "y"\n',
     'odd numbers key': B + '[develop]\nprogram = "b"\nnumbers = { nonsense = 1 }\n', 'another stack': B.replace(I, 'ab' * 32), 'not utf-8': None, 'not toml': 'format = 0\n[stack\n',
     'restore_from to a file that is not there': B.replace('pixel_shift = "remosaic"', 'pixel_shift = "remosaic"\nrestore_from = "G:/nowhere.json"')}
for f in ('experiments/agent-toolbox-3/recipe/black-jewel-beetle', 'experiments/agent-toolbox-3/recipe/cyphogastra', 'experiments/agent-toolbox-3/recipe/green-scarab', 'experiments/quality-fixes-2026-12-18/qf-hazefine/black-jewel-beetle-size-1'):
    t = (T/(f + '.recipe.toml')).read_text('utf-8'); c['REPO ' + f.split('/')[-1]] = re.sub(r'files = "[0-9a-f]+"', f'files = "{I}"', t)
import tomllib
old = G/'rec/old.recipe.toml'; old.write_text(B, 'utf-8'); new = G/'rec/new.recipe.toml'; new.unlink(missing_ok=True)
from bench.recipe import start_from
start_from(old, st, new); c['bench start-from'] = new.read_text('utf-8')
for n, t in c.items():
    f = G/'rec/x.recipe.toml'; f.write_bytes(b'format = 0\n\xff\xfe' if t is None else t.encode()); said = []
    for w, e in zip(('main', 'mine'), sys.argv[1:3]):
        r = subprocess.run([e, 'stack', st, *A, '--recipe', str(f), '--recipe-check'], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
        s = ' '.join(r.stderr.split()).replace(str(f), 'FILE').replace(st, 'STACK'); i = s.find('Error')
        said.append((r.returncode, s[i:][:330] if i >= 0 else 'runs' + (' | ' + ' '.join(re.findall(r'(?:WARNING|not done here|not understood).{0,150}', s))[:330] if True else '')))
    print(f'{n} | main {said[0][0]} | mine {said[1][0]}' + ('' if said[0] == said[1] else '  DIFFER') + f'\n    main: {said[0][1]}\n    mine: {said[1][1]}')
