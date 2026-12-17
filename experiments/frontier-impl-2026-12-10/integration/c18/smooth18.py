"""Candidate 18, part 2 (rule 51, desktop): candidate 17's package (B) against candidate 18's (N).

  python -I smooth18.py <out> [cell ...]        cells: capture develop ladder sweep (default: all four)

capture, develop  as c17/smooth17.py: scripts/check-smoothness.py run (offscreen, 1680x1050, the built-in scrub,
                  zoom and pan; the GPU lock per run); capture with --capture-fixture flight, develop with
                  --route develop on a scratch copy of the owner's harlequin run (the catalog a scratch copy).
                  Order B B N N B N, then N B B N; seven compared pairs; one memory run per arm.
ladder (i, iii)   Capture's Depth step against the stand-in host (fakehost18.py `stripnow`: the night 9 tile's plan,
                  four-shot, 2.5 s, a two-rung ladder every second plane; live view from the start) with a scratch
                  receiver registry of eight finished stacks (records only: manifest, receipts, journal, result,
                  copied read only), so every step-table row is priced from stored sizes on each redraw, and the
                  first read of the stored runs runs while the trace records. A traced offscreen screenshot
                  (scripts/strehl-control.py screenshot --input-script --frame-trace): one 20 s phase with no target
                  in the plan view, so no input reaches the desktop; the frames are the live view's redraws. Per run:
                  p50/p95/p99 of the frame's update time (begin to update end: layout and the pricing), of the frame
                  cost (begin to GPU done) and of the interval between frames. Order as above; one memory run per arm.
sweep (ii)        the calibration's live sweep on a headless test desktop (rig-night/launch.py, scratch
                  LOCALAPPDATA) against the stand-in host's `wide` subject, which grows the sweep by three windows on
                  candidate 18 (candidate 17 moves its window once). Per run: the desktop process's CPU seconds while
                  the pass is in its sweep (psutil, every 0.2 s), the sweep's positions and seconds, CPU ms per
                  position. Order B N N B. A headless desktop draws nothing, so this is the pass's own work, not paint.
Before and after every run: no quiet.flag, idle.ps1 reads idle_s >= 300 and wow=0, and the clock is outside 02:20
to 06:00; a run with the owner back after it is discarded (folder renamed) and the cell stops there. Every desktop
and host uses scratch settings, registry, LOCALAPPDATA and loopback ports; no owner's file is written.
"""
import json
import os
import pathlib
import re
import secrets
import shutil
import socket
import statistics
import subprocess
import sys
import threading
import time

import psutil

REPO = r'C:\strehl-scratch\impl\wt\integration'
X = os.path.join(REPO, 'experiments', 'frontier-impl-2026-12-10')
HARNESS = os.path.join(REPO, 'scripts', 'check-smoothness.py')
CTL = os.path.join(REPO, 'scripts', 'strehl-control.py')
# Part 2 ran under a quiet.flag the root set for it (14:42, 2026-12-17): withlock18.sh takes the GPU lock without
# waiting for that flag, and quiet_now() reads the flag as this run's own when its text names part 2.
WITHLOCK = os.path.join(X, 'integration', 'c18', 'withlock18.sh')
FAKEHOST = os.path.join(X, 'integration', 'c18', 'fakehost18.py')
# The lane's stand-in after rig day 10 (round 3): logs every state read, for the start cell's gaps.
LANE_FAKEHOST = os.path.join(X, 'closeup-cal-review', 'fakehost.py')
REGISTRY8 = r'C:\strehl-scratch\impl\integration\c18\registry8\receiver.runs.json'
RIG = os.path.join(X, 'rig-night')
BASH = r'C:\Program Files\Git\bin\bash.exe'
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'
QUIET = r'C:\strehl-scratch\impl\locks\quiet.flag'
EXE = {'B': r'C:\strehl-scratch\impl\integration\c17\package\Strehl.exe',
       'N': r'C:\strehl-scratch\impl\integration\c18\package2\Strehl.exe'}  # the second cut
RUN = r'C:\Users\chris\Pictures\Strehl\strehl-1795373067952-16708-0'
STACKS = [r'C:\strehl-scratch\impl\rig\caps\night9\stack-1797507535283-91147',
          r'C:\strehl-scratch\impl\rig\caps\night9\stack-1797504313105-91147',
          r'C:\strehl-scratch\impl\rig\caps\night5\stack-1797248726810-52011',
          r'C:\strehl-scratch\impl\rig\caps\night5\stack-1797244174154-52011',
          r'C:\strehl-scratch\impl\rig\caps\stack-1796951453426-8919',
          r'C:\strehl-scratch\impl\rig\caps\stack-1796951208187-8919',
          r'D:\StrehlCaptures\stack-1796854665711-8919',
          r'D:\StrehlCaptures\stack-1796817766087-6379']
RECORDS = ('manifest.json', 'transfer-receipts.jsonl', 'events.jsonl', 'result.json')
ORDER = ['B', 'B', 'N', 'N', 'B', 'N', 'N', 'B', 'B', 'N']
PAIRS = [(0, 1), (0, 2), (1, 3), (4, 5), (7, 6), (7, 8), (8, 9)]
SWEEP_ORDER = ['B', 'N', 'N', 'B']
LADDER_SCRIPT = {"schema": 1, "settle_ms": 500,
                 "phases": [{"name": "redraw", "kind": "scrub", "steps": 2500, "passes": 1, "interval_ms": 8}]}


def idle():
    line = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                          capture_output=True, text=True).stdout.strip()
    m = re.search(r'idle_s=([\d,]+) wow=(\d+)', line)
    ok = bool(m) and int(m.group(1).replace(',', '')) >= 300 and m.group(2) == '0'
    return line, ok


def quiet_now():
    """(reason or None): may a run start or count now?"""
    if os.path.exists(QUIET):
        try:
            mine = 'candidate 18 part 2' in open(QUIET, encoding='utf-8', errors='replace').read()
        except OSError:
            mine = False
        if not mine:
            return 'quiet.flag (not this run\'s)'
    if '0220' <= time.strftime('%H%M') < '0600':
        return 'the rig session window (02:20 to 06:00)'
    line, ok = idle()
    return None if ok else 'not quiet: ' + line


class Peak:
    def __init__(self, exe):
        self.exe, self.peak_wset, self.peak_private, self.pids, self.stop = exe.lower(), 0, 0, set(), False
        self.t = threading.Thread(target=self.loop, daemon=True)
        self.t.start()

    def loop(self):
        while not self.stop:
            for p in psutil.process_iter(['exe']):
                try:
                    if (p.info['exe'] or '').lower() == self.exe:
                        m = p.memory_info()
                        self.pids.add(p.pid)
                        self.peak_wset = max(self.peak_wset, m.peak_wset)
                        self.peak_private = max(self.peak_private, m.peak_pagefile)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            time.sleep(0.1)

    def result(self):
        self.stop = True
        self.t.join()
        return dict(pids=len(self.pids), peak_wset_mb=round(self.peak_wset / 2**20, 1),
                    peak_private_mb=round(self.peak_private / 2**20, 1))


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


def standin(base, scenario, registry, host_script=None):
    """Scratch settings, receiver config and registry under base, and the stand-in host started. With registry,
    the receiver's registry names the eight runs of registry8 (built by registry8.py with the runs' true file and
    folder times, so the desktop orders them as the real registry would; read only)."""
    if os.path.exists(base):
        shutil.rmtree(base)
    for sub in ('settings', 'local', 'receiver', 'runs', 'desk', 'out'):
        os.makedirs(os.path.join(base, sub))
    hport, rport = free_port(), free_port()
    hkey, rkey = secrets.token_hex(24), secrets.token_hex(24)
    reg = json.load(open(REGISTRY8, encoding='utf-8')) if registry else {}
    receiver = os.path.join(base, 'receiver', 'receiver.json')
    with open(receiver, 'w') as f:
        json.dump({"bind": f"127.0.0.1:{rport}", "lan": "10.0.0.0/24", "key": rkey,
                   "folder": os.path.join(base, 'runs'), "compress_raw": True}, f)
    with open(os.path.join(base, 'receiver', 'receiver.runs.json'), 'w') as f:
        json.dump(reg, f)
    settings = os.path.join(base, 'settings', 'capture.json')
    with open(settings, 'w') as f:
        json.dump({"controller": f"http://127.0.0.1:{hport}", "pairing_key": hkey, "lan": "10.0.0.0/24",
                   "receiver_config": receiver}, f)
    host = subprocess.Popen([sys.executable, '-I', host_script or FAKEHOST, scenario, str(hport), hkey, str(rport), rkey,
                             os.path.join(base, 'host-requests.jsonl')], stdout=subprocess.PIPE, text=True,
                            stdin=subprocess.DEVNULL)
    assert host.stdout.readline().startswith('ready')
    return host, settings


def env_for(base, switches_off=False, for_launcher=False):
    """The environment for a test desktop's processes. For rig-night/launch.py the caller's own LOCALAPPDATA is
    kept: the launcher sets the scratch one itself, and its guard refuses a scratch folder that overlaps the
    LOCALAPPDATA it is given (the sweep cell's first dry run was refused so, exit 2)."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
    if not for_launcher:
        env['LOCALAPPDATA'] = os.path.join(base, 'local')
    env['STREHL_RIG_SCR'] = base
    if switches_off:
        env['STREHL_SWEEP_EXTEND'] = 'off'
        env['STREHL_PLAN_BYTES'] = 'off'
    return env


def pct(values, q):
    v = sorted(values)
    if not v:
        return None
    k = (len(v) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(v) - 1)
    return round(v[lo] + (v[hi] - v[lo]) * (k - lo), 3)


def trace_summary(path):
    t = json.load(open(path, encoding='utf-8'))
    w = t['phases'][0]
    recs = [r for r in t['records'] if r.get('begin_ms') is not None and r.get('update_end_ms') is not None
            and w['start_ms'] + t['started_ms'] <= r['begin_ms'] <= w['end_ms'] + t['started_ms']]
    if not recs:  # the times may be relative to the start already
        recs = [r for r in t['records'] if r.get('begin_ms') is not None and r.get('update_end_ms') is not None]
    upd = [r['update_end_ms'] - r['begin_ms'] for r in recs]
    cost = [r['gpu_done_ms'] - r['begin_ms'] for r in recs if r.get('gpu_done_ms') is not None]
    begins = [r['begin_ms'] for r in recs]
    gaps = [b - a for a, b in zip(begins, begins[1:])]
    out = {'frames': len(recs), 'missing_target': w.get('missing_target')}
    for name, vals in (('update', upd), ('cost', cost), ('interval', gaps)):
        out[name] = {'p50': pct(vals, 0.5), 'p95': pct(vals, 0.95), 'p99': pct(vals, 0.99)}
    return out


def run_ladder(arm, d, log):
    host, settings = standin(d, 'stripnow', registry=True)
    try:
        script = os.path.join(d, 'script.json')
        with open(script, 'w') as f:
            json.dump(LADDER_SCRIPT, f)
        cmd = [BASH, WITHLOCK, f'smooth18-ladder-{os.path.basename(d)}', sys.executable, '-I', CTL, '--exe', EXE[arm],
               '--timeout', '240', 'screenshot', '--capture', '--route', 'capture', '--capture-settings', settings,
               '--catalog', os.path.join(d, 'desk', 'shot-projects.json'), '--output-dir', os.path.join(d, 'out'),
               '--size', '1680x1050', '--png', os.path.join(d, 'end.png'), '--input-script', script,
               '--frame-trace', os.path.join(d, 'trace.json')]
        with open(log, 'w') as f:
            rc = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=env_for(d)).returncode
    finally:
        host.kill()
        host.wait()
    s = trace_summary(os.path.join(d, 'trace.json')) if os.path.exists(os.path.join(d, 'trace.json')) else None
    with open(os.path.join(d, 'summary.json'), 'w') as f:
        json.dump({'exit': rc, 'summary': s}, f, indent=1)
    return rc, s


def run_sweep(arm, d, log):
    host, settings = standin(d, 'wide', registry=False)
    env = env_for(d, for_launcher=True)
    session = os.path.join(d, 'desk', f'sweep.json')
    ctl = [sys.executable, '-I', CTL, '--exe', EXE[arm], '--session-file', session, '--timeout', '120']
    res = {'arm': arm}
    pid = None
    try:
        r = subprocess.run([sys.executable, os.path.join(RIG, 'launch.py'), 'sweep', '--scratch-local',
                            os.path.join(d, 'local'), '--exe', EXE[arm]], capture_output=True, text=True, env=env)
        m = re.search(r'"pid":(\d+)', r.stdout)
        pid = int(m.group(1)) if m else None
        res['launch'] = (r.stdout + r.stderr)[-300:]
        if r.returncode != 0 or pid is None:
            raise RuntimeError(f'launch refused or failed (exit {r.returncode}): {res["launch"]}')

        def snap():
            p = subprocess.run(ctl + ['snapshot'], capture_output=True, text=True, env=env)
            try:
                j = json.loads(p.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                return {}, {}
            d_ = j.get('data') or {}
            return j, (d_.get('result') or d_).get('capture') or {}

        end = time.time() + 60
        while time.time() < end:
            j, c = snap()
            if (c.get('state') or {}).get('connected'):
                break
            time.sleep(1)
        rev = (j.get('data') or {}).get('revision')
        proc = psutil.Process(pid)
        cpu0 = sum(proc.cpu_times()[:2])
        t0 = time.time()
        subprocess.run(ctl + ['call', '--request', '-'], input=json.dumps(
            {"expected_revision": rev, "command": {"operation": "calibrate"}}), capture_output=True, text=True, env=env)
        stage, cpu1, t1, p = 'sweep', cpu0, t0, {}
        seen = {'alerts': set(), 'notices': set(), 'errors': set()}
        end = time.time() + 420
        while time.time() < end:
            time.sleep(0.2)
            j, c = snap()
            p = ((c.get('tools') or {}).get('calibration') or {}).get('pass') or {}
            stage = p.get('stage')
            # The rig day 10 finding (a hold request lost at a seam between sweep windows): every alert,
            # notice and error the desktop shows while the pass runs is kept, with the window it was in.
            holds = (c.get('plan_view') or {}).get('holds') or {}
            win = json.dumps((p.get('sweep') or {}).get('window'))
            for a in holds.get('alerts') or []:
                seen['alerts'].add((win, json.dumps(a, sort_keys=True)[:300]))
            if c.get('notice'):
                seen['notices'].add((win, json.dumps(c.get('notice'), sort_keys=True)[:300]))
            for k in c:
                if 'error' in k and c.get(k):
                    seen['errors'].add((win, f'{k}: {str(c.get(k))[:250]}'))
            if stage in ('aperture', 'sweep', None):
                cpu1, t1 = sum(proc.cpu_times()[:2]), time.time()
            else:
                break
        sw = p.get('sweep') or {}
        res.update(stage_after=stage, positions=sw.get('positions'), windows=sw.get('window'),
                   sweep_seconds=sw.get('seconds'), cpu_s=round(cpu1 - cpu0, 3), wall_s=round(t1 - t0, 2),
                   lens_cut=p.get('lens_cut'), error=p.get('error'),
                   seen_during_pass={k: sorted(v) for k, v in seen.items()})
        if sw.get('positions'):
            res['cpu_ms_per_position'] = round(1000 * (cpu1 - cpu0) / sw['positions'], 2)
    finally:
        # Always end this run's own test desktop (by its session, then by its pid), and the stand-in host.
        if pid is not None:
            subprocess.run(ctl + ['shutdown'], capture_output=True, text=True, env=env)
            try:
                psutil.Process(pid).wait(timeout=60)
            except psutil.TimeoutExpired:
                psutil.Process(pid).kill()
            except psutil.NoSuchProcess:
                pass
        host.kill()
        host.wait()
    # What reached the stand-in host, by operation (focus moves, any hold_* request, anything else). The stand-in
    # defines no holds, so a hold request at a seam cannot arise here; a hold_* line would be unexpected.
    ops = {}
    reqs = os.path.join(d, 'host-requests.jsonl')
    if os.path.exists(reqs):
        for line in open(reqs, encoding='utf-8'):
            op = json.loads(line).get('op')
            ops[op] = ops.get(op, 0) + 1
    res['host_requests_by_op'] = ops
    with open(os.path.join(d, 'summary.json'), 'w') as f:
        json.dump(res, f, indent=1)
    with open(log, 'w') as f:
        f.write(json.dumps(res) + '\n')
    return 0, res


START_ORDER = ['on', 'off', 'off', 'on', 'on', 'off']


def run_start(variant, d, log):
    """The second cut's own start: a headless test desktop launched on the stand-in host (the lane's fakehost.py,
    `strip`: the night 9 tile's plan, its state reads logged) with registry8 registered; the time from the launch
    to the first expected size (`GB`) in the plan strip, read through `plan-view` every 0.25 s; and the longest gaps
    between the desktop's state reads of the host over the first 30 s. `variant` on or off (both switches)."""
    host, settings = standin(d, 'strip', registry=True, host_script=LANE_FAKEHOST)
    env = env_for(d, switches_off=(variant == 'off'), for_launcher=True)
    session = os.path.join(d, 'desk', 'start.json')
    ctl = [sys.executable, '-I', CTL, '--exe', EXE['N'], '--session-file', session, '--timeout', '120']
    res = {'variant': variant}
    pid = None
    try:
        t0 = time.time()
        r = subprocess.run([sys.executable, os.path.join(RIG, 'launch.py'), 'start', '--scratch-local',
                            os.path.join(d, 'local'), '--exe', EXE['N']], capture_output=True, text=True, env=env)
        m = re.search(r'"pid":(\d+)', r.stdout)
        pid = int(m.group(1)) if m else None
        res['launch_s'] = round(time.time() - t0, 2)
        if r.returncode != 0 or pid is None:
            raise RuntimeError(f'launch refused or failed (exit {r.returncode}): {(r.stdout + r.stderr)[-300:]}')
        first, strip = None, None
        while time.time() - t0 < 60:
            p = subprocess.run(ctl + ['plan-view'], capture_output=True, text=True, env=env)
            text = p.stdout
            mm = re.search(r'(\d+ planes [^"]{0,40}?\d+(?:\.\d+)? GB)', text)
            if mm:
                first, strip = round(time.time() - t0, 2), mm.group(1)
                break
            time.sleep(0.25)
        res.update(first_figure_s=first, strip=strip)
        while time.time() - t0 < 32:
            time.sleep(0.5)
    finally:
        if pid is not None:
            subprocess.run(ctl + ['shutdown'], capture_output=True, text=True, env=env)
            try:
                psutil.Process(pid).wait(timeout=60)
            except psutil.TimeoutExpired:
                psutil.Process(pid).kill()
            except psutil.NoSuchProcess:
                pass
        host.kill()
        host.wait()
    reads = [json.loads(x)['t'] for x in open(os.path.join(d, 'host-requests.jsonl'), encoding='utf-8')
             if '"state"' in x]
    reads = [t for t in reads if reads and t - reads[0] <= 30]
    gaps = sorted((round(b - a, 3) for a, b in zip(reads, reads[1:])), reverse=True)
    res.update(state_reads_30s=len(reads), longest_gaps_s=gaps[:3])
    with open(os.path.join(d, 'summary.json'), 'w') as f:
        json.dump(res, f, indent=1)
    with open(log, 'w') as f:
        f.write(json.dumps(res) + '\n')
    return 0, res


def run_harness(cell, arm, d, catalog, log):
    args = ['--run', RUN, '--catalog', catalog, '--route', 'develop'] if cell == 'develop' else \
        ['--capture-fixture', 'flight']
    cmd = [BASH, WITHLOCK, f'smooth18-{os.path.basename(d)}', sys.executable, '-I', HARNESS, 'run', '--exe',
           EXE[arm], *args, '--size', '1680x1050', '--out', d]
    with open(log, 'w') as f:
        return subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode, None


def main():
    out = os.path.abspath(sys.argv[1])
    cells = sys.argv[2:] or ['capture', 'develop', 'ladder', 'sweep']
    os.makedirs(out, exist_ok=True)
    catalog = os.path.join(out, 'smooth-catalog.json')
    shutil.copyfile(os.path.join(os.environ['LOCALAPPDATA'], 'Strehl', 'projects.json'), catalog)
    summary = {}
    for cell in cells:
        order = {'sweep': SWEEP_ORDER, 'start': START_ORDER}.get(cell, ORDER)
        done, results = [], {}
        for n, arm in enumerate(order):
            why = quiet_now()
            if why:
                print(cell, n, arm, 'not run:', why, flush=True)
                break
            print(cell, n, arm, 'start', idle()[0], flush=True)
            d = os.path.join(out, cell, f'{n:02d}-{arm}')
            log = os.path.join(out, f'{cell}-run-{n:02d}-{arm}.log')
            if cell == 'ladder':
                rc, res = run_ladder(arm, d, log)
            elif cell in ('sweep', 'start'):
                # Rule 53: the test desktop's peak memory over the run.
                peak = Peak(EXE['N'] if cell == 'start' else EXE[arm])
                try:
                    rc, res = run_sweep(arm, d, log) if cell == 'sweep' else run_start(arm, d, log)
                except Exception as e:  # noqa: BLE001
                    rc, res = 1, {'error': repr(e)[:400]}
                res['memory'] = peak.result()
            else:
                rc, res = run_harness(cell, arm, d, catalog, log)
            why = quiet_now()
            print(cell, n, arm, 'exit', rc, 'after:', idle()[0], json.dumps(res) if res else '', flush=True)
            if why:
                if os.path.exists(d):
                    os.rename(d, d + '-discarded')
                print(cell, n, arm, 'discarded:', why, flush=True)
                break
            done.append(n)
            results[n] = res
        cmps = {}
        if cell in ('capture', 'develop'):
            for a, b in PAIRS:
                if a in done and b in done:
                    ra = os.path.join(out, cell, f'{a:02d}-{ORDER[a]}', 'result.json')
                    rb = os.path.join(out, cell, f'{b:02d}-{ORDER[b]}', 'result.json')
                    p = subprocess.run([sys.executable, '-I', HARNESS, 'compare', ra, rb], capture_output=True,
                                       text=True)
                    name = f'cmp-{cell}-{a:02d}-{ORDER[a]}-{b:02d}-{ORDER[b]}.txt'
                    with open(os.path.join(out, name), 'w') as f:
                        f.write(p.stdout + p.stderr + f'exit {p.returncode}\n')
                    cmps[name] = p.returncode
                    print(name, 'exit', p.returncode, flush=True)
        mem = {}
        if cell in ('capture', 'develop', 'ladder') and len(done) == len(order):
            for arm in ('B', 'N'):
                why = quiet_now()
                if why:
                    print(cell, 'memory', arm, 'not run:', why, flush=True)
                    break
                d = os.path.join(out, cell, f'mem-{arm}')
                peak = Peak(EXE[arm])
                log = os.path.join(out, f'{cell}-mem-{arm}.log')
                if cell == 'ladder':
                    rc, _ = run_ladder(arm, d, log)
                else:
                    rc, _ = run_harness(cell, arm, d, catalog, log)
                mem[arm] = dict(exit=rc, **peak.result())
                print(cell, 'memory', arm, json.dumps(mem[arm]), flush=True)
        summary[cell] = dict(runs=done, complete=len(done) == len(order), compares=cmps, memory=mem,
                             results={str(k): v for k, v in results.items()})
    with open(os.path.join(out, 'summary.json'), 'w') as f:
        json.dump(summary, f, indent=1)
    print('DONE', flush=True)


if __name__ == '__main__':
    main()
