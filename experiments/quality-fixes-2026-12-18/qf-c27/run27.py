"""Candidate 27, stage 1: whole-stack device renders with this lane's release build, one at a time under the shared lock.

    python -B run27.py plan                      the cells and their switches; runs nothing
    python -B run27.py dry                       the first 12 groups' frames only (--limit), each cell's switches: are they taken?
    python -B run27.py --go <cell> [<cell> ...]  whole stacks, ONLY after the root's go

A queue ticket for each render; a ticket at the head that cannot start for want of memory goes to the back within two minutes. 27 GB available
to start, stopped under 10 GB or after 15 minutes. Scratch LOCALAPPDATA, a fresh cache for each render, an own copy of the map. No timing.
"""
import hashlib, json, os, pathlib, shutil, subprocess, sys, time      # noqa: E401
import psutil

LANE = 'qf-c27'
NO_START, END = os.environ.get('C27_NO_START'), os.environ.get('C27_END')      # the root's times: 'YYYY-mm-dd HH:MM:SS'
S, G = pathlib.Path('C:/strehl-scratch/impl') / LANE, pathlib.Path('G:/strehl-work') / LANE
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
EXE = G / 'target/release/strehl.exe'
ENV = dict(STREHL_UI_PROGRESS='1', STREHL_GPU_FOLD='auto', STREHL_TEMPORAL_ENERGY='off', STREHL_DEPTH_MAP='on',
           STREHL_ALIGN_TILES='infocus', STREHL_HIGHLIGHT_SHIFT='fallback', STREHL_TONE_GROUND='key', STREHL_GROUND_REGION='robust',
           STREHL_PIXEL_SHIFT='remosaic', STREHL_PIXEL_SHIFT_ASSEMBLY='refused', STREHL_RESTORE_GLINTS='carry',
           STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
PRIVATE = pathlib.Path('C:/strehl-scratch/impl/qf-javanica2/folders-on-D.json')      # the captures' folder names stay out of the repository
PLACES = json.loads(pathlib.Path('C:/strehl-scratch/impl/qf-c27b/places.json').read_text(encoding='utf-8'))      # and so do the places of the older ones
ON_D = {e['what']: PLACES['captures'] + e['folder'] for e in json.loads(PRIVATE.read_text(encoding='utf-8'))} if PRIVATE.exists() else {}
CAP = {'dragonfly': (PLACES.get('dragonfly', ''), 'C:/strehl-scratch/impl/qf-c26/maps/dfly.warpmap.txt'),
       'green-scarab': (PLACES.get('green-scarab', ''), PLACES['green-scarab-map']),
       'cyphogastra-night': (ON_D.get('pass A', ''), 'G:/strehl-work/qf-c27/maps/cyphogastra-night.warpmap.txt'),      # solved by the first arm
       'cyphogastra-crossed': (ON_D.get('pass-X', ''), 'G:/strehl-work/qf-c27/maps/cyphogastra-crossed.warpmap.txt'),      # solved by the first arm
       'black-jewel-beetle': (PLACES['black-jewel-beetle'], 'C:/strehl-scratch/impl/qf-sternocera/stage-c/maps/A.txt')}
NEW = dict(STREHL_GLINT_LAYER_RING='layer', STREHL_PYRAMID_COARSE_EVIDENCE='relative-contrast')
CELLS = {'u-dragonfly': ('dragonfly', 'unset', {}, '754588422a1482eb'),
         'u-scarab': ('green-scarab', 'unset', {}, 'af2f8af5f5405132'),
         'scarab': ('green-scarab', 'ring-floor', NEW, None),
         'scarab-hot': ('green-scarab', 'ring-floor-hot-sites', NEW | dict(STREHL_HOT_SITES='stack'), None),
         'scarab-hits': ('green-scarab', 'ring-floor-hits', NEW | dict(STREHL_SITE_HITS='reject'), None),
         'beetle-hits': ('black-jewel-beetle', 'ring-floor-hits', NEW | dict(STREHL_SITE_HITS='reject'), None),
         'night-installed': ('cyphogastra-night', 'installed', {}, None),
         'night-ring-hits': ('cyphogastra-night', 'ring-hits', dict(STREHL_GLINT_LAYER_RING='layer', STREHL_SITE_HITS='reject'), None),
         'night-ring-floor-hits': ('cyphogastra-night', 'ring-floor-hits', NEW | dict(STREHL_SITE_HITS='reject'), None),
         'crossed-installed': ('cyphogastra-crossed', 'installed', {}, None),
         'crossed-ring-floor-hits': ('cyphogastra-crossed', 'ring-floor-hits', NEW | dict(STREHL_SITE_HITS='reject'), None),
         'beetle': ('black-jewel-beetle', 'ring-floor', NEW, None)}
SAY = ('build ', 'gpu fold', 'coarse evidence', 'glint layer', 'hot', 'site hits', 'depth map', 'optical restore : ', 'restor', 'warning', 'error')


def note(s):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + s
    print(line, flush=True)
    with open(S / 'ledger.txt', 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(1 << 24):
            h.update(b)
    return h.hexdigest()


def gb():
    return psutil.virtual_memory().available / 2 ** 30


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).iterdir())]


def acquire(tag, need):
    ticket, guard, short = None, None, None
    try:
        while True:
            if NO_START and time.strftime('%Y-%m-%d %H:%M:%S') >= NO_START:
                raise SystemExit(note('%s not started: past %s' % (tag, NO_START)) or 4)
            if ticket is None:
                ticket = QUEUE / ('%s-%s-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE, os.getpid()))
                ticket.write_text('%s %s\n' % (LANE, tag))
                subprocess.run([sys.executable, '-I', '-B', str(S / 'guard.py'), 'start', str(os.getpid()), str(ticket), str(LOCK)], check=True)
                short = None
            names = sorted(t.name for t in QUEUE.iterdir())
            if names and names[0] == ticket.name and not LOCK.exists() and not QUIET.exists():
                if gb() >= need:
                    tmp = LOCKS / ('.%s-%d' % (LANE, os.getpid()))
                    tmp.mkdir(exist_ok=True)
                    (tmp / 'owner.txt').write_text('%s %s pid %d %s\n' % (LANE, tag, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
                    try:
                        tmp.rename(LOCK)
                        return ticket
                    except OSError:
                        shutil.rmtree(tmp, ignore_errors=True)
                short = short or time.time()
                if time.time() - short > 90:      # the rule of 2026-12-23: step behind the next that can start
                    ticket.unlink(missing_ok=True)
                    ticket = None
                    note('%s: %.1f GB available, %d needed; ticket to the back' % (tag, gb(), need))
            else:
                short = None
            time.sleep(5)
    except BaseException:
        if ticket:
            ticket.unlink(missing_ok=True)
        raise


def release(ticket):
    try:
        if 'pid %d ' % os.getpid() in (LOCK / 'owner.txt').read_text():
            (LOCK / 'owner.txt').unlink()
            LOCK.rmdir()
    except OSError as e:
        note('lock: %s' % e)
    ticket.unlink(missing_ok=True)


def render(cell, limit=None):
    animal, arm, extra, want = CELLS[cell]
    cap, mapped = CAP[animal]
    out = G / ('dry' if limit else 'masters') / animal / arm
    out.mkdir(parents=True, exist_ok=True)
    work = G / 'work' / (cell + ('-dry' if limit else ''))
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env |= ENV | extra | dict(LOCALAPPDATA=str(S / 'local'), STREHL_CACHE_DIR=str(work / 'cache'), STREHL_HIGHLIGHT_REPORT=str(work / 'highlight-report.jsonl'))
    if not limit:      # a map is for all the frames
        solve = cell in ('night-installed', 'crossed-installed') and not pathlib.Path(mapped).exists()
        if not solve:
            shutil.copyfile(mapped, work / 'warpmap.txt')
            env['STREHL_WARPMAP'] = str(work / 'warpmap.txt')      # unset, the engine solves and writes under STREHL_CACHE_DIR, never in the capture
    master = out / 'master.tiff'
    master.unlink(missing_ok=True)
    cmd = [str(EXE), 'stack', cap, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'), '--linear-master', str(master)] + (['--limit', str(limit)] if limit else [])
    need = 16 if limit else 27
    ticket = acquire(cell + ('-dry' if limit else ''), need)
    low, why, ws, before, t0 = gb(), '', 0, listing(cap), time.time()
    try:
        with open(out / 'render.log', 'w', encoding='utf-8') as f:
            f.write('cmd: %s\nenv: %s\nstart %s\n' % (' '.join(cmd), ' '.join('%s=%s' % k for k in sorted(env.items()) if k[0].startswith('STREHL')), time.strftime('%Y-%m-%d %H:%M:%S')))
            f.flush()
            p = subprocess.Popen(cmd, env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x4000)
            while p.poll() is None:
                low = min(low, gb())
                try:
                    ws = max(ws, psutil.Process(p.pid).memory_info().peak_wset)
                except psutil.Error:
                    pass
                why = 'STOPPED under 10 GB' if low < 10 else 'STOPPED after 15 minutes' if time.time() - t0 > 900 else 'STOPPED: the root\'s end time' if END and time.strftime('%Y-%m-%d %H:%M:%S') >= END else ''
                if why:
                    p.kill()
                    p.wait()
                    break
                time.sleep(.5)
            f.write('\nexit %s %s lowest-available-gb %.1f\n' % (p.returncode, why, low))
    finally:
        release(ticket)
    if not limit and solve and p.returncode == 0:
        found = list((work / 'cache').rglob('*.warpmap.txt'))
        found = [q for q in found if 'S4-infocus' in q.read_text()] or found      # two are kept: the ordinary one and the one chosen
        assert len(found) == 1, found
        shutil.copyfile(found[0], mapped)
    said = [x.strip()[:330] for x in open(out / 'render.log', encoding='utf-8', errors='replace') if x.lower().startswith(SAY)]
    h = sha(master) if p.returncode == 0 and master.exists() else None
    r = dict(cell=cell, animal=animal, arm=arm, set=extra, capture=cap, map=mapped, map_sha256=None if limit else sha(mapped), exe_sha256=sha(EXE), exit=p.returncode, stopped=why,
             master_sha256=h, equal_to_candidate_26=h.startswith(want) if h and want and not limit else None, input_unchanged=before == listing(cap),
             lowest_available_gb=round(low, 1), peak_working_set_gb=round(ws / 2 ** 30, 1), lines=said)
    (out / 'run.json').write_text(json.dumps(r, indent=1) + '\n')
    (out / 'result.tiff').unlink(missing_ok=True)
    if extra and not limit:
        (out / 'README.txt').write_text('SWITCHES NOT YET CLEARED FOR USE\n\nFor looking and for the agents, not for the library. The rule of relative evidence with its floor has not been\n'
                                        'checked on the processor\'s fold. Switches: %s\n' % ' '.join('%s=%s' % x for x in extra.items()))
    if cell == 'night-ring-floor-hits' and not limit:
        (out / 'NOT CLEARED - LADDER STACK.txt').write_text('NOT CLEARED: LADDER STACK\n\nThis stack has an exposure ladder. The check of the rule of relative evidence on the processor\'s fold is still owed\n'
                                                            'for ladders. For looking only; nothing may be concluded from it about the rule.\n')
    if (work / 'highlight-report.jsonl').exists() and animal.startswith('cyphogastra'):
        shutil.copy(work / 'highlight-report.jsonl', out)
    shutil.rmtree(work, ignore_errors=True)
    note('%s%s exit %s %s master %s equal to 26 %s input unchanged %s low %.1f' % (cell, ' DRY' if limit else '', p.returncode, why, h, r['equal_to_candidate_26'], r['input_unchanged'], low))
    return p.returncode == 0 and r['equal_to_candidate_26'] is not False


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['dry']:
        for c in a[1:] or ['scarab-hot']:
            render(c, 48)
    elif a[:1] == ['--go']:
        for c in a[1:]:
            if not render(c):
                sys.exit(note('stops at ' + c) or 1)
        note('done: ' + ' '.join(a[1:]))
    else:
        for c, (n, arm, x, want) in CELLS.items():
            print(c, n, arm, x, want, all(pathlib.Path(q).exists() for q in CAP[n]))
