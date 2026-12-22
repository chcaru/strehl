"""Candidate 23: install on the PC, from candidate 22's installer (integration/c22/install22.py), PC only.

    python -I install23.py check | install

Differences: waits (up to 6 h) for the owner's own condition, no Strehl desktop open and idle_s 300 or more, and
wow 0; checks everything again just before the receiver is stopped; no transfer (the receiver's disk traffic still
for 10 s and no established connection from another machine); starts the receiver with the owner's own script
`Start receiver automatically.ps1` (run by name, not read), hidden; on any failure puts candidate 22 back.
Never prints or writes the receiver's command line.
"""
import json, os, pathlib, shutil, subprocess, sys, time
import psutil
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-c23\experiments\quality-fixes-2026-12-18\integration\c22')
import install22 as I

PKG = pathlib.Path(r'C:\strehl-scratch\impl\integration\c23\package')
OLD = pathlib.Path(r'C:\strehl-scratch\impl\integration\c22b\package\desktop-package.json')
OUT = pathlib.Path(r'C:\strehl-scratch\impl\integration\c23\install')
INST = I.INST
BACKUP = INST.parent / 'Strehl-backup-20261221-c22-desktop-524da95a7efa3939'
START = pathlib.Path(os.environ['LOCALAPPDATA']) / 'StrehlCaptureReceiver' / 'Start receiver automatically.ps1'


def norm(p): return os.path.normcase(str(p or ''))


def state():
    line, idle, wow = I.probe()
    rec, desk = I.strehl_processes()
    owner_desk = [p.pid for p in desk if 'strehl-scratch' not in norm(p.info.get('exe'))]
    mine = [p for p in rec if norm(p.info.get('exe')) == norm(INST / 'Strehl.exe')]
    return dict(line=line, idle=idle, wow=wow, receivers=len(rec), desktops=[p.pid for p in desk],
                owner_desktops=owner_desk), mine


def transfer(p):
    a = p.io_counters(); time.sleep(10); b = p.io_counters()
    far = [c for c in p.net_connections(kind='inet') if c.status == psutil.CONN_ESTABLISHED and c.raddr
           and not c.raddr.ip.startswith('127.')]
    return dict(read_bytes=b.read_bytes - a.read_bytes, write_bytes=b.write_bytes - a.write_bytes,
                established_from_elsewhere=len(far))


def good(s, mine):
    return s['idle'] >= 300 and s['wow'] == 0 and not s['desktops'] and s['receivers'] == 1 and len(mine) == 1


def start_receiver():
    """The owner's script, hidden and outside this shell's process tree."""
    env = dict(os.environ, C23_PS1=str(START))
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
        '$s = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ShowWindow=[uint16]0}; '
        '$c = "powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$env:C23_PS1`""; '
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


def main():
    mode = sys.argv[1]
    rep = dict(mode=mode, asked=time.strftime('%Y-%m-%d %H:%M:%S'))
    def out(code):
        p = OUT / ('%s-%s.json' % (mode, time.strftime('%Y%m%d-%H%M%S')))
        p.write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1)); return code
    n, bad = I.receipt_check(OLD, INST); rep['install_is_c22'] = dict(files=n, differing=bad)
    n, bad2 = I.receipt_check(PKG / 'desktop-package.json', PKG); rep['package_ok'] = dict(files=n, differing=bad2)
    if bad or bad2 or BACKUP.exists():
        rep['stop'] = 'install not candidate 22, package damaged, or the roll-back folder exists'; return out(3)
    t0 = time.time()
    while True:
        s, mine = state()
        if s['owner_desktops']:
            rep.update(state=s, stop='a Strehl desktop is open'); return out(3)
        if good(s, mine): break
        if mode == 'check': rep['state'] = s; rep['transfer'] = transfer(mine[0]) if mine else None; return out(3)
        if time.time() - t0 > 6 * 3600: rep.update(state=s, stop='no idle moment in 6 h'); return out(3)
        time.sleep(20)
    rep['state'] = s; rep['transfer'] = transfer(mine[0])
    busy = lambda t: t['established_from_elsewhere'] or t['write_bytes'] > 1 << 20
    if busy(rep['transfer']): rep['stop'] = 'the receiver looks busy'; return out(3)
    if mode == 'check': return out(0)
    cmd, _, cwd = I.raw_command_line(mine[0].pid)
    ports = I.listening(mine[0].pid)
    rep['receiver_before'] = dict(pid=mine[0].pid, ports=ports)
    if not ports: rep['stop'] = 'the receiver listens on no port'; return out(3)
    shutil.copytree(INST, BACKUP)
    n, bad = I.receipt_check(OLD, BACKUP); rep['backup'] = dict(folder=BACKUP.name, files=n, differing=bad)
    if bad: rep['stop'] = 'the roll-back copy differs'; return out(3)
    s, mine = state(); rep['state_just_before_the_stop'] = s
    if not good(s, mine): rep['stop'] = 'conditions no longer hold; nothing changed but the roll-back copy'; return out(3)
    rep['stopped_at'] = time.strftime('%H:%M:%S')
    try:
        stop_mine()
        if (INST / 'source').is_dir(): shutil.rmtree(INST / 'source'); rep['source_snapshot'] = 'deleted'
        put(PKG, PKG / 'desktop-package.json')
        n, bad = I.receipt_check(PKG / 'desktop-package.json', INST)
        rep['install_is_c23'] = dict(files=n, differing=bad)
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
