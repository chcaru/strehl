"""The live trial of a recipe in a stack: does the desktop, the receiver or Compact harm `recipe/`, or `recipe/` them?

    python trial.py T prepare --installed FOLDER     T: a new folder in scratch. FOLDER: that of the installed Strehl; it is copied, and read only
    python trial.py T render | compact | receiver | end                              one at a time
    python trial.py T desktop | newest --the-root-allows-it                          not to be run yet: `desktop` first, then `newest`

Each step prints HOLDS or DOES NOT HOLD, and ends with 1 where something does not hold. Every stack is a made one: no capture is read, and none
is written. Every program that is started is the copy in T, and gets LOCALAPPDATA, APPDATA, USERPROFILE, TEMP and TMP in T; each is ended by
its own number, and no other program is touched. The settings name no host, so nothing here can reach the rig or a house. `desktop` and `newest` start the desktop without a
window, `receiver` a receiver that listens on this PC alone. `render` takes its turn at the graphics card: BENCH_LOCKS names the folder of the turns.
Nothing is deleted here but one file of a made stack, by its name: T is taken away by hand at the end.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
wrong = []


def holds(what, true, more=''):
    print(('HOLDS         ' if true else 'DOES NOT HOLD ') + what + (f': {more}' if more and not true else ''), flush=True)
    wrong.extend([] if true else [what])


def shell(t):
    """The one environment of everything that is started here, this program too: nothing in it leads out of T."""
    keep = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'BENCH_', 'RAYON_')) or k in ('BENCH_LOCKS', 'BENCH_LANE')}
    own = {'LOCALAPPDATA': 'local', 'APPDATA': 'roaming', 'USERPROFILE': '.', 'TEMP': 'tmp', 'TMP': 'tmp', 'STREHL_CACHE_DIR': 'cache',
           'BENCH_HOME': 'home', 'BENCH_STORE': 'home', 'BENCH_KEPT': 'kept', 'BENCH_PROGRAM': 'bin/strehl-cli.exe'}
    os.environ.clear()
    os.environ.update(keep | {k: str((t / v).resolve()) for k, v in own.items()} | {'OPENBLAS_NUM_THREADS': '4', 'OMP_NUM_THREADS': '4'})


def clean(t):
    """No settings of anybody lie in T: what is started here can only find what this program wrote."""
    for name in ('Strehl', 'StrehlCaptureReceiver'):
        if (t / 'local' / name / 'capture.json').exists() or (t / 'local' / name / 'receiver.json').exists():
            sys.exit(f'STOP: settings lie in {t / "local" / name}. Nothing was started')
    said = json.loads((t / 'settings/no-rig.json').read_text('utf-8'))
    if said['controller'] or said['pairing_key'] or not pathlib.Path(said['receiver_config']).is_relative_to(t):
        sys.exit('STOP: the settings of the trial name a host. Nothing was started')


def runs(t, **names):
    (t / 'settings/receiver.runs.json').write_text(json.dumps({n.replace('_', '-'): str(t / 'runs' / n.replace('_', '-')) for n in names}), 'utf-8')


def recipe_of(snap):
    if not (seen := {k: v for k, v in snap.items() if k.startswith('recipe')}):
        sys.exit('STOP: no recipe lies in this stack, so nothing can be seen here')
    return seen


def cli(t, *words, **more):
    ran = subprocess.run([str(t / 'bin/strehl-cli.exe'), *map(str, words)], env=os.environ | more, capture_output=True, encoding='utf-8', errors='replace')
    (t / 'out' / f'{words[0]}-{pathlib.Path(words[1]).name}.log').write_text(ran.stdout + ran.stderr, 'utf-8')
    return ran.returncode


def prepare(t, a):
    if t.exists() or not a.installed:
        sys.exit('T is a new folder, and --installed names the folder of the installed Strehl')
    from bench import closed
    closed.refuse(t)
    for name in ('local', 'roaming', 'tmp', 'cache', 'home', 'kept', 'out', 'settings', 'runs', 'made'):
        (t / name).mkdir(parents=True)
    shutil.copytree(a.installed, t / 'bin')
    (t / 'settings/no-rig.json').write_text(json.dumps({'controller': '', 'pairing_key': '', 'lan': '10.0.0.0/24',
                                                       'receiver_config': str(t / 'settings/receiver.json')}), 'utf-8')
    shell(t)
    clean(t)
    from bench import keep_recipe, made_stack, render, run_recipe
    made = made_stack(t / 'made')
    for name in ('one', 'two', 'four', 'five'):
        at = t / 'runs' / f'stack-{name}'
        shutil.copytree(made.stack, at)
        (at / 'manifest.json').write_text(json.dumps({'capture_kind': 'plan'}), 'utf-8')
        (at / 'result.json').write_text('{}', 'utf-8')
        week = time.time() - 7 * 86400
        for p in (*at.iterdir(), at):
            os.utime(p, (week, week))
    for name in ('two', 'four', 'five'):
        at = t / 'runs' / f'stack-{name}'
        was = at.stat().st_mtime_ns
        seen = render.fold(at)
        keep_recipe(at, 'trial', 'the made beetle', merges={'all': seen}, pictures={'all.tiff': pathlib.Path(seen['folder'], 'master.tiff')})
        holds(f'a recipe was laid into stack-{name}, and the time of its folder is that of last week', at.stat().st_mtime_ns == was)
        holds(f'and nothing hinders it but what the store lacks of Python, stack-{name}', not [s for s in run_recipe(at, 'trial') if 'not in BENCH_KEPT' not in s])
    (t / 'prepared').write_text('', 'utf-8')


def snapshot(at):
    from bench import withstack_look
    return withstack_look.snapshot(at)


def render(t, a):
    from bench import render as merging
    was, hashes = snapshot(t / 'runs/stack-two'), []
    for name in ('one', 'two'):
        with merging.whole('a merge of the trial of recipes', t / f'runs/stack-{name}'):        # its turn at the card and the room for it
            code = cli(t, 'stack', t / f'runs/stack-{name}', '--merge', 'pyramid', '--srgb', '--out', t / f'out/{name}.tiff', '--linear-master', t / f'out/{name}-master.tiff',
                       STREHL_PIXEL_SHIFT='remosaic')       # it solves the placement anew, and keeps it in STREHL_CACHE_DIR
        holds(f'stack-{name} was merged', code == 0, f'out/stack-stack-{name}.log')
        hashes.append(hashlib.sha256((t / f'out/{name}-master.tiff').read_bytes()).hexdigest() if code == 0 else name)
    if wrong:
        return
    import tifffile
    same = hashes[0] == hashes[1] or (tifffile.imread(t / 'out/one-master.tiff') == tifffile.imread(t / 'out/two-master.tiff')).all()
    holds('the merge is the same with a recipe beside the shots and without', same)
    holds('stack-two is as it was, every byte and time', snapshot(t / 'runs/stack-two') == was)


class Desktop:
    """The copy of the desktop, without a window, and what it answers. Its settings are the empty ones of the trial."""

    def __init__(self, t, *words):
        clean(t)
        self.t, self.file = t, t / f'session-{secrets.token_hex(3)}.json'
        said = self._ask('launch', '--output-dir', t / 'out', '--catalog', t / f'{self.file.stem}.projects.json', '--capture-settings', t / 'settings/no-rig.json', *words)
        self.pid = said['data']['pid']
        started(t, self.pid)
        print(f'the desktop runs as {self.pid}')

    def _ask(self, *words, may_fail=False):
        ran = subprocess.run([sys.executable, str(ROOT / 'scripts/strehl-control.py'), '--exe', str(self.t / 'bin/Strehl.exe'), '--session-file', str(self.file), *map(str, words)],
                             env=os.environ, capture_output=True, encoding='utf-8', errors='replace')
        if ran.returncode:
            for pid in re.findall(r'launched PID (\d+)', ran.stdout + ran.stderr):
                started(self.t, int(pid))
            if may_fail:
                return None
            sys.exit(f'the control of the desktop said: {(ran.stdout + ran.stderr)[-600:]}\nIf that desktop still runs: `end`')
        return json.loads(ran.stdout.strip().splitlines()[-1])

    def look(self):
        return self._ask('snapshot')['data']

    def do(self, **command):
        (self.t / 'ask.json').write_text(json.dumps({'expected_revision': self.look()['revision'], 'command': command}), 'utf-8')
        return self._ask('call', '--request', self.t / 'ask.json')

    def until(self, true, seconds):
        end = time.time() + seconds
        while not true(now := self.look()['result']) and time.time() < end:
            time.sleep(1)
        return now

    def close(self):
        """It refuses while it opens, develops, reads the data of the camera or saves its history, so it is asked again for a minute."""
        end = time.time() + 60
        while self._ask('shutdown', may_fail=True) is None and time.time() < end:
            time.sleep(2)
        time.sleep(3)
        stop(self.t)                                    # what is left of it then, by its number


def started(t, pid=None):
    """The numbers of the programs that this trial started; with a number, that one is written down too."""
    file = t / 'started.json'
    seen = json.loads(file.read_text('utf-8')) if file.is_file() else []
    if pid:
        file.write_text(json.dumps(seen + [pid]), 'utf-8')
    return seen + ([pid] if pid else [])


def stop(t):
    """End the programs that this trial started, each by its number, and those that they started. A number is used again by Windows, so the
    file must lie in T/bin besides: nobody else has it there."""
    text = ("$all = @(Get-CimInstance Win32_Process); $ours = @($env:TRIAL_PIDS -split ',' | ForEach-Object { [int]$_ }); "
            "do { $n = $ours.Count; $ours = @($ours + @($all | Where-Object { $ours -contains $_.ParentProcessId } | ForEach-Object { [int]$_.ProcessId }) | "
            "Sort-Object -Unique) } while ($ours.Count -ne $n); "
            "$all | Where-Object { $ours -contains $_.ProcessId -and $_.ExecutablePath -and $_.ExecutablePath.StartsWith($env:TRIAL_BIN, 'OrdinalIgnoreCase') } | "
            "ForEach-Object { \"$($_.ProcessId) $($_.Name)\"; Stop-Process -Id $_.ProcessId -Force }")
    if not (pids := started(t)):
        return print('nothing was started')
    ran = subprocess.run(['powershell', '-NoProfile', '-Command', text], capture_output=True, text=True,
                         env=os.environ | {'TRIAL_BIN': str(t / 'bin') + os.sep, 'TRIAL_PIDS': ','.join(map(str, pids))})
    print('ended:', ran.stdout.split() or 'nothing was left running', ran.stderr[-300:])


def desktop(t, a):
    was, ready = snapshot(t / 'runs/stack-two'), lambda s: s.get('source_count') and not s['busy']['opening']
    recipe_of(was)
    plain = Desktop(t, '--source', t / 'runs/stack-one')
    try:
        shots = plain.until(ready, 60).get('source_count')
    finally:
        plain.close()
    d = Desktop(t, '--source', t / 'runs/stack-two')
    try:
        now = d.until(ready, 60)
        holds('the desktop counts as many shots with a recipe beside them as without', shots and now.get('source_count') == shots, f'{shots} and {now.get("source_count")}')
        d.do(operation='start_stack')
        d.until(lambda s: s['busy']['stack'], 20)
        now = d.until(lambda s: not s['busy']['stack'], 600)
        holds('it was merged there without a complaint', not now['busy']['stack'] and not now.get('error'), f'{now.get("error")} {now.get("status")}')
        holds('and a picture came of it', bool([p for p in (t / 'out').rglob('*.tif*') if p.name.split('.')[0] not in ('one', 'two', 'one-master', 'two-master')]))
    finally:
        d.close()
    holds('stack-two is as it was, every byte and time', snapshot(t / 'runs/stack-two') == was)


def compact(t, a):
    from bench import run_recipe
    at = t / 'runs/stack-four'
    was = snapshot(at)
    holds('Compact ended well', cli(t, 'compact', at, '--apply') == 0, 'out/compact-stack-four.log')
    now = snapshot(at)
    holds('the recipe has every byte and time', recipe_of(now) == recipe_of(was))
    said = [s for s in run_recipe(at, 'trial') if 'was compacted' in s]
    holds('and it names all 64 shots as compacted', len(said) == 64, str(len(said)))


def receiver(t, a):
    clean(t)
    at, key = t / 'runs/stack-five', secrets.token_hex(24)
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    (t / 'settings/receiver.json').write_text(json.dumps({'bind': f'127.0.0.1:{port}', 'lan': '10.0.0.0/24', 'key': key, 'folder': str(t / 'runs'), 'compress_raw': False}), 'utf-8')
    runs(t, stack_five=1)                               # before the start: a folder that is there and that it does not know is refused
    was = snapshot(at)

    def ask(how, way, body=b''):
        r = urllib.request.Request(f'http://127.0.0.1:{port}{way}', data=body, method=how,
                                   headers={'Authorization': f'Bearer {key}', 'x-content-sha256': hashlib.sha256(body).hexdigest(), 'Content-Type': 'application/octet-stream'})
        try:
            with urllib.request.urlopen(r, timeout=60) as answer:
                return answer.status, answer.read(400).decode('utf-8', 'replace')
        except urllib.error.HTTPError as why:
            return why.code, why.read(400).decode('utf-8', 'replace')
        except OSError as why:
            return 0, str(why)
    with open(t / 'out/receiver.log', 'w') as log:
        p = subprocess.Popen([str(t / 'bin/Strehl.exe'), '--capture-receiver', '--config', str(t / 'settings/receiver.json')], env=os.environ, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    started(t, p.pid)
    try:
        for _ in range(60):
            if (seen := ask('GET', '/api/status'))[0] == 200 or p.poll() is not None:
                break
            time.sleep(.5)
        holds('the receiver answers', seen[0] == 200, f'{seen}, out/receiver.log')
        seen = ask('POST', '/api/runs/stack-five')
        holds('it knows stack-five', seen[0] == 200, str(seen))
        for name in ('manifest.json', 'events.jsonl', 'result.json', 'frame-000099.ARW'):
            body = (at / name).read_bytes() if (at / name).is_file() else sorted(at.glob('*.ARW'))[0].read_bytes()
            body += b'{"event":"trial"}\n' * (name == 'events.jsonl')       # the journal grows: that one is written anew
            seen = ask('PUT', f'/api/files/stack-five/{name}', body)
            holds(f'it takes {name}', seen[0] == 200, str(seen))
    finally:
        p.terminate()
        p.wait(30)
    now = snapshot(at)
    holds('the shot came in', (at / 'frame-000099.ARW').is_file())
    holds('the recipe has every byte and time', recipe_of(now) == recipe_of(was))


def newest(t, a):
    """stack-six is a capture that has no end. The desktop takes the run that changed last for the one that runs."""
    five, six = t / 'runs/stack-five', t / 'runs/stack-six'
    if six.exists():
        sys.exit('stack-six is there: this step ran before. It needs a new T')
    shutil.copytree(t / 'runs/stack-one', six)
    (six / 'result.json').unlink()
    if not (t / 'settings/receiver.json').is_file():
        sys.exit('the step `receiver` comes first')
    runs(t, stack_five=1, stack_six=1)
    week = time.time() - 7 * 86400
    for p in (*five.iterdir(), five):                   # as the laying left it: the step before brought a shot in
        os.utime(p, (week, week))
    os.utime(six / 'events.jsonl')
    d = Desktop(t, '--capture')
    name = lambda s: pathlib.Path(((s.get('capture') or {}).get('in_progress') or {}).get('folder') or 'none').name
    try:
        holds('with the recipe laid into stack-five, stack-six is the one that runs', name(d.until(lambda s: name(s) == 'stack-six', 40)) == 'stack-six')
        os.utime(five, (time.time() + 5,) * 2)
        seen = name(d.until(lambda s: name(s) != 'stack-six', 40))
        holds('CONTROL: with the time of stack-five set to now, it is not named any more', seen != 'stack-six', seen)
        os.utime(five, (week, week))
        holds('and with the old time given back it is named again', name(d.until(lambda s: name(s) == 'stack-six', 40)) == 'stack-six')
    finally:
        d.close()                                       # the checker that the desktop starts for stack-six too: it is its child


def end(t, a):
    stop(t)
    print(f'Read what the steps said, then delete {t}')


if __name__ == '__main__':
    ask_ = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask_.add_argument('t', type=pathlib.Path)
    ask_.add_argument('step', choices=('prepare', 'render', 'desktop', 'compact', 'receiver', 'newest', 'end'))
    ask_.add_argument('--installed', type=pathlib.Path)
    ask_.add_argument('--the-root-allows-it', action='store_true')
    given = ask_.parse_args()
    if given.step in ('desktop', 'newest') and not given.the_root_allows_it:
        sys.exit(f'`{given.step}` starts the desktop, and is not to be run yet: the root says when')
    top = given.t.resolve()
    if given.step != 'prepare':
        if not (top / 'prepared').is_file():
            sys.exit('T was not prepared to the end: delete it, and call `prepare` again')
        shell(top)
    globals()[given.step](top, given)
    sys.exit(f'{len(wrong)} did not hold' if wrong else 0)
