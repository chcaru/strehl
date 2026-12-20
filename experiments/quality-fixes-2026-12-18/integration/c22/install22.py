"""Candidate 22: install on the PC (the owner's standing word of 2026-12-19, passed on by the root: install a checked
candidate when no Strehl desktop window is open and the owner is not using the PC). PC only; no Pi deploy.

    python -I install22.py check      (read only: the preconditions and the install folder against candidate 21)
    python -I install22.py install    (the install; refuses unless every precondition holds)

Preconditions: idle_s 300 or more and wow 0 by the root's idle probe; no Strehl.exe process without
--capture-receiver (no desktop open, installed or not); exactly one receiver process from the install folder; every
file of candidate 21's receipt in the install folder equal by SHA-256.

Install: (1) a roll-back copy of the install folder beside it, `Strehl-backup-<date>-c21-desktop-b03534778d92b0f1`,
checked file for file by SHA-256; (2) the receiver's own command line and working folder read from the process
table (held in memory, never printed or written: it names a config file that must not be opened); its listening
ports noted; (3) the receiver stopped by its process id; (4) the package's files copied over the install folder (not
`source`); (5) the receiver started again with exactly its command line and working folder, through
Win32_Process.Create (so it does not belong to this shell's process tree); (6) read back: every file of candidate
22's receipt equal by SHA-256, the receiver's process up with the same command line, listening on the same ports.
Writes c22\\install\\install-<time>.json (no command line, no config path, no key).
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

import psutil

INST = pathlib.Path(os.environ['LOCALAPPDATA']) / 'Programs' / 'Strehl'
PKG = pathlib.Path(r'C:\strehl-scratch\impl\integration\c22b\package')
OLD = pathlib.Path(r'C:\strehl-scratch\impl\integration\c21b\package\desktop-package.json')
OUT = pathlib.Path(r'C:\strehl-scratch\impl\integration\c22\install')
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'
BACKUP = INST.parent / ('Strehl-backup-%s-c21-desktop-b03534778d92b0f1' % time.strftime('%Y%m%d'))


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


def probe():
    line = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                          capture_output=True, text=True).stdout.strip()
    m = re.search(r'idle_s=([\d,]+)', line)
    w = re.search(r'wow=(\d+)', line)
    return line, (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1)


def strehl_processes():
    """(receivers, desktops): every Strehl.exe process, any folder; a receiver has --capture-receiver."""
    rec, desk = [], []
    for p in psutil.process_iter(['pid', 'name', 'exe', 'cmdline']):
        if (p.info.get('name') or '').lower() != 'strehl.exe':
            continue
        args = p.info.get('cmdline') or []
        if '\\target\\' in (p.info.get('exe') or '').lower():
            continue  # a cargo-built engine binary (strehl.exe) run by a test suite: not a desktop
        (rec if '--capture-receiver' in args else desk).append(p)
    return rec, desk


def receipt_check(receipt, folder):
    files = json.loads(pathlib.Path(receipt).read_text(encoding='utf-8'))['files']
    bad = []
    for f in files:
        p = folder / f['path']
        if not p.exists() or sha(p) != f['sha256']:
            bad.append(f['path'])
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
                        % pid], capture_output=True, text=True)
    d = json.loads(r.stdout)
    cwd = psutil.Process(pid).cwd()
    return d['c'], d['e'], cwd


def create_detached(command_line, cwd):
    env = dict(os.environ, C22_CMD=command_line, C22_CWD=cwd)
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        '$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments '
                        '@{CommandLine=$env:C22_CMD; CurrentDirectory=$env:C22_CWD}; '
                        '[Console]::Out.Write(("{0} {1}" -f $r.ReturnValue, $r.ProcessId))'],
                       capture_output=True, text=True, env=env)
    rv, pid = r.stdout.split()
    return int(rv), int(pid)


def main():
    mode = sys.argv[1]
    OUT.mkdir(parents=True, exist_ok=True)
    rep = dict(mode=mode, at=time.strftime('%Y-%m-%d %H:%M:%S'))
    line, idle, w = probe()
    rec, desk = strehl_processes()
    n_old, bad_old = receipt_check(OLD, INST)
    rep.update(probe=line, receivers=[p.pid for p in rec], desktops=[p.pid for p in desk],
               receiver_in_install=[os.path.normcase(p.info.get('exe') or '') == os.path.normcase(str(INST / 'Strehl.exe'))
                                    for p in rec],
               install_vs_c21=dict(files=n_old, differing=bad_old))
    ok = idle >= 300 and w == 0 and not desk and len(rec) == 1 and all(rep['receiver_in_install']) and not bad_old
    rep['preconditions_hold'] = ok
    if mode == 'check' or not ok:
        (OUT / ('%s-%s.json' % (mode, time.strftime('%Y%m%d-%H%M%S')))).write_text(json.dumps(rep, indent=1))
        print(json.dumps(rep, indent=1))
        return 0 if ok else 3
    r = rec[0]
    cmd, exe, cwd = raw_command_line(r.pid)
    ports = listening(r.pid)
    rep['receiver_before'] = dict(pid=r.pid, ports=ports, exe_is_install=os.path.normcase(exe) == os.path.normcase(
        str(INST / 'Strehl.exe')))
    # 1. Roll-back copy, checked.
    t0 = time.time()
    if BACKUP.exists():
        raise SystemExit('backup folder exists: %s' % BACKUP)
    shutil.copytree(INST, BACKUP)
    nb, badb = receipt_check(OLD, BACKUP)
    rep['backup'] = dict(folder=str(BACKUP), files=nb, differing=badb, seconds=round(time.time() - t0, 1))
    if badb:
        raise SystemExit('backup differs: %s' % badb)
    # 2-3. Stop the receiver by its pid.
    rep['receiver_stopped_at'] = time.strftime('%H:%M:%S')
    r.terminate()
    try:
        r.wait(20)
    except psutil.TimeoutExpired:
        r.kill()
        r.wait(10)
    # 4. Copy the package (not its source folder).
    files = json.loads((PKG / 'desktop-package.json').read_text(encoding='utf-8'))['files']
    for f in files:
        src = PKG / f['path']
        dst = INST / f['path']
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    shutil.copyfile(PKG / 'desktop-package.json', INST / 'desktop-package.json')
    # 5. Start the receiver again with its own command line and folder.
    rv, newpid = create_detached(cmd, cwd)
    rep['receiver_started_at'] = time.strftime('%H:%M:%S')
    rep['create'] = dict(return_value=rv, pid=newpid)
    # 6. Read back.
    n_new, bad_new = receipt_check(PKG / 'desktop-package.json', INST)
    rep['install_vs_c22'] = dict(files=n_new, differing=bad_new)
    new_ports = []
    for _ in range(30):
        time.sleep(1)
        new_ports = listening(newpid)
        if new_ports == ports and ports:
            break
    same_cmd = False
    try:
        same_cmd = raw_command_line(newpid)[0] == cmd
    except Exception:  # noqa: BLE001
        pass
    rep['receiver_after'] = dict(pid=newpid, alive=psutil.pid_exists(newpid), ports=new_ports, same_command_line=same_cmd,
                                 same_ports=new_ports == ports)
    rep['done_at'] = time.strftime('%Y-%m-%d %H:%M:%S')
    (OUT / ('install-%s.json' % time.strftime('%Y%m%d-%H%M%S'))).write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    return 0 if (not bad_new and rep['receiver_after']['alive'] and same_cmd and new_ports == ports) else 4


if __name__ == '__main__':
    sys.exit(main())
