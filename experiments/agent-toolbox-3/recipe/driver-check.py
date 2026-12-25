"""Each promise of scripts/bench/render.py against an input that breaks it. Uses its own lock folder and no engine.

    python -B driver-check.py <scratch folder> [<strehl program>]

With a program, its marks are compared with the driver's for every switch of the register (`--recipe-check`, no render).
"""
import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import time
import tomllib

import psutil

DRIVER = pathlib.Path(__file__).resolve().parents[3] / 'scripts/bench/render.py'
S = pathlib.Path(sys.argv[1]).resolve() / 'driver-check'
for _ in range(50):          # a watcher of an earlier run may still stand in it for a second
    shutil.rmtree(S, ignore_errors=True)
    if not S.exists():
        break
    time.sleep(.1)
(S / 'locks/queue').mkdir(parents=True)
(S / 'home').mkdir()
LOCK, QUEUE, MEMORY = S / 'locks/gpu.lock', S / 'locks/queue', S / 'memory.txt'
MEMORY.write_text('20')
ENV = os.environ | {'BENCH_HOME': str(S / 'home'), 'BENCH_LANE': 'check', 'BENCH_LOCKS': str(S / 'locks'),
                    'BENCH_MEMORY_TEST': str(MEMORY)}
SLEEP = [sys.executable, '-c', 'import time; time.sleep(%s)']
failed = []


def say(what, good, seen=''):
    print('%s  %s  %s' % ('PASS' if good else 'FAIL', what, seen), flush=True)
    if not good:
        failed.append(what)


def start(name, seconds, need=1):
    return subprocess.Popen([sys.executable, '-B', str(DRIVER), 'run', name, str(need), '--', SLEEP[0], SLEEP[1],
                             SLEEP[2] % seconds], env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)


def until(true, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
        if true():
            return True
        time.sleep(.1)
    return False


def free():
    return not LOCK.exists() and not list(QUEUE.iterdir())


def owner():
    try:
        return (LOCK / 'owner.txt').read_text()
    except OSError:
        return ''


def refused(*words):
    r = subprocess.run([sys.executable, '-B', str(DRIVER), *map(str, words)], env=ENV, capture_output=True, text=True)
    return r.returncode != 0 and 'REFUSED' in r.stderr, r.stderr.strip().splitlines()[-1][:150] if r.stderr else ''


# Places
stack = S / 'capture'
stack.mkdir()
(stack / 'frame-1.ARW').write_bytes(b'x')
(S / 'home/stacks.json').write_text(json.dumps({'stacks': {'one': {'path': str(stack)}}, 'closed': [str(S / 'shut')]}))
(S / 'shut').mkdir()
(S / 'shut/frame-1.ARW').write_bytes(b'x')
program = ['--program', sys.executable]
say('an output inside a capture folder is refused', *refused('fold', 'one', *program, '--out', stack / 'deep/er'))
say('an output in the owner\'s library is refused',
    *refused('fold', 'one', *program, '--out', pathlib.Path.home() / 'Pictures/Strehl/x'))
say('a closed place is refused', *refused('fold', S / 'shut', *program))
say('an unknown stack is refused', *refused('fold', 'nobody', *program))

# A render ended by hand, and by force
for how in ('Ctrl+Break', 'by force'):
    p = start('stop', 60)
    until(lambda: 'check stop' in owner())
    until(lambda: len(psutil.Process(p.pid).children()) >= 2)
    children = [c for c in psutil.Process(p.pid).children() if '_watch' not in c.cmdline()]
    if how == 'by force':
        p.kill()
    else:
        p.send_signal(signal.CTRL_BREAK_EVENT)
    p.wait()
    say('stopped %s: lock and ticket given back, its program ended' % how,
        until(free) and until(lambda: not any(c.is_running() for c in children)), '%d program(s)' % len(children))

# Memory
p = start('memory', 60)
until(lambda: owner())
time.sleep(1)
MEMORY.write_text('9.5')
text = p.communicate(timeout=30)[0]
say('memory under the line stops the job in order', p.returncode == 1 and free() and 'stopped: 9.5 GB' in text,
    text.strip().splitlines()[-1])
p = start('need', 1, need=15)
time.sleep(6)
waited = not LOCK.exists()
MEMORY.write_text('20')
say('a job waits for its memory', waited and p.wait(timeout=30) == 0 and free())

# Two at once, a dead ticket, the quiet flag
(QUEUE / '20000101T000000Z-gone-999999996.txt').write_text('gone x\nborn 999999996 1000.0\n')
runs, seen = [start('a', 3), start('b', 3)], []
while any(r.poll() is None for r in runs):
    if (now := owner()[:9]) and now not in seen:
        seen.append(now)
    time.sleep(.05)
say('two calls at once take turns, past a ticket whose program is gone',
    sorted(seen) == ['check a p', 'check b p'] and all(r.returncode == 0 for r in runs), seen)
(QUEUE / '20000101T000000Z-gone-999999996.txt').unlink(missing_ok=True)      # the next that waits removed it
(S / 'locks/quiet.flag').write_text('')
p = start('quiet', 1)
time.sleep(5)
still = free()
(S / 'locks/quiet.flag').unlink()
say('under the quiet flag nothing starts, and no ticket waits', still and p.wait(timeout=30) == 0 and free())

# A number in a ticket's name is no dead program: a lane's name may end in digits, and Git Bash counts for itself
number = next(n for n in range(2000, 9999, 4) if not psutil.pid_exists(n))
ticket = QUEUE / ('20000101T000000Z-lane-%d.txt' % number)
ticket.write_text('lane')
p = start('name', 1)
time.sleep(6)
waited = p.poll() is None and not LOCK.exists()
ticket.unlink()
say('a ticket that does not say which program wrote it is not jumped', waited and p.wait(timeout=30) == 0 and free())

# Renders, with a stand-in for the engine: python runs a file called `stack` in the folder it is started in
(S / 'home/stack').write_text('''
import os, pathlib, sys
words = sys.argv[1:]
if '--recipe-check' not in words:
    pathlib.Path(words[words.index('--linear-master') + 1]).write_text(os.environ.get('STREHL_TONE_GROUND', 'by recipe'))
    if (pathlib.Path(words[0]) / 'arriving').exists():
        (pathlib.Path(words[0]) / 'frame-2.ARW').write_bytes(b'y')
''')


def render(*words, before=''):
    """One call of `fold`, after `before` was run in the driver: (exit code, folder of the result, all it said)."""
    code = 'import sys; sys.path.insert(0, %r); import render; %s\ntry: sys.exit(render.main(sys.argv[1:]))\n' \
           'except render.Refused as r: sys.exit("REFUSED: %%s" %% r)' % (str(DRIVER.parent), before or 'pass')
    r = subprocess.run([sys.executable, '-B', '-c', code, 'fold', 'one', *program, *map(str, words)], env=ENV,
                       cwd=S / 'home', capture_output=True, text=True)
    return r.returncode, next((x for x in r.stdout.splitlines() if x.startswith(str(S / 'home'))), ''), r.stdout + r.stderr


def made(folder):
    return tomllib.loads((pathlib.Path(folder) / 'master.tiff.made.toml').read_text('utf-8'))


MEMORY.write_text('40')
_, first, _ = render()
_, again, text = render()
_, other, _ = render(before="render.DESKTOP['STREHL_TONE_GROUND'] = 'off'")
_, third, _ = render(before="render.MACHINE['STREHL_DECODE_THREADS'] = '2'")
_, fourth, _ = render(before="render.ARGUMENTS.append('--binned')")
say('the same call returns its render, and a change of the driver\'s own settings renders anew',
    bool(first) and first == again and 'made before' in text and len({first, other, third, fourth}) == 4)
code, _, text = render('--set', 'STREHL_GLINT_LAYER_RNG=layer')
say('a misspelt switch is refused', code != 0 and 'REFUSED: STREHL_GLINT_LAYER_RNG is no switch' in text)
code, _, text = render('--set', 'STREHL_GLINT_LAYER_RING=layers')
say('a value that the switch does not take is refused', code != 0 and 'does not take' in text)
_, by_hand, _ = render('--set', 'STREHL_GLINT_LAYER_RING=layer')
say('a render by hand carries its marks and debts, an ordinary one none',
    made(by_hand)['marks'] == ['NOT CLEARED', 'NOT TIMED'] and 'glint' in str(made(by_hand)['owed']).lower()
    and made(first)['marks'] == [], made(by_hand)['marks'])
recipe = S / 'b.recipe.toml'
recipe.write_bytes(b'\xef\xbb\xbfformat = 0\n[engine]\narguments = ["--srgb"]\n')
code, first, _ = render('--recipe', recipe)
say('a recipe with a byte-order mark is taken', code == 0)
code, other, _ = render('--recipe', recipe, before="render.MACHINE['STREHL_DECODE_THREADS'] = '2'")
say('a recipe is rendered anew after such a change too', code == 0 and other and other != first)
recipe.write_text('format = [')
code, _, text = render('--recipe', recipe)
left = [*(S / 'home').rglob('*.part-*'), *(S / 'home/work').glob('*')]
say('a recipe that cannot be read is a refusal and leaves nothing behind', 'REFUSED' in text and 'Traceback' not in text
    and not left, left)
(stack / 'arriving').write_text('')
code, folder, text = render('--set', 'STREHL_GLINT_LAYER_CORE=12')
say('a render whose capture changed is not kept', code != 0 and 'failed' in folder and 'the capture changed' in text)
(stack / 'arriving').unlink()

# The driver's marks and the engine's, for every switch that is not the machine's
if len(sys.argv) > 2:
    sys.path.insert(0, str(DRIVER.parent))
    import recipe as recipes
    import render as driver
    register = tomllib.loads(driver.REGISTER.read_text('utf-8'))
    asked = {}
    for name, s in register.items():
        if name.startswith('STREHL_') and s['rung'] != 'machine':
            odd = [v for v in s.get('values', []) if not any(driver._same(v, d) for d in [s['default'], *s.get('shipped', [])])]
            hi = '%d' % s['range'][1] if 'range' in s else 'x'
            asked[name] = odd[-1] if odd else ','.join([hi] * s.get('count', 1))
    place = {name: 'merge' if register[name]['stage'] == 'merge' else 'engine.settings' for name in asked}
    text = 'format = 0\n[stack]\nfiles = "%s"\n' % recipes.identity(stack)
    for section in ('engine.settings', 'merge'):
        text += '[%s]\n' % section + ''.join('%s = "%s"\n' % (n, asked[n]) for n in asked if place[n] == section)
    recipe.write_text(text)
    r = subprocess.run([sys.argv[2], 'stack', str(stack), '--recipe-check', '--recipe', str(recipe)], env=driver.clean() if
                       os.environ.setdefault('BENCH_HOME', str(S / 'home')) else None, capture_output=True, text=True)
    engine, name = {}, None
    for line in r.stderr.splitlines():
        if line.startswith('  ') and '  [' in line and line.rsplit('  ', 1)[-1] in asked:
            name = line.rsplit('  ', 1)[-1]
            engine[name] = (line.split('  [')[1].split(']')[0].split(', '), [])
        elif name and line.startswith('      owed: '):
            engine[name][1].append(line[12:])
        else:
            name = None
    mine = {n: (m, d) for n, _, m, d in driver.marks(asked)}
    wrong = [n for n in asked if engine.get(n) != mine.get(n, (['default'], []))]
    say('driver and engine give %d switches the same marks and debts' % len(asked), len(engine) == len(asked) and not wrong,
        wrong[:4] or r.stderr[-200:] if len(engine) != len(asked) or wrong else '')

until(lambda: shutil.rmtree(S, ignore_errors=True) or not S.exists())
sys.exit(bool(failed))
