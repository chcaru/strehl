"""Candidate 24: install on the PC. A copy of candidate 23's installer (integration/c23/install23.py); names and paths changed,
and the roll-back folder. Run on the root's written order of 2026-12-22; the owner's word was that it may be done at any time,
so the 300 s of idle time are not asked for. Run at 21:16 on 2026-12-22, after his yes to
stopping the receiver (this sentence is the only change since).

What holds the install (`state`):
- wow not 0, or the quiet flag there (a capture runs);
- a process named Strehl.exe or strehl-cli.exe whose program file lies in the install folder, other than the one receiver;
- a process named Strehl.exe, from any folder, that has a main window (hidden or minimised windows of the program count too:
  any top-level window with a title);
- not exactly one receiver of the install folder;
- a transfer: bytes written by the receiver in 10 s, or a connection from another machine.
A lane's own strehl.exe from a scratch folder, without a window, reads nothing of the install and does not hold it.
If a condition fails, the script waits and looks again. It does not stop the receiver before all of them hold at once.

    python -I install24.py check | install

Differences to candidate 22's: waits (up to 6 h) for no Strehl desktop open and wow 0; checks everything again just before the receiver is stopped; no transfer (the receiver's disk traffic still
for 10 s and no established connection from another machine); starts the receiver with the owner's own script
`Start receiver automatically.ps1` (run by name, not read), hidden; on any failure puts candidate 23 back.
Never prints or writes the receiver's command line.
"""
import ctypes, json, os, pathlib, shutil, subprocess, sys, time
from ctypes import wintypes
import psutil
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-c24\experiments\quality-fixes-2026-12-18\integration\c22')
import install22 as I

PKG = pathlib.Path(r'C:\strehl-scratch\impl\qf-c24\package\c24')
OLD = pathlib.Path(r'C:\strehl-scratch\impl\integration\c23\package\desktop-package.json')
OUT = pathlib.Path(r'C:\strehl-scratch\impl\qf-c24\install')
INST = I.INST
QUIET = pathlib.Path(r'C:\strehl-scratch\impl\locks\quiet.flag')
BACKUP = INST.parent / ('Strehl-backup-%s-c23-desktop-86ea3d4578ae6eba' % time.strftime('%Y%m%d'))
START = pathlib.Path(os.environ['LOCALAPPDATA']) / 'StrehlCaptureReceiver' / 'Start receiver automatically.ps1'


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
    line, _, wow = I.probe()
    procs = {}
    for p in psutil.process_iter(['pid', 'name', 'exe', 'cmdline']):
        if norm(p.info.get('name')) in ('strehl.exe', 'strehl-cli.exe'):
            procs[p.pid] = (p, (p.pid, p.info['name'], p.info.get('exe') or '', '--capture-receiver' in (p.info.get('cmdline') or [])))
    mine, hold, rest = split([v[1] for v in procs.values()], windows(), INST)
    return dict(wow=wow, cpu_and_time=line[line.find('cpu_load'):], receivers=len(mine), holding=hold, other_strehl=rest,
                quiet_flag=QUIET.exists()), [procs[m][0] for m in mine]


def transfer(p):
    a = p.io_counters(); time.sleep(10); b = p.io_counters()
    far = [c for c in p.net_connections(kind='inet') if c.status == psutil.CONN_ESTABLISHED and c.raddr
           and not c.raddr.ip.startswith('127.')]
    return dict(read_bytes=b.read_bytes - a.read_bytes, write_bytes=b.write_bytes - a.write_bytes,
                established_from_elsewhere=len(far))


def good(s, mine):
    return s['wow'] == 0 and not s['holding'] and not s['quiet_flag'] and s['receivers'] == 1 and len(mine) == 1


def start_receiver():
    """The owner's script, hidden and outside this shell's process tree."""
    env = dict(os.environ, C24_PS1=str(START))
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
        '$s = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ShowWindow=[uint16]0}; '
        '$c = "powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$env:C24_PS1`""; '
        '$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments '
        '@{CommandLine=$c; ProcessStartupInformation=$s}; [Console]::Out.Write($r.ReturnValue)'],
        capture_output=True, text=True, env=env)
    return r.stdout.strip() + r.stderr.strip()[-200:]


def wait_receiver(ports, limit=60):
    t0 = time.time()
    while time.time() - t0 < limit:
        _, mine = state()
        if len(mine) == 1 and I.listening(mine[0].pid) == ports:
            return mine[0].pid
        time.sleep(1)
    return None


def stop_mine():
    for p in state()[1]:
        p.terminate()
        try: p.wait(20)
        except psutil.TimeoutExpired: p.kill(); p.wait(10)


def put(src, receipt):
    for f in json.loads(receipt.read_text(encoding='utf-8'))['files']:
        shutil.copyfile(src / f['path'], INST / f['path'])
    shutil.copyfile(receipt, INST / 'desktop-package.json')


def bring_up(rep, key, cmd, cwd, ports):
    rep[key + '_script'] = start_receiver()
    pid = wait_receiver(ports)
    if pid is None:  # the script did not bring it up: its own old command line, as candidate 22's install did
        stop_mine()
        rep[key + '_fallback'] = I.create_detached(cmd, cwd)
        pid = wait_receiver(ports)
    rep[key] = dict(pid=pid, ports=I.listening(pid) if pid else [],
                    same_command_line=bool(pid) and I.raw_command_line(pid)[0] == cmd)
    return pid


def ready(rep, limit):
    """Wait until every condition holds at once; the last look is left in the report."""
    t0 = time.time()
    while True:
        s, mine = state()
        rep['state'], rep['transfer'] = s, transfer(mine[0]) if len(mine) == 1 else None
        t = rep['transfer']
        quiet = t is not None and not t['established_from_elsewhere'] and t['write_bytes'] <= 1 << 20
        s2, mine2 = state()      # the transfer look takes 10 s: look at the rest again after it
        if quiet and good(s, mine) and good(s2, mine2) and mine[0].pid == mine2[0].pid: return mine2[0]
        if time.time() - t0 >= limit:
            rep['stop'] = 'the conditions do not hold%s' % (' (6 h waited)' if limit else ''); return None
        time.sleep(20)


def main():
    mode = sys.argv[1]
    rep = dict(mode=mode, asked=time.strftime('%Y-%m-%d %H:%M:%S'))
    def out(code):
        p = OUT / ('%s-%s.json' % (mode, time.strftime('%Y%m%d-%H%M%S')))
        p.write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1)); return code
    n, bad = I.receipt_check(OLD, INST); rep['install_is_c23_before'] = dict(files=n, differing=bad)
    n, bad2 = I.receipt_check(PKG / 'desktop-package.json', PKG); rep['package_ok'] = dict(files=n, differing=bad2)
    if bad or bad2 or BACKUP.exists():
        rep['stop'] = 'install not candidate 23, package damaged, or the roll-back folder exists'; return out(3)
    if not ready(rep, 0 if mode == 'check' else 6 * 3600): return out(3)
    if mode == 'check': return out(0)
    _, mine = state()
    if len(mine) != 1: rep['stop'] = 'not one receiver'; return out(3)
    cmd, _, cwd = I.raw_command_line(mine[0].pid)
    ports = I.listening(mine[0].pid)
    rep['receiver_before'] = dict(pid=mine[0].pid, ports=ports)
    if not ports: rep['stop'] = 'the receiver listens on no port'; return out(3)
    shutil.copytree(INST, BACKUP)
    n, bad = I.receipt_check(OLD, BACKUP); rep['backup'] = dict(folder=BACKUP.name, files=n, differing=bad)
    if bad: rep['stop'] = 'the roll-back copy differs'; return out(3)
    last = ready(rep, 6 * 3600)      # wait here too, with the receiver still running
    if last is None or last.pid != rep['receiver_before']['pid']:
        rep['stop'] = 'conditions no longer hold; nothing changed but the roll-back copy'; return out(3)
    rep['stopped_at'] = time.strftime('%H:%M:%S')
    try:
        stop_mine()
        if (INST / 'source').is_dir(): shutil.rmtree(INST / 'source'); rep['source_snapshot'] = 'deleted'
        put(PKG, PKG / 'desktop-package.json')
        n, bad = I.receipt_check(PKG / 'desktop-package.json', INST)
        rep['install_is_c24'] = dict(files=n, differing=bad)
        if bad: raise RuntimeError('installed files differ')
        if not bring_up(rep, 'receiver_after', cmd, cwd, ports): raise RuntimeError('the receiver did not come up')
        rep['started_by'] = time.strftime('%H:%M:%S')
    except Exception as ex:
        rep['failed'] = repr(ex)
        stop_mine(); put(BACKUP, BACKUP / 'desktop-package.json')
        rep['rolled_back'] = I.receipt_check(OLD, INST)
        bring_up(rep, 'receiver_after_roll_back', cmd, cwd, ports)
        return out(4)
    v = subprocess.run([str(INST / 'strehl-cli.exe'), '--version'], capture_output=True, text=True, creationflags=0x08000000)
    rep['version'] = v.stdout.strip()[:200]
    return out(0)


if __name__ == '__main__':
    sys.exit(main())
