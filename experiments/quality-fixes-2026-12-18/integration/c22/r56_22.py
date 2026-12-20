"""Candidate 22 (a copy of r56_21.py; the owner's three files copied fresh into c22\\r56\\owner on 12-20). Candidate 21: rule 56 for the owner's saved files that a desktop reads at start: the library
(`projects.json`) and the presets (`develop-presets.json`, `export-presets.json`). Scratch copies only.

    python -I r56_20.py C20_EXE C19_EXE OUT.json

1. A scratch state folder gets copies of the three files (from c20\\r56\\owner, copied there once from the owner's
   folder; the owner's files are not opened again here). The library copy's `selected` is cleared, so no
   photograph (whose edits live in the owner's run folder) is opened.
2. Candidate 20 starts headless on that folder (`--catalog` the copy, so the presets beside it are the copies), with
   a dead-end Capture settings file written here, a scratch LOCALAPPDATA and output. Its snapshot is read (the
   library's runs, the export presets it lists), then it shuts down cleanly. The three files are hashed.
3. Candidate 19 starts on the same folder, as left by candidate 20: the same reads, a clean shutdown, hashes.
4. Candidate 20 once more on that folder, as left by candidate 19.
5. An offscreen Library screenshot from each build, each on a fresh copy of the three files: compared pixel by pixel.
The listings (name, size, modification time) of every run folder the library names are taken before and after:
nothing may be written there.
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

ROOT = pathlib.Path(r'C:\strehl-scratch\impl\integration\c22\r56')
OWNER = ROOT / 'owner'
REPO = pathlib.Path(r'C:\strehl-scratch\impl\wt\integration')
FILES = ('projects.json', 'develop-presets.json', 'export-presets.json')
c20, c19, outp = sys.argv[1:4]


def sha(p):
    p = pathlib.Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def run_dirs():
    j = json.loads((OWNER / 'projects.json').read_text(encoding='utf-8'))
    out = []
    for r in j.get('runs', []):
        d = (r.get('directory') or '').replace('\\\\?\\', '')
        if d.startswith('\\\\?\\'):
            d = d[4:]
        if d:
            out.append(d)
    return sorted(set(out))


def listing(dirs):
    h = hashlib.sha256()
    n = 0
    for d in dirs:
        p = pathlib.Path(d)
        if not p.is_dir():
            h.update(('missing %s\n' % d).encode())
            continue
        for f in sorted(p.rglob('*')):
            try:
                st = f.stat()
            except OSError:
                continue
            h.update(('%s %d %d\n' % (f, st.st_size, st.st_mtime_ns)).encode())
            n += 1
    return h.hexdigest(), n


def fresh(state):
    if state.exists():
        shutil.rmtree(state)
    state.mkdir(parents=True)
    for f in FILES:
        shutil.copy2(OWNER / f, state / f)
    # No photograph opened at start: the open photograph's edits live in its run folder (the owner's), so the
    # library copy's selection is cleared. Every other field is the owner's, unchanged.
    j = json.loads((state / 'projects.json').read_text(encoding='utf-8'))
    j['selected'] = None
    (state / 'projects.json').write_text(json.dumps(j, indent=2), encoding='utf-8')
    return state


def setup(work):
    for sub in ('local', 'out', 'desk'):
        (work / sub).mkdir(parents=True, exist_ok=True)
    (work / 'capture.json').write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / 'receiver.json')}), encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
    env['LOCALAPPDATA'] = str(work / 'local')
    return env


def headless(exe, work, state, label):
    env = setup(work)
    session = work / 'desk' / ('%s.json' % label)
    ctl = [sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe, '--session-file',
           str(session), '--timeout', '120']

    def call(*args):
        p = subprocess.run(ctl + list(args), capture_output=True, text=True, env=env)
        try:
            return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return p.returncode, {'raw': (p.stdout + p.stderr)[-600:]}

    r = {'label': label, 'exe_sha256': sha(exe), 'before': {f: sha(state / f) for f in FILES}}
    p = subprocess.run(ctl + ['launch', '--capture-settings', str(work / 'capture.json'), '--output-dir',
                              str(work / 'out'), '--catalog', str(state / 'projects.json')],
                       capture_output=True, text=True, env=env)
    r['launch'] = [p.returncode, (p.stdout + p.stderr).strip()[-300:]]
    time.sleep(8)
    rc, snap = call('snapshot')
    d = (snap.get('data') or {}) if isinstance(snap, dict) else {}
    d = d.get('result') or d
    r['snapshot_exit'] = rc
    r['snapshot_keys'] = sorted(d.keys())[:40]
    runs = d.get('runs') or (d.get('library') or {}).get('runs') or d.get('projects')
    r['runs_listed'] = len(runs) if isinstance(runs, list) else None
    exp = d.get('export_capabilities') or {}
    r['export_presets'] = json.dumps(exp, sort_keys=True)[:1500]
    r['errors'] = [str(v)[:300] for k, v in d.items() if 'error' in k.lower() and v]
    rc, _ = call('shutdown')
    r['shutdown'] = rc
    time.sleep(2)
    r['after'] = {f: sha(state / f) for f in FILES}
    r['changed'] = [f for f in FILES if r['after'][f] != r['before'][f]]
    log = pathlib.Path(str(session) + '.log')
    r['log_errors'] = [x for x in (log.read_text(errors='replace').splitlines() if log.exists() else [])
                       if 'error' in x.lower() or 'warn' in x.lower() or 'panic' in x.lower()][:30]
    return r


def shot(exe, work, state, png):
    env = setup(work)
    p = subprocess.run([sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe,
                        '--timeout', '300', 'screenshot', '--route', 'library', '--catalog',
                        str(state / 'projects.json'), '--capture-settings', str(work / 'capture.json'),
                        '--output-dir', str(work / 'out'), '--size', '1680x1050', '--png', str(png)],
                       capture_output=True, text=True, env=env)
    return [p.returncode, (p.stdout + p.stderr).strip()[-300:]]


res = {'start': time.strftime('%Y-%m-%d %H:%M:%S'), 'owner_copies': {f: sha(OWNER / f) for f in FILES}}
dirs = run_dirs()
res['run_folders'] = len(dirs)
res['listing_before'] = listing(dirs)
state = fresh(ROOT / 'state-a')
res['c20_first'] = headless(c20, ROOT / 'w-c20-1', state, 'c20-1')
res['c19_after_c20'] = headless(c19, ROOT / 'w-c19-1', state, 'c19-1')
res['c20_after_c19'] = headless(c20, ROOT / 'w-c20-2', state, 'c20-2')
shots = ROOT / 'shots'
if shots.exists():
    shutil.rmtree(shots)
shots.mkdir()
res['shot_c19'] = shot(c19, ROOT / 'w-shot-c19', fresh(ROOT / 'state-s19'), shots / 'library-c19.png')
res['shot_c20'] = shot(c20, ROOT / 'w-shot-c20', fresh(ROOT / 'state-s20'), shots / 'library-c20.png')
try:
    from PIL import Image, ImageChops
    a = Image.open(shots / 'library-c19.png').convert('RGBA')
    b = Image.open(shots / 'library-c20.png').convert('RGBA')
    res['shots_equal'] = a.size == b.size and ImageChops.difference(a, b).getbbox() is None
    res['shots_size'] = [a.size, b.size]
except Exception as e:  # noqa: BLE001
    res['shots_equal'] = 'not compared: %s' % e
res['listing_after'] = listing(dirs)
res['listing_unchanged'] = res['listing_before'] == res['listing_after']
pathlib.Path(outp).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8', newline='\n')
print(json.dumps({k: res[k] for k in ('run_folders', 'listing_unchanged', 'shots_equal')}))
for k in ('c20_first', 'c19_after_c20', 'c20_after_c19'):
    print(k, json.dumps({x: res[k].get(x) for x in ('launch', 'runs_listed', 'changed', 'shutdown', 'errors')})[:600])
