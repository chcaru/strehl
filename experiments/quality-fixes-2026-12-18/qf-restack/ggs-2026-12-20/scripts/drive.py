"""qf-restack: re-stack one photograph and export it through a Strehl desktop driven by its control interface
(docs/desktop-control.md, scripts/strehl-control.py). One step per call, so every step is looked at:

    python -I drive.py <mode> launch
    python -I drive.py <mode> state  <stack id>
    python -I drive.py <mode> open-stack <stack id>
    python -I drive.py <mode> restack <stack id> <out folder of runs>
    python -I drive.py <mode> open    <stack id> <run index>
    python -I drive.py <mode> export
    python -I drive.py <mode> add-heal <heal json>
    python -I drive.py <mode> snapshot <file>

mode `rehearsal`: candidate 20's package, headless, a scratch catalog, presets and LOCALAPPDATA (no capture
settings). mode `live`: the installed desktop, a native window with its agent mailbox (`--gui`), the owner's
own catalog and settings; nothing else differs. Renders and exports take the render lock (ticket, oldest
first, gpu.lock), need idle_s >= 300, wow = 0 and 27 GB available, and stop (cancel_stack, then the engine
process by id if it does not stop) under 10 GB available or when the owner returns.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

import psutil

CTL = r'C:\strehl-scratch\impl\wt\qf-restack\scripts\strehl-control.py'
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
W = pathlib.Path(r'C:\strehl-scratch\impl\qf-restack')
LEDGER = W / 'replace-ledger.txt'
MODES = {
    'rehearsal': dict(exe=r'C:\strehl-scratch\impl\integration\c20\package\Strehl.exe',
                      session=W / 'rehearsal' / 'session' / 'ready.json',
                      catalog=W / 'rehearsal' / 'catalog.json', local=W / 'rehearsal' / 'local',
                      output=W / 'rehearsal' / 'out', gui=False),
    'live': dict(exe=os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'Strehl', 'Strehl.exe'),
                 session=pathlib.Path(os.environ.get('QF_SESSION', str(W / 'live' / 'session' / 'ready.json'))),
                 catalog=pathlib.Path(os.environ['LOCALAPPDATA']) / 'strehl' / 'projects.json', local=None,
                 output=None, gui=True),
}
mode = MODES[sys.argv[1]]
# The root's decision of 2026-12-19 for the live re-stacks: its quiet.flag is raised for this lane (so it does not
# hold this lane back), the stop is at 5 GB available, and nothing starts while a cargo or rustc process runs.
FLAG_IS_MINE = sys.argv[1] == 'live' and os.environ.get('QF_FLAG_IS_MINE') == '1'
STOP_GB = 5.0 if sys.argv[1] == 'live' else 10.0


def builds_running():
    if os.environ.get('QF_IGNORE_BUILDS') == '1':  # the root allowed another lane's build during an export
        return []
    return [p.info['name'] for p in psutil.process_iter(['name'])
            if (p.info['name'] or '').lower() in ('rustc.exe', 'cargo.exe')]
cmd = sys.argv[2]
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
if mode['local']:
    env['LOCALAPPDATA'] = str(mode['local'])


def note(line):
    with open(LEDGER, 'a', encoding='utf-8') as f:
        f.write('%s %s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), sys.argv[1], line))
    print(time.strftime('%H:%M:%S'), line, flush=True)


def ctl(*a):
    r = subprocess.run([sys.executable, '-I', CTL, '--exe', mode['exe'], '--session-file', str(mode['session']),
                        '--timeout', '120', *a], capture_output=True, text=True, env=env, timeout=300)
    return r.returncode, r.stdout, r.stderr


def snap():
    rc, out, err = ctl('snapshot')
    d = json.loads(out)
    if rc != 0:
        raise SystemExit('snapshot failed: %s %s' % (out[:300], err[:300]))
    return d['data']['revision'], d['data']['result']


def call(command):
    rev, _ = snap()
    req = {'expected_revision': rev, 'command': command}
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(req, f)
        path = f.name
    rc, out, err = ctl('call', '--request', path)
    os.unlink(path)
    note('call %s -> exit %d %s %s' % (json.dumps(command), rc, out.strip()[:400], err.strip()[:200]))
    return rc, out


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def idle():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True)
    m = re.search(r'idle_s=([\d,]+)', r.stdout)
    w = re.search(r'wow=(\d+)', r.stdout)
    return (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1)


def acquire(tag, need_gb=27.0):
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / ('%s-qf-restack.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('qf-restack %s\n' % tag)
    n = 0
    while True:
        names = sorted(t.name for t in QUEUE.iterdir())
        # Under the root's quiet flag naming this lane (2026-12-20), the lock is taken out of turn.
        if (names and (names[0] == ticket.name or FLAG_IS_MINE) and (FLAG_IS_MINE or not QUIET.exists())
                and not LOCK.exists()
                and not builds_running()):
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                pass
        if n % 30 == 0:
            note('%s waiting for the queue (oldest %s, lock %s)' % (tag, names[0] if names else None, LOCK.exists()))
        n += 1
        time.sleep(20)
    (LOCK / 'owner.txt').write_text('qf-restack %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    n = 0
    while True:
        i, w = idle()
        if i >= 300 and w == 0 and free_gb() >= need_gb and (FLAG_IS_MINE or not QUIET.exists()) and not builds_running():
            note('%s lock held; idle_s %d wow %d available %.1f GB' % (tag, i, w, free_gb()))
            return ticket
        if n % 20 == 0:
            note('%s lock held, waiting: idle_s %d wow %d available %.1f GB' % (tag, i, w, free_gb()))
        n += 1
        time.sleep(30)


def release(ticket):
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    try:
        LOCK.rmdir()
    except OSError as e:
        note('lock not removed: %s' % e)
    ticket.unlink(missing_ok=True)


def desktop_pid():
    return json.loads(mode['session'].read_text())['pid']


def engines():
    try:
        return [p for p in psutil.Process(desktop_pid()).children(recursive=True)]
    except psutil.Error:
        return []


def watch(tag, done, stop_gb=None, finish_if_owner_back=False):
    """Polls until done(snapshot) is true; stops on low memory or the owner's return. Returns '' or why."""
    lowest, last_idle = 1e9, 0
    while True:
        fg = free_gb()
        lowest = min(lowest, fg)
        why = ''
        if fg < (STOP_GB if stop_gb is None else stop_gb):
            why = 'available %.1f GB' % fg
        elif time.time() - last_idle > 15:
            last_idle = time.time()
            i, w = idle()
            if (i < 60 or w) and not finish_if_owner_back:
                why = 'owner back (idle_s %d wow %d)' % (i, w)
            elif i < 60 or w:
                note('%s owner back (idle_s %d wow %d): the export in hand is left to finish' % (tag, i, w))
        if why:
            note('%s STOPPING: %s' % (tag, why))
            call({'operation': 'cancel_stack'})
            t0 = time.time()
            while time.time() - t0 < 30 and engines():
                time.sleep(2)
            for p in engines():
                note('%s killing engine pid %d (%s)' % (tag, p.pid, p.name()))
                try:
                    p.kill()
                except psutil.Error:
                    pass
            return why, lowest
        try:
            rev, s = snap()
        except Exception as e:  # a slow reply while the engine works
            note('%s snapshot failed: %s' % (tag, e))
            time.sleep(5)
            continue
        if done(s):
            return '', lowest
        time.sleep(5)


if cmd == 'launch':
    mode['session'].parent.mkdir(parents=True, exist_ok=True)
    args = ['launch', '--catalog', str(mode['catalog'])]
    if mode['gui']:
        args.append('--gui')
    if mode['output']:
        args += ['--output-dir', str(mode['output'])]
    rc, out, err = ctl(*args)
    note('launch exit %d %s %s' % (rc, out.strip()[:400], err.strip()[:300]))
elif cmd == 'state':
    rev, s = snap()
    stack = int(sys.argv[3])
    node = [p for p in s['projects'] if p['id'] == stack]
    print(json.dumps({'revision': rev, 'active_stack': s.get('active_stack'), 'node': node,
                      'settings': s.get('settings'), 'workers': s.get('workers'),
                      'output_directory': s.get('output_directory'), 'photo': s.get('photo'),
                      'photo_ready': s.get('photo_ready'), 'status': s.get('status'), 'error': s.get('error'),
                      'busy': s.get('busy'), 'activities': s.get('activities'),
                      'development_backdrop': (s.get('development') or {}).get('backdrop'),
                      'station': (s.get('export_capabilities') or {}).get('station'),
                      'destination': (s.get('export_capabilities') or {}).get('destination'),
                      'notices': s.get('notices', [])[:4]}, indent=1)[:6000])
elif cmd == 'snapshot':
    rev, s = snap()
    pathlib.Path(sys.argv[3]).write_text(json.dumps(s, indent=1), encoding='utf-8')
    print('saved revision', rev)
elif cmd == 'restack':
    stack, out = int(sys.argv[3]), pathlib.Path(sys.argv[4])
    before = set(p.name for p in out.iterdir())
    ticket = acquire('restack-%d' % stack)
    try:
        rev, s0 = snap()
        if s0.get('active_stack') != stack or not s0.get('photo_ready'):
            raise SystemExit('open the stack first (open-stack): active %s ready %s' % (
                s0.get('active_stack'), s0.get('photo_ready')))
        # The idle Start carries the open photograph's edits into the new run (app-activities.rs
        # start_edits); queue_stack would carry none.
        rc, reply = call({'operation': 'start_stack'})
        if rc != 0:
            raise SystemExit('start_stack refused')
        time.sleep(5)
        # 2026-12-20, the root's word: if the owner returns, finish the step in hand (the memory stop holds).
        why, lowest = watch('restack-%d' % stack,
                            lambda s: not s['activities']['current'] and not s['busy'].get('stack'),
                            finish_if_owner_back=os.environ.get('QF_FINISH_ON_RETURN') == '1')
    finally:
        release(ticket)
    rev, s = snap()
    new = sorted(set(p.name for p in out.iterdir()) - before)
    note('restack %d done: stopped %r lowest available %.1f GB; new folders %s; history %s; status %s; error %s' % (
        stack, why, lowest, new, json.dumps(s['activities']['history'][:1])[:500], s.get('status'), s.get('error')))
elif cmd == 'open-stack':
    rc, reply = call({'operation': 'select_stack', 'id': int(sys.argv[3])})
    for _ in range(120):
        time.sleep(2)
        rev, s = snap()
        if s.get('photo_ready') and s.get('active_stack') == int(sys.argv[3]):
            break
    note('open-stack: active %s photo %s ready %s backdrop %s' % (
        s.get('active_stack'), json.dumps(s.get('photo'))[:300], s.get('photo_ready'),
        json.dumps((s.get('development') or {}).get('backdrop'))))
elif cmd == 'add-heal':
    # The dragonfly's one heal spot (the owner's yes): the recipe the desktop holds now, plus the kept heal, and
    # nothing else, through the desktop's own set_develop. Refused if the recipe already has heals.
    heal = json.loads(pathlib.Path(sys.argv[3]).read_text(encoding='utf-8'))['heals']
    rev, s = snap()
    recipe = s['development']
    if recipe.get('heals'):
        raise SystemExit('the recipe already has heals: %s' % recipe['heals'])
    recipe = dict(recipe)
    recipe['heals'] = heal
    rc, reply = call({'operation': 'set_develop', 'recipe': recipe})
    if rc != 0:
        raise SystemExit('set_develop refused')
    rev, s2 = snap()
    before, after = s['development'], s2['development']
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    note('add-heal: fields changed %s; heals now %s' % (changed, json.dumps(after.get('heals'))))
elif cmd == 'open':
    rc, reply = call({'operation': 'select_run', 'stack_id': int(sys.argv[3]), 'run_index': int(sys.argv[4])})
    for _ in range(120):
        time.sleep(2)
        rev, s = snap()
        if s.get('photo_ready'):
            break
    note('open: photo %s ready %s backdrop %s' % (json.dumps(s.get('photo'))[:300], s.get('photo_ready'),
                                                  json.dumps((s.get('development') or {}).get('backdrop'))))
elif cmd == 'export':
    rev, s = snap()
    st = s['export_capabilities']['station']
    note('export: ticked %s one_file %s destination %s' % ([t['name'] for t in st['ticked']], st['one_file'],
                                                          s['export_capabilities'].get('destination')))
    ticket = acquire('export', 12.0)
    try:
        rc, reply = call({'operation': 'export_ticked_presets'})
        if rc != 0:
            raise SystemExit('export refused')
        time.sleep(5)
        why, lowest = watch('export', lambda s: not s['export_capabilities']['station']['running'], 10.0, True)
    finally:
        release(ticket)
    rev, s = snap()
    note('export done: stopped %r lowest %.1f GB result %s error %s' % (
        why, lowest, s['export_capabilities']['station'].get('result'), s['export_capabilities']['station'].get('error')))
