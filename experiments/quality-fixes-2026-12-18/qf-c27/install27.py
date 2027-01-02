"""Install a checked package of Strehl on this PC, in one command. Candidate 26's installer, made to take any package.

    python -I install27.py dry-run --package DIR                 reads only: what would be done, and what stands in the way
    python -I install27.py install --package DIR --word "..."    waits (up to 60 min) until every condition holds at once, then installs
    python -I install27.py heal                                  after an install that was cut off: the older Strehl, and a receiver that runs
    ... --root DIR --start FILE                                  a made place in the stead of LOCALAPPDATA, and its own start script (a trial)

What holds the install (`state`):
- fewer than 300 s since the last key or mouse movement, wow not 0, or any flag in the lock folder;
- a process named Strehl.exe, strehl-cli.exe or strehl-history.exe whose file lies in the install folder, other than the one receiver:
  an agent at work with the installed program is one of them;
- a process named Strehl.exe, from any folder, that has a top-level window with a title;
- not exactly one receiver of the install folder;
- a capture in progress: bytes written by the receiver in 10 s, or a connection from another machine.
Before all that: the package must equal its own receipt, and the installed folder must equal ITS own receipt (nobody changed it by hand).

Then, in this order:
1. A roll-back copy of the installed folder, compared. A note of the install (NOTE, beside the install folder) and a watcher, a process of
   its own. The new files beside the old ones, under other names, compared. The receiver runs all that while.
2. The conditions once more. Only then the receiver is stopped.
3. Each new file takes the place of the old one by a rename, the receipt last. The program must say its build within 30 s.
4. Whatever happened in 3, the receiver is started, by its own start script (run by name, not read), hidden. No check stands before that.
On a failure the older files come back first, each by itself: one that somebody holds stops neither the others nor the receiver.

**If this program is killed while the receiver is down,** the watcher sees that its process is gone and the note still lies there. It puts
the older files back and starts the receiver. A watcher was chosen over a note alone because nothing else on this PC would read the note
in time: shots would have nowhere to go until somebody looked. The note is for the case that the watcher is gone too (the power fails):
`heal`, or the next `install`, reads it and does the same. After a restart of the PC the receiver's own task starts it in any case.
Where a receiver runs from the newer Strehl.exe, it is stopped once at most, and only if nobody else holds that file, no program of the
install folder runs and no capture is in progress. Else it is left alone, and the report says why.

The newest two roll-back folders stay; older ones that an install gave their name are deleted. No settings are opened. The receiver's
command line is held in memory and never printed or written: the watcher has the start script alone. Every run ends with a report in LOG,
also one that fails in a way that nobody thought of. It ends with
0: done, or nothing in the way; 3: nothing was changed; 4: rolled back, every file as before, and the receiver runs;
5: a person must look: the receiver did not come up, or a file could not be put back or read. The watcher goes on trying for 15 minutes.
"""
import argparse, ctypes, hashlib, json, os, pathlib, re, shutil, subprocess, sys, time      # noqa: E401
from ctypes import wintypes
import psutil

ASK = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ASK.add_argument('mode', choices=('dry-run', 'install', 'heal', 'watch'))
ASK.add_argument('--package', type=pathlib.Path)
ASK.add_argument('--word', default='')
ASK.add_argument('--root', type=pathlib.Path)
ASK.add_argument('--start', type=pathlib.Path)
ASK.add_argument('--wait', type=float, default=3600)
ASK.add_argument('--pid', type=int)
ASK.add_argument('--born', type=float)
GIVEN = ASK.parse_args()
HOME = (GIVEN.root or pathlib.Path(os.environ['LOCALAPPDATA'])).resolve()
INST = HOME / 'Programs' / 'Strehl'
PKG = GIVEN.package and GIVEN.package.resolve()
LOG = pathlib.Path(r'C:\strehl-scratch\impl\qf-c27b\install')
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'
LOCKS = pathlib.Path(r'C:\strehl-scratch\impl\locks')      # a file *.flag in it: nothing new starts
START = GIVEN.start or HOME / 'StrehlCaptureReceiver' / 'Start receiver automatically.ps1'
NOTE = INST.parent / 'Strehl-install.json'
RECEIPT = 'desktop-package.json'
NEW = '.strehl-new'
NAMES = ('strehl.exe', 'strehl-cli.exe', 'strehl-history.exe')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


def probe():
    line = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                          capture_output=True, text=True, timeout=60).stdout.strip()
    m = re.search(r'idle_s=([\d,]+)', line)
    w = re.search(r'wow=(\d+)', line)
    return line, (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1)


def receipt_check(receipt, folder):
    files = json.loads(pathlib.Path(receipt).read_text(encoding='utf-8'))['files']
    bad = []
    for f in files:
        try:
            if sha(folder / f['path']) != f['sha256']:
                bad.append(f['path'])
        except FileNotFoundError:
            bad.append(f['path'])
        except OSError:
            bad.append(f['path'] + ' (cannot be read)')
    return len(files), bad


def listening(pid):
    try:
        return sorted({c.laddr.port for c in psutil.Process(pid).net_connections(kind='inet')
                       if c.status == psutil.CONN_LISTEN})
    except psutil.Error:
        return []


def raw_command_line(pid):
    """The process's own command line and working folder (Win32_Process), kept in memory only."""
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        '$p = Get-CimInstance Win32_Process -Filter "ProcessId=%d"; '
                        '[Console]::Out.Write((@{c=$p.CommandLine; e=$p.ExecutablePath} | ConvertTo-Json -Compress))'
                        % pid], capture_output=True, text=True, timeout=60)
    d = json.loads(r.stdout)
    cwd = psutil.Process(pid).cwd()
    return d['c'], d['e'], cwd


def create_hidden(command_line, cwd=None):
    """A process outside this one's tree, without a window: it lives on when this one is killed."""
    env = dict(os.environ, INSTALL_CMD=command_line, INSTALL_CWD=cwd or str(HOME))
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        '$s = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ShowWindow=[uint16]0}; '
                        '$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments '
                        '@{CommandLine=$env:INSTALL_CMD; CurrentDirectory=$env:INSTALL_CWD; ProcessStartupInformation=$s}; '
                        '[Console]::Out.Write(("{0} {1}" -f $r.ReturnValue, $r.ProcessId))'],
                       capture_output=True, text=True, env=env, timeout=60)
    rv, pid = r.stdout.split()
    return int(rv), int(pid or 0)


def norm(p): return os.path.normcase(str(p or ''))


def windows():
    """Process ids that own a top-level window with a title; the titles are not kept."""
    pids, u = set(), ctypes.windll.user32
    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(h, _):
        if u.GetWindowTextLengthW(h) > 0:
            pid = wintypes.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(pid)); pids.add(pid.value)
        return True
    if not u.EnumWindows(each, 0): raise OSError('the windows could not be listed')
    return pids


def split(procs, titled, inst):
    """(receivers of the install, processes that hold the install, the rest) of (pid, name, exe, is_receiver)."""
    mine, hold, rest = [], [], []
    for pid, name, exe, receiver in procs:
        inside = norm(exe).startswith(norm(inst) + os.sep)
        if inside and receiver and norm(name) == 'strehl.exe': mine.append(pid)
        elif inside or not exe or (norm(name) == 'strehl.exe' and pid in titled): hold.append(pid)
        else: rest.append(pid)
    return mine, hold, rest


def state():
    line, idle, wow = probe()
    procs = {}
    for p in psutil.process_iter(['pid', 'name', 'exe', 'cmdline']):
        if norm(p.info.get('name')) in NAMES:
            procs[p.pid] = (p, (p.pid, p.info['name'], p.info.get('exe') or '', '--capture-receiver' in (p.info.get('cmdline') or [])))
    mine, hold, rest = split([v[1] for v in procs.values()], windows(), INST)
    return dict(wow=wow, idle_s=idle, cpu_and_time=line[line.find('cpu_load'):], receivers=len(mine), holding=hold, other_strehl=rest,
                flag=[f.name for f in LOCKS.glob('*.flag')]), [procs[m][0] for m in mine]


def transfer(p):
    a = p.io_counters(); time.sleep(10); b = p.io_counters()
    far = [c for c in p.net_connections(kind='inet') if c.status == psutil.CONN_ESTABLISHED and c.raddr
           and not c.raddr.ip.startswith('127.')]
    return dict(read_bytes=b.read_bytes - a.read_bytes, write_bytes=b.write_bytes - a.write_bytes,
                established_from_elsewhere=len(far))


def still(t):
    return not t['established_from_elsewhere'] and t['write_bytes'] <= 1 << 20


def good(s, mine):
    return s['wow'] == 0 and s['idle_s'] >= 300 and not s['holding'] and not s['flag'] and s['receivers'] == 1 and len(mine) == 1


def start_receiver():
    """The owner's script, hidden and outside this shell's process tree."""
    return create_hidden('powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "%s"' % START)


def wait_receiver(ports, limit=60):
    t0 = time.time()
    while time.time() - t0 < limit:
        _, mine = state()
        if len(mine) == 1 and listening(mine[0].pid) == ports:
            return mine[0].pid
        time.sleep(1)
    return None


def stop_mine():
    for p in state()[1]:
        p.terminate()
        try: p.wait(20)
        except psutil.TimeoutExpired: p.kill(); p.wait(10)


def files_of(folder): return {f['path']: f['sha256'] for f in json.loads((folder / RECEIPT).read_text(encoding='utf-8'))['files']} | {RECEIPT: sha(folder / RECEIPT)}


def lay(src, name):
    """A file of `src` beside the installed one, whole, under another name. It is not in use yet."""
    shutil.copyfile(src / name, INST / (name + NEW))
    if sha(INST / (name + NEW)) != sha(src / name):
        raise OSError('%s was not copied whole' % name)


def swap(name, patience):
    """It takes the place of the installed one, at once and whole. One that somebody holds is tried again for `patience` seconds."""
    t0 = time.time()
    while True:
        try:
            return os.replace(INST / (name + NEW), INST / name)
        except PermissionError:
            if time.time() - t0 >= patience:
                raise
            time.sleep(1)


def put_back(backup, added, patience):
    """Every installed file as it is in `backup`, and none of `added` that the older Strehl did not have. Each by itself, and it never
    raises: what could not be done stands in the answer."""
    left = {}
    want = files_of(backup)
    for name in [*want, *sorted(set(added) - set(want))]:
        try:
            if name not in want:
                (INST / name).unlink(missing_ok=True)       # an earlier pass may have done it
            elif not (INST / name).is_file() or sha(INST / name) != want[name]:
                lay(backup, name)
                swap(name, patience)
        except Exception as why:
            left[name] = type(why).__name__
    for name in {*want, *added}:
        try:
            (INST / (name + NEW)).unlink(missing_ok=True)
        except OSError as why:
            left[name + NEW] = type(why).__name__
    return left


def bring_up(rep, key, ports, cmd=None, cwd=None):
    """A receiver that listens where the old one did. It never raises."""
    pid = by = None
    for how, start in (('its start script', start_receiver), ('its own old command line', lambda: create_hidden(cmd, cwd))):
        if pid or (start is not start_receiver and not cmd):
            break
        try:
            if not state()[1]:
                start()
            pid = wait_receiver(ports)
            by = how if pid else None
        except Exception as why:
            rep[key + '_trouble'] = type(why).__name__      # no more: a message could hold the command line
    rep[key] = dict(pid=pid, ports=listening(pid) if pid else [], by=by)
    return pid


def ready(rep, limit):
    """Wait until every condition holds at once; the last look is left in the report."""
    t0 = time.time()
    while True:
        s, mine = state()
        rep['state'], rep['transfer'] = s, transfer(mine[0]) if len(mine) == 1 else None
        t = rep['transfer']
        quiet = t is not None and still(t)
        s2, mine2 = state()      # the transfer look takes 10 s: look at the rest again after it
        if quiet and good(s, mine) and good(s2, mine2) and mine[0].pid == mine2[0].pid: return mine2[0]
        if time.time() - t0 >= limit:
            rep['stop'] = 'the conditions do not hold%s' % (' (%d s waited)' % limit if limit else ''); return None
        time.sleep(20)


def build(folder): return json.loads((folder / RECEIPT).read_text(encoding='utf-8'))['build_id']


def roll_backs():
    return sorted((p for p in INST.parent.glob('Strehl-backup-*-desktop-*') if p.is_dir() and not p.is_symlink() and p.suffix != '.part'), key=lambda p: p.stat().st_ctime)


def write_note(**more):
    part = NOTE.with_name(NOTE.name + NEW)
    part.write_text(json.dumps(more, indent=1), encoding='utf-8')
    os.replace(part, NOTE)


def not_now():
    """Why the running receiver is not stopped to put the older Strehl.exe back, in words; '' if it may be."""
    handle = ctypes.windll.kernel32.CreateFileW(str(INST / 'Strehl.exe'), 0x10000, 7, None, 3, 0, None)     # as a rename opens it; nothing is changed
    if handle == -1:
        return 'somebody else holds Strehl.exe, so to stop the receiver would be of no use'
    ctypes.windll.kernel32.CloseHandle(handle)
    s, mine = state()
    if s['holding']:
        return 'a program of the install folder runs'
    return '' if len(mine) == 1 and still(transfer(mine[0])) else 'a capture is in progress'


def heal(rep, minutes):
    """After an install that was cut off: the older files, and a receiver that runs. What the note names, and no more."""
    note = json.loads(NOTE.read_text(encoding='utf-8'))
    while GIVEN.mode != 'watch' and NOTE.exists() and 'watcher' in note and alive(*note['watcher']):
        time.sleep(1)                                       # it is at it already: two at once would start two receivers
    if not NOTE.exists():
        rep['healed'] = 'by the watcher'
        return 0
    backup = INST.parent / note['roll_back_folder']
    rep.update(healed=note['package'], back_to=note['before'])
    t0, left, stopped = time.time(), {}, ''
    while True:
        try:
            if 'Strehl.exe' in receipt_check(backup / RECEIPT, INST)[1] and state()[1]:
                rep['receiver_left_alone'] = why = 'it was stopped once already' if stopped else not_now()
                if not why:                                 # it runs from the file that must go, and nothing else is in the way
                    stopped = rep['receiver_stopped_at'] = time.strftime('%H:%M:%S')
                    stop_mine()
            left = put_back(backup, note['added'], 0)
        except Exception as why:
            rep['trouble'] = repr(why)
            left = {'': 'the roll-back folder was not read'}
        up = bring_up(rep, 'receiver', note['ports'])       # one that runs is left alone
        if (up and not left) or time.time() - t0 > 60 * minutes:
            break
        rep['not_put_back'] = left
        report(rep, 'it goes on trying', quiet=True)        # so that somebody who looks can see what it waits for
        time.sleep(5)
    rep['not_put_back'] = left
    if left or not up:
        rep['stop'] = 'a person must look'
        return 5
    NOTE.unlink()
    forget(rep, backup)
    return 0


def forget(rep, backup):
    """The roll-back copy of an install that did not stay, once the installed folder equals it: else no second try could be made today."""
    if not receipt_check(backup / RECEIPT, INST)[1]:
        shutil.rmtree(backup, ignore_errors=True)
        rep['roll_back_folder_deleted'] = 'the installed folder equals it'


def alive(pid, born):
    try:
        return abs(psutil.Process(pid).create_time() - born) <= 1
    except (psutil.Error, ValueError):
        return False


def watch(rep):
    """Wait while the installer lives. Where it is gone and its note is not, heal."""
    while alive(GIVEN.pid, GIVEN.born):
        if not NOTE.exists():
            return None
        time.sleep(1)
    time.sleep(2)                                           # the last thing it does is to take the note away
    return heal(rep, 15) if NOTE.exists() else None


def main(rep):
    mode = GIVEN.mode
    if mode == 'watch':
        return watch(rep)
    if mode == 'heal':
        if not NOTE.exists():
            rep['stop'] = 'no install was cut off'; return 3
        return heal(rep, 1)
    if not PKG or (mode == 'install' and not GIVEN.word):
        rep['stop'] = '--package, and for an install --word: whose word is it, and when was it given?'; return 3
    if NOTE.exists():
        rep['stop'] = 'an install was cut off here (%s). Call `heal` first' % NOTE
        if mode == 'dry-run' or heal(rep, 1): return 3
        del rep['stop']
    n, bad2 = receipt_check(PKG / RECEIPT, PKG); rep['package'] = dict(build=build(PKG), files=n, differing=bad2)
    n, bad = receipt_check(INST / RECEIPT, INST); rep['installed_before'] = dict(build=build(INST), files=n, differing=bad)
    backup = INST.parent / ('Strehl-backup-%s-%s' % (time.strftime('%Y%m%d'), build(INST)))
    rep['roll_back_folder'] = backup.name
    if bad or bad2:
        rep['stop'] = 'the package or the installed folder differs from its own receipt'; return 3
    if build(PKG) == build(INST):
        rep['stop'] = 'this build is installed already'; return 3
    if backup.exists():
        rep['stop'] = 'the roll-back folder exists: an install was made from this build today'; return 3
    if not START.is_file():
        rep['stop'] = 'the start script of the receiver is not there'; return 3
    if not ready(rep, 0 if mode == 'dry-run' else GIVEN.wait): return 3
    _, mine = state()
    if len(mine) != 1: rep['stop'] = 'not one receiver'; return 3
    cmd, _, cwd = raw_command_line(mine[0].pid)
    ports = listening(mine[0].pid)
    rep['receiver_before'] = dict(pid=mine[0].pid, ports=ports)
    if not ports: rep['stop'] = 'the receiver listens on no port'; return 3
    new, old = files_of(PKG), files_of(INST)
    if mode == 'dry-run':
        rep['would_delete'] = [p.name for p in roll_backs()[:-1]]
        rep['would'] = 'copy the installed folder, stop the receiver, put %d files in, start it again' % len(new)
        return 0
    part = backup.with_name(backup.name + '.part')
    try:                                                    # nothing of this is in use, and the receiver runs
        if part.exists(): shutil.rmtree(part)               # of an install that was killed while it copied
        shutil.copytree(INST, part)
        n, bad = receipt_check(INST / RECEIPT, part); rep['backup'] = dict(files=n, differing=bad)
        if bad: raise OSError('the roll-back copy differs')
        part.rename(backup)
        note = dict(package=build(PKG), before=build(INST), roll_back_folder=backup.name, added=sorted(set(new) - set(old)), ports=ports)
        write_note(**note)
        rv, pid = create_hidden('"%s" -I "%s" watch --root "%s" --start "%s" --pid %d --born %r' % (
            sys.executable, pathlib.Path(__file__).resolve(), HOME, START, os.getpid(), psutil.Process().create_time()))
        time.sleep(1)
        if rv or not psutil.pid_exists(pid): raise OSError('the watcher did not start')
        rep['watcher'] = pid
        write_note(**note, watcher=[pid, psutil.Process(pid).create_time()])
        for name in new:
            (INST / name).parent.mkdir(parents=True, exist_ok=True)
            lay(PKG, name)
        last = ready(rep, 300)
        if last is None or last.pid != rep['receiver_before']['pid']: raise OSError('the conditions no longer hold')
    except Exception as ex:
        rep['stop'] = 'nothing was changed: %r' % ex
        NOTE.unlink(missing_ok=True)
        for name in new: (INST / (name + NEW)).unlink(missing_ok=True)
        for p in (part, backup): shutil.rmtree(p, ignore_errors=True)
        return 3
    left = None
    rep['stopped_at'] = time.strftime('%H:%M:%S')
    try:
        stop_mine()
        for name in sorted(new, key=lambda n: n == RECEIPT):
            swap(name, 20)
        for name in set(old) - set(new): (INST / name).unlink()
        n, bad = receipt_check(PKG / RECEIPT, INST)
        rep['installed_after'] = dict(build=build(INST), files=n, differing=bad)
        if bad: raise RuntimeError('installed files differ')
        v = subprocess.run([str(INST / 'strehl-cli.exe'), '--version'], capture_output=True, text=True, creationflags=0x08000000, timeout=30)
        rep['version'] = v.stdout.strip()[:200]
        if build(PKG) not in rep['version']: raise RuntimeError('the installed program says another build')
    except BaseException as ex:
        rep['failed'] = repr(ex)
        left = put_back(backup, new, 20)
    finally:
        up = bring_up(rep, 'receiver_after', ports, cmd, cwd)
        rep['started_by'] = time.strftime('%H:%M:%S')
    if not up and left is None:                             # the new one does not come up: the older one again
        rep['failed'] = 'the receiver did not come up'
        try:
            stop_mine()
        finally:
            left = put_back(backup, new, 20)
            up = bring_up(rep, 'receiver_after_roll_back', ports, cmd, cwd)
    if left is not None:
        n, bad = receipt_check(backup / RECEIPT, INST)
        rep['rolled_back'] = dict(not_put_back=left, files=n, differing=bad)
    if not up or left or (left is not None and bad):
        rep['stop'] = 'a person must look. The watcher goes on trying for 15 minutes'
        return 5                                            # the note stays, so the watcher goes on
    NOTE.unlink()
    if left is not None:
        forget(rep, backup)
        return 4
    if (INST / 'source').is_dir(): shutil.rmtree(INST / 'source', ignore_errors=True); rep['source_snapshot'] = 'deleted'
    # Only the newest two roll-back folders stay. Each name is one that this project's installs gave; nothing else is touched.
    rep['roll_back_folders_deleted'] = [p.name for p in roll_backs()[:-2]]
    for p in roll_backs()[:-2]:
        shutil.rmtree(p, ignore_errors=True)
    rep['roll_back_folders_kept'] = [p.name for p in roll_backs()]
    return 0


def report(rep, code, quiet=False):
    rep['ends_with'] = code
    text = json.dumps(rep, indent=1, default=str)
    if not quiet:
        print(text, flush=True)
    try:
        LOG.mkdir(parents=True, exist_ok=True)
        p = LOG / ('%s-%s-%d.json' % (GIVEN.mode, rep['asked'].replace('-', '').replace(':', '').replace(' ', '-'), os.getpid()))
        p.write_text(text, encoding='utf-8')
    except OSError as why:
        if not quiet:
            print('no log could be written:', type(why).__name__)
        return
    if not quiet:
        print('log:', p)


if __name__ == '__main__':
    REP, CODE = dict(mode=GIVEN.mode, word=GIVEN.word, asked=time.strftime('%Y-%m-%d %H:%M:%S'), made_place=bool(GIVEN.root)), 5
    try:
        CODE = main(REP)
    except BaseException as ex:
        REP['stop'] = 'unforeseen: %r' % ex
        raise
    finally:
        if CODE is not None:                                # a watcher that had nothing to do says nothing
            report(REP, CODE)
    sys.exit(CODE or 0)
