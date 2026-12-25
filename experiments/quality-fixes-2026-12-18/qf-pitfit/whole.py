"""ONE whole render on the processor by a chosen picture's recipe, with or without the form. ONLY ON THE ROOT'S WRITTEN WORD. The scarab goes first.
    python -B whole.py <strehl program> <scarab|beetle> <unset|form>         one render; when both are there, their looks side by side
    python -B whole.py <strehl program> <scarab|beetle> window               after `form`: its kept place folded again by `strehl window`, held against the whole render's light
    python -B whole.py <strehl program> <scarab|beetle> looks                whether the two were given one look: black, white, contrast, shoulder, body, ground key, knee; and the logs' lines, side by side
    python -B whole.py <strehl program> --check                             the recipes and the room only; no shot is read
`form` is the recipe with one word more, `pits = "two-reads"`; the file is made here. It also keeps the place of the lane's window (`--keep-window`; that changes no byte of
the picture), so that `window` can say whether the whole picture is the window's. At the place: 1 DN at most, the same fold without the form farther off than that, and the form at work.
Before a render it waits for two rooms, and says which of them is short: 40 GB of commit room, and free memory, 45 GB for the scarab and 50 for the beetle, whose planes have three
exposures (an older render of such a stack began at 45 GB and the guard stopped it in its first plane). Everything else is the shared driver's: ticket, lock, stop under 10 GB, the
capture read only, a private copy of the placement map, a fresh cache. Mine too: the processor's fold, a limit of 60 minutes for its 15. Out: G:/strehl-work/qf-pitfit/whole/renders/<label>/.
BENCH_HOME holds stacks.json, never committed."""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import tomllib

HERE = pathlib.Path(__file__).resolve()
G = pathlib.Path('G:/strehl-work/qf-pitfit')
os.environ['BENCH_HOME'] = str(G / 'whole')
os.environ['BENCH_LANE'] = 'qf-pitfit'
os.environ['TEMP'] = os.environ['TMP'] = str(G / 'tmp')
sys.path.insert(0, str(HERE.parents[3] / 'scripts'))
from bench import render      # noqa: E402

render.LIMIT_S = 60 * 60
render.MACHINE['STREHL_GPU_FOLD'] = 'off'
ROOM, FREE = 40, {'scarab': 45, 'beetle': 50}
TRY = os.environ.get('WHOLE_TRY')                         # a rehearsal on made stacks: this folder holds store/ and renders/, and takes the folds
AT = pathlib.Path(TRY) if TRY else G / 'whole'
STORE = AT / 'store'
PLACE = {'beetle': '5248,3968,800,800', 'scarab': '4404,4200,800,800'}       # as kept by the lane that made the windows, in the master's own pixels
LABEL = {'scarab': 'green-scarab', 'beetle': 'black-jewel-beetle'}
# Fixed before a real pair was seen. Each is about one step of 255 of the picture: 1 % of the light is 0.45 % after a gamma of 2.2, 1.2 steps at white and fewer below;
# at black, where sRGB is a straight line of 12.92, one step is 0.0003 of the white point.
WHITE, BLACK = .01, .0003
LOOK = ('tone ', 'tone ground key', 'gamut', 'glint layer', 'detail')        # the names before the colon in a render's log


def commit_room():
    say = '[math]::Floor((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB)'
    return int(subprocess.run(['powershell', '-NoProfile', '-Command', say], capture_output=True, text=True, check=True).stdout)


def wait_for_room(which):
    """Before the ticket is taken, so that nobody waits behind this. A line whenever what is short changes, and every ten minutes."""
    said, when = None, 0
    while True:
        commit, free = commit_room(), render.available()
        short = [w for w, few in (('COMMIT ROOM: %d GB of the %d it asks for' % (commit, ROOM), commit < ROOM), ('FREE MEMORY: %.0f GB of the %d it asks for' % (free, FREE[which]), free < FREE[which])) if few]
        if not short:
            print('both rooms are there: commit %d GB, free memory %.0f GB' % (commit, free), flush=True)
            return
        kinds = [w.split(':')[0] for w in short]
        if kinds != said or time.time() - when > 600:
            print(time.strftime('%H:%M'), which, 'waits for', ' and for '.join(short) + ('' if len(short) == 2 else '; the other is there'), flush=True)
            said, when = kinds, time.time()
        time.sleep(30)


def given(log):
    """The look that a render's log says was applied: black, white and contrast; the highlight shoulder and the body's placing, if any; the ground key on or off; the gamut's knee on or off. The last line of a name counts: the preview's come first."""
    last = {x.partition(':')[0].strip(): x.partition(':')[2].strip() for x in log}
    tone = last['tone']
    black, white, contrast = map(float, re.search(r'black (-?[\d.]+), white (-?[\d.]+)(?: \(linear\))?, contrast ([\d.]+)', tone).groups())
    shoulder, body = re.search(r'highlight shoulder from ([\d.]+)', tone), re.search(r'body placed at ([\d.]+) with compression above it \(b (-?[\d.]+)', tone)
    key, knee = last.get('tone ground key'), last.get('gamut')
    return dict(black=black, white=white, contrast=contrast, shoulder=shoulder[1] if shoulder else 'none', body=tuple(map(float, body.groups())) if body else None,
                key='none' if key is None else 'off' if key.startswith('not applied') else 'on', knee='on' if knee and knee.startswith('knee on') else 'off')


def looks(program, which):
    """The look is worked out again from each render's own light: whether the two were given the same."""
    logs = {}
    for f in sorted((AT / 'renders' / LABEL[which]).glob('*/run.json'), key=lambda f: f.stat().st_mtime):
        if '.part-' not in f.parent.name and json.loads(f.read_text('utf-8'))['key']['program'] == render.sha(program):
            text = (f.parent / 'render.log').read_text('utf-8', 'replace')
            logs['form' if 'planes once more' in text else 'unset'] = text.splitlines()
    if len(logs) < 2:
        print(which, 'looks: nothing to compare yet;', 'there is only `%s`' % list(logs)[0] if logs else 'no render of this program is there')
        return
    for name in LOOK:
        print('---', name.strip())
        for arm in ('unset', 'form'):
            for x in [x for x in logs[arm] if x.partition(':')[0].strip() == name.strip()] or ['(no such line)']:
                print('   %-5s | %s' % (arm, x))
    a, b = given(logs['unset']), given(logs['form'])
    bent = a['body'] != b['body'] if None in (a['body'], b['body']) else a['body'][0] != b['body'][0] or abs(b['body'][1] - a['body'][1]) > WHITE * abs(a['body'][1])
    far = {'white point': abs(b['white'] / a['white'] - 1) > WHITE, 'black point': abs(b['black'] - a['black']) > BLACK * a['white'], 'contrast': a['contrast'] != b['contrast'],
           'highlight shoulder': a['shoulder'] != b['shoulder'], 'body': bent,
           'ground key': a['key'] != b['key'], 'knee': a['knee'] != b['knee']}
    print('judged: white %.5f and %.5f (%+.2f %%, allowed %.0f); black %.5f and %.5f (allowed %.5f); contrast %s and %s; highlight shoulder %s and %s; body placed and bent %s and %s (the bend within %.0f %%); ground key %s and %s; knee %s and %s. The other lines are for the reader.'
          % (a['white'], b['white'], 100 * (b['white'] / a['white'] - 1), 100 * WHITE, a['black'], b['black'], BLACK * a['white'], a['contrast'], b['contrast'], a['shoulder'], b['shoulder'], a['body'] or 'none', b['body'] or 'none', 100 * WHITE, a['key'], b['key'], a['knee'], b['knee']))
    other = [w for w, yes in far.items() if yes]
    print('THE TWO WERE GIVEN DIFFERENT LOOKS (%s): judge the two MASTERS under one look, not the two pictures.' % ', '.join(other) if other else 'the two were given one look: the pictures may be held against each other.')


def recipe(which, arm):
    """The chosen picture's recipe, or a copy of it with the form."""
    old = HERE.parents[2] / 'agent-toolbox-3/recipe' / (LABEL[which] + '.recipe.toml')
    if arm == 'unset':
        return old
    text = old.read_text('utf-8')
    assert text.count('\n[merge.why]\n') == 1 and 'pits' not in tomllib.loads(text)['merge']
    text = text.replace('\n[merge.why]\n', '\n[merge.why]\npits = { reason = "flat floors of dark pits beside glints; a render to look at the form, not a chosen picture", at = [%s] }\n'
                        % {'beetle': '[4328, 3143]', 'scarab': '[4190, 5240]'}[which])
    head, tail = text.split('\n[merge]\n')
    asks = 'arguments = ["--merge", "pyramid", "--srgb"]'
    assert head.count(asks) == 1
    head = head.replace(asks, asks[:-1] + ', "--keep-window", "%s", "--window-store", "%s"]' % (PLACE[which], (STORE / which).as_posix()))
    new = G / 'whole' / ('%s-form.recipe.toml' % LABEL[which])
    new.write_text(head + '\n[merge]\npits = "two-reads"\n' + tail, 'utf-8', newline='\n')
    return new


def check(program, which, arm):
    label, folder, mapped = render.find(LABEL[which])
    asked = recipe(which, arm)
    wants = tomllib.loads(asked.read_text('utf-8'))
    with tempfile.TemporaryDirectory(dir=G / 'tmp') as d:
        env = render.clean() | render.MACHINE | {'STREHL_CACHE_DIR': d, 'STREHL_WARPMAP': mapped}
        line = [program, 'stack', folder, *wants['engine']['arguments'], '--recipe', asked, '--out', d + '/p.tiff', '--linear-master', d + '/m.tiff', '--recipe-check']
        done = subprocess.run([str(c) for c in line], env=env, capture_output=True)
    same = render.sha(mapped) == wants['stack']['placement']
    print(which, arm, 'recipe accepted' if done.returncode == 0 else 'REFUSED: ' + done.stderr.decode('utf-8', 'replace').replace(str(folder), '<stack>'), '| its placement map' if same else '| ANOTHER PLACEMENT MAP')
    return done.returncode == 0 and same


program, *what = sys.argv[1:]
room = commit_room()
print('commit room %d GB (%d asked for), free memory %.1f GB (%s asked for)' % (room, ROOM, render.available(), ', '.join('%s %d' % f for f in FREE.items())))
if what == ['--check']:
    sys.exit(0 if all([check(program, w, a) for w in LABEL for a in ('unset', 'form')]) else 1)
which, arm = what
assert which in LABEL and arm in ('unset', 'form', 'window', 'looks')
if arm == 'looks':
    looks(program, which)
    sys.exit(0)
if arm == 'window':
    import numpy as np
    places = sorted((f for f in (STORE / which).glob('**/window.json') if json.loads(f.read_text('utf-8'))['switches'].get('STREHL_PYRAMID_PITS') == 'two-reads'), key=lambda f: f.stat().st_mtime)
    if not places:
        sys.exit('no place of a render with the form is kept: run `form` first')
    kept = places[-1]
    if len(places) > 1:
        print('the place was kept', len(places), 'times; the latest is taken:', kept.parent.name)
    head = json.loads(kept.read_text('utf-8'))
    (x0, y0, w, h), (x, y, a, b) = head['rect'], head['place']
    there = lambda f: np.fromfile(f, '<f4').reshape(-1, h, w)[:, y // 2 - y0:(y + b) // 2 - y0, x // 2 - x0:(x + a) // 2 - x0]
    whole, off = there(kept.parent / 'whole.f32'), {}
    for name, more in (('form', []), ('unset', ['--set', 'STREHL_PYRAMID_PITS=off'])):
        out = AT / (which + '-window-' + name)
        seen = render.run('whole-window-%s-%s' % (which, name), render.START_GB, [program, 'window', kept.parent, '--as-filled', *more, '--on', 'processor', '--out', out], env={'STREHL_DECODE_THREADS': '4', 'STREHL_PYRAMID_WORKERS': '2'})
        if seen['exit']:
            sys.exit('the window was not folded')
        d = np.abs(whole - there(out / 'light-processor.f32'))
        off[name] = d.max()
        print(which, name, 'at the place: %d of %d values differ from the whole render, by %.4f DN at most' % ((d > 0).sum(), d.size, d.max()))
    acts = (there(AT / (which + '-window-form') / 'pits-processor.f32') > .5).mean()
    good = {'the whole is the window (1 DN)': off['form'] <= 1, 'without the form it is not (must fail)': off['unset'] > 1, 'the form is at work there (mask over a half at 1 % of the sites)': acts >= .01}
    print('mask over a half at %.1f %% of the place' % (100 * acts), good)
    sys.exit(0 if all(good.values()) else 1)
if not check(program, which, arm):
    sys.exit('not started')
assert not TRY
wait_for_room(which)
turn = render.held                                       # the driver's own start line is 27 GB, bound to its name: this stack's stands in its place, asked again at the head of the queue
render.held = lambda what, need=None: turn(what, FREE[which])
seen = render.fold(LABEL[which], recipe=recipe(which, arm), program=program, keep_picture=True)
beside = pathlib.Path(seen['folder']) / 'master.pits.json'
if beside.exists():
    print('the form, over the whole picture (written_by_clamp: of the px where it acts, the share that the last clamp still writes, flat places):', beside.read_text('utf-8').strip())
print({k: seen.get(k) for k in ('folder', 'master', 'exit', 'stopped', 'peak_private_gb', 'peak_working_set_gb', 'lowest_free_gb', 'seconds_not_a_timing', 'host_load_percent')})
looks(program, which)
sys.exit(0 if seen['master'] else 1)
