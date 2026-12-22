"""Review of qf-lightwarn (the lane's r56.py with this review's build, candidate 23 beside candidate 22, and the cut
given on the command line): rule 56 for the checker journal's new `light` field, both ways, run (not derived).

    python -I r56-rv.py cli <run> <work dir> <old build> <cut plane>     the checkers (under the lock)
    python -I r56-rv.py render|desk <run> <work dir> <old build> <cut plane>    the renders reading those journals (under the lock)

<run> is a scratch capture (a planted small copy, with result.json: the checker finishes on it). Builds: `lw` (this
lane's strehl.exe) and `c22` (candidate 22's strehl-cli.exe, the installed build's byte-equal copy). Every process
runs with LOCALAPPDATA = <work>/local and its own STREHL_CACHE_DIR under <work>; no STREHL_* or RAYON_* inherited.

cli:
  1. lw follows the run from nothing (cache lw): every line carries `light`.
  2. c22 follows it from nothing (cache c22): no line carries it.
  3. c22 resumes the lw journal (cache c22-on-lw, a copy of 1's): reads lines with the field, checks nothing again.
  4. c22 resumes the lw journal cut after plane K (cache mixed-lw-c22): checks the rest; a journal half each.
  5. lw resumes the c22 journal (cache lw-on-c22, a copy of 2's): reads lines without the field.
  6. lw resumes the c22 journal cut after plane K (cache mixed-c22-lw): checks the rest; half each, the other order.
  7. lw resumes 4's mixed journal (cache lw-on-mixed): reads a journal written half by each.
render (each `stack` of the run on one of those caches, the round's flags of run-rv.py):
  c22 on lw's journal, c22 on the mixed journal, lw on c22's journal, lw on lw's journal, lw on the mixed journal.
Each step's exit code, the journal's lines (with and without the field) and the output's `light` and `moved` lines
are written to <work>/r56-<phase>.json.
"""
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location('R', HERE / 'run-rv.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

OLD = sys.argv[4]  # c22 or c23: called `c22` in the step names below
EXE = {'lw': pathlib.Path(R.BUILDS['lw']), 'c22': pathlib.Path(R.BUILDS[OLD])}
K = int(sys.argv[5])  # the cut: planes up to K from the first writer, the rest from the second


def env_for(work, cache):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update({'LOCALAPPDATA': str(work / 'local'), 'STREHL_CACHE_DIR': str(cache)})
    return env


def journal(cache):
    found = sorted((cache / 'follow').glob('*.jsonl')) if (cache / 'follow').is_dir() else []
    return found[0] if found else None


def lines_of(path):
    if not path or not path.is_file():
        return []
    return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()]


def describe(path):
    ls = lines_of(path)
    return {'lines': len(ls), 'with_light': sum('light' in v for v in ls),
            'without_light': sum('light' not in v for v in ls),
            'planes': sorted({v.get('plane') for v in ls if v.get('plane') is not None})}


def seed(src_cache, dst_cache, cut=None):
    """dst_cache holds src_cache's checker journal (all of it, or its lines of planes up to `cut`)."""
    src = journal(src_cache)
    (dst_cache / 'follow').mkdir(parents=True)
    text = src.read_text(encoding='utf-8').splitlines()
    if cut is not None:
        text = [x for x in text if x.strip() and json.loads(x).get('plane', 0) <= cut]
    (dst_cache / 'follow' / src.name).write_text(''.join(x + '\n' for x in text), encoding='utf-8')


def follow(work, run, build, cache, tag, out):
    log = work / ('follow-%s.log' % tag)
    before = describe(journal(cache))
    t0 = time.time()
    with open(log, 'w', encoding='utf-8', errors='replace') as f:
        p = subprocess.run([str(EXE[build]), 'follow', str(run), '--interval-ms', '200', '--idle-timeout-s', '120'],
                           env=env_for(work, cache), stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                           timeout=600, creationflags=0x00004000)
    text = log.read_text(encoding='utf-8', errors='replace').splitlines()
    out[tag] = {'build': build, 'exe_sha256': R.sha(EXE[build]), 'exit': p.returncode,
                'wall_s': round(time.time() - t0, 1), 'journal_before': before,
                'journal_after': describe(journal(cache)),
                'light_lines': [x for x in text if x.startswith('light ')],
                'journal_line': [x for x in text if x.startswith('journal ')],
                'last_lines': text[-4:]}
    print(tag, json.dumps(out[tag])[:600], flush=True)


def render(work, run, build, cache, tag, out):
    w = work / ('render-%s' % tag)
    w.mkdir()
    env = R.base_env(w, cache)
    env['LOCALAPPDATA'] = str(work / 'local')
    log = w / 'stack.log'
    code, stopped, lowest, peak, wall, load = R.run_watched(
        [EXE[build], 'stack', run, '--merge', 'pyramid', '--srgb', '--out', w / 'result.tiff', '--linear-master',
         w / 'master.tiff'], env, log)
    text = log.read_text(encoding='utf-8', errors='replace').splitlines()
    master = w / 'master.tiff'
    out[tag] = {'build': build, 'exe_sha256': R.sha(EXE[build]), 'exit': code, 'stopped': stopped,
                'master_sha256': R.sha(master) if master.exists() else None, 'wall_s': round(wall, 1),
                'peak_private_gb': round(peak, 2), 'host_cpu_mean_pct': round(load),
                'journal': describe(journal(cache)),
                'light_lines': [x for x in text if x.startswith('light ')],
                'moved_lines': [x for x in text if x.startswith('moved ')]}
    for p in (w / 'result.tiff', master):
        if p.exists():
            p.unlink()
    print(tag, json.dumps(out[tag])[:600], flush=True)


CTL = pathlib.Path(__file__).resolve().parents[4] / 'scripts' / 'strehl-control.py'
DESK = {'lw': pathlib.Path(r'C:\strehl-scratch\impl\qf-review-lightwarn\bin\strehl-ui.exe'),
        'c22': pathlib.Path(r'C:\strehl-scratch\impl\integration')/ {'c22': 'c22b', 'c23': 'c23'}[OLD] / 'package' / 'Strehl.exe'}


def ctl(exe, session, env, *args, timeout=60):
    r = subprocess.run([sys.executable, '-I', str(CTL), '--exe', str(exe), '--session-file', str(session),
                        '--timeout', str(min(timeout, 300)), *args], capture_output=True, text=True, env=env,
                       timeout=timeout + 120)
    return r.returncode, r.stdout, r.stderr


def desk(work, run, build, src_cache, tag, out, limit_s=420):
    """A headless desktop of `build` on native Capture, its receiver registry naming `run` as the capture in
    progress, its own engine cache (LOCALAPPDATA) holding `src_cache`'s checker journal: the desktop starts its
    checker (its own engine), which resumes that journal; the desktop reads the journal into its progress."""
    import psutil
    d = work / ('desk-' + tag)
    d.mkdir()
    local = d / 'local'
    seed(src_cache, local / 'strehl' / 'warpmaps', K)
    j = journal(local / 'strehl' / 'warpmaps')
    (d / 'receiver.runs.json').write_text(json.dumps({run.name: {'folder': str(run), 'compress_raw': True}}),
                                          encoding='utf-8')
    (d / 'receiver.json').write_text('{}', encoding='utf-8')
    (d / 'capture.json').write_text(json.dumps({
        'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
        'receiver_config': str(d / 'receiver.json')}), encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['LOCALAPPDATA'] = str(local)
    session = d / 'session' / 'ready.json'
    session.parent.mkdir()
    os.utime(run / 'events.jsonl')  # the run's last activity now: a capture in progress, not abandoned
    before = describe(j)
    rec = {'build': build, 'exe_sha256': R.sha(DESK[build]), 'journal_before': before, 'polls': []}
    rc, o, e = ctl(DESK[build], session, env, 'launch', '--capture', '--capture-settings', str(d / 'capture.json'),
                   '--catalog', str(d / 'c.projects.json'), '--output-dir', str(d / 'out'), timeout=120)
    rec['launch'] = [rc, o.strip()[-300:], e.strip()[-300:]]
    pid = None
    try:
        pid = json.loads(session.read_text(encoding='utf-8')).get('pid')
    except (OSError, ValueError):
        pass
    t0, last = time.time(), None
    try:
        while time.time() - t0 < limit_s and rc == 0:
            time.sleep(5)
            r2, o2, _ = ctl(DESK[build], session, env, 'snapshot')
            if r2 != 0:
                rec['polls'].append({'t': round(time.time() - t0), 'snapshot_exit': r2})
                continue
            cap = (json.loads(o2).get('data') or {}).get('result', {}).get('capture') or {}
            fol = cap.get('follow') or {}
            chk = fol.get('checker') or {}
            now = describe(journal(local / 'strehl' / 'warpmaps'))
            poll = {'t': round(time.time() - t0), 'in_progress': cap.get('in_progress'), 'state': chk.get('state'),
                    'checked': chk.get('checked'), 'observing': chk.get('observing'), 'journal': now['lines']}
            rec['polls'].append(poll)
            if last and poll['checked'] == last['checked'] and poll['journal'] == last['journal'] \
                    and (poll['checked'] or 0) >= len(now['planes']) and poll['t'] > 60:
                break
            last = poll
        rec['follow_public'] = fol if rc == 0 else None
    finally:
        r3, o3, e3 = ctl(DESK[build], session, env, 'shutdown', timeout=60)
        rec['shutdown'] = [r3, o3.strip()[-200:], e3.strip()[-200:]]
        for _ in range(60):
            if not pid or not psutil.pid_exists(pid):
                break
            time.sleep(1)
        else:
            try:  # only the scratch desktop this script started, by its pid, and its children
                p = psutil.Process(pid)
                for q in ([p] + p.children(recursive=True))[::-1]:
                    q.kill()
                rec['stopped_by_pid'] = True
            except psutil.Error:
                pass
    rec['journal_after'] = describe(journal(local / 'strehl' / 'warpmaps'))
    logs = sorted((local / 'strehl' / 'warpmaps' / 'follow').glob('*.log'))
    if logs:
        text = logs[0].read_text(encoding='utf-8', errors='replace').splitlines()
        rec['checker_log'] = [x for x in text if x.startswith(('light ', 'journal ', 'checked', 'Program'))][-8:]
    out[tag] = rec
    print(tag, json.dumps(rec)[:900], flush=True)


def main():
    phase, run, work = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    R.refuse_owner_area(work)
    work.mkdir(parents=True, exist_ok=True)
    (work / 'local').mkdir(exist_ok=True)
    before = R.listing(run)
    out = {'run': str(run), 'old': OLD, 'cut_plane': K, 'started': time.strftime('%Y-%m-%d %H:%M:%S')}
    ticket = R.acquire('r56-' + phase)
    try:
        c = lambda n: work / ('cache-' + n)  # noqa: E731
        if phase == 'cli':
            follow(work, run, 'lw', c('lw'), '1-lw-fresh', out)
            follow(work, run, 'c22', c('c22'), '2-c22-fresh', out)
            seed(c('lw'), c('c22-on-lw'))
            follow(work, run, 'c22', c('c22-on-lw'), '3-c22-resumes-lw', out)
            seed(c('lw'), c('mixed-lw-c22'), K)
            follow(work, run, 'c22', c('mixed-lw-c22'), '4-c22-resumes-lw-cut', out)
            seed(c('c22'), c('lw-on-c22'))
            follow(work, run, 'lw', c('lw-on-c22'), '5-lw-resumes-c22', out)
            seed(c('c22'), c('mixed-c22-lw'), K)
            follow(work, run, 'lw', c('mixed-c22-lw'), '6-lw-resumes-c22-cut', out)
            seed(c('mixed-lw-c22'), c('lw-on-mixed'))
            follow(work, run, 'lw', c('lw-on-mixed'), '7-lw-resumes-mixed', out)
        elif phase == 'render':
            render(work, run, 'c22', c('c22-on-lw'), 'c22-on-lw', out)
            render(work, run, 'c22', c('mixed-lw-c22'), 'c22-on-mixed', out)
            render(work, run, 'lw', c('lw-on-c22'), 'lw-on-c22', out)
            render(work, run, 'lw', c('lw'), 'lw-on-lw', out)
            render(work, run, 'lw', c('lw-on-mixed'), 'lw-on-mixed', out)
        elif phase == 'desk':
            # The capture in progress: its result.json set aside in this scratch copy for the phase.
            aside = run / 'result.json.r56-aside'
            ev = (run / 'events.jsonl').stat()
            (run / 'result.json').rename(aside)
            try:
                desk(work, run, 'c22', c('lw'), 'c22-desktop-resumes-lw-cut', out)
                desk(work, run, 'lw', c('c22'), 'lw-desktop-resumes-c22-cut', out)
            finally:
                aside.rename(run / 'result.json')
                os.utime(run / 'events.jsonl', ns=(ev.st_atime_ns, ev.st_mtime_ns))
    finally:
        R.release(ticket)
    out['run_unchanged'] = before == R.listing(run)
    out['ended'] = time.strftime('%Y-%m-%d %H:%M:%S')
    (work / ('r56-%s.json' % phase)).write_text(json.dumps(out, indent=1), encoding='utf-8')
    print('run unchanged', out['run_unchanged'])


if __name__ == '__main__':
    main()
