#!/usr/bin/env python3
"""Deploy the Strehl Capture host to a Pi, or roll a deploy back.

  deploy-pi.py HOST install BUILD_DIR [--dry-run] [ssh options]
  deploy-pi.py HOST rollback [BACKUP_DIR | --latest] [--dry-run] [ssh options]
  deploy-pi.py local install BUILD_DIR --root DIR [--dry-run] (placement test, on Linux as root)

BUILD_DIR holds `strehl-capture-headless` and `strehl-sony-ptp` built for the Pi
(tools/sony-control/build-pi.sh, or the cross-build in docs/pi-capture.md). An install also
installs or updates the hold watchdog's service and timer from tools/sony-control/systemd/ (the
same files provision-pi.py writes into an image), checks them with `systemd-analyze verify` first,
enables the timer, and creates the hold programs' folder. The previous binaries and units are
kept in /root/strehl-before-deploy-<time> on the Pi; `rollback --latest` puts the newest back.
It refuses while the host captures, has RAWs waiting or has the camera connected; it restarts
the host only when a binary changed. Running it again with the same build changes nothing.

`--dry-run` prints every action and changes nothing (on a Pi it runs as the SSH user, without
sudo). `local ... --root DIR` places files under DIR on this machine instead of a Pi's `/` (DIR
must hold etc/strehl-capture/headless.json); no service is touched there.

SSH options: --user (strehl), --identity FILE, --known-hosts FILE, --host-key-alias NAME.
Prints no key.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
INSTALLER = HERE / 'pi-install.py'
UNITS = HERE / 'systemd'
NAMES = ('strehl-capture-headless', 'strehl-sony-ptp')


def plan(args, stamp):
    spec = {'mode': args.command, 'dry': args.dry_run, 'stamp': stamp, 'root': args.root or '/'}
    if args.command == 'install':
        build = pathlib.Path(args.target)
        missing = [n for n in NAMES if not (build / n).is_file()]
        if missing:
            sys.exit(f'{build} lacks {", ".join(missing)}')
        spec['digests'] = {n: hashlib.sha256((build / n).read_bytes()).hexdigest() for n in NAMES}
        # Text mode: the checkout's line endings do not reach the Pi.
        spec['units'] = {p.name: p.read_text() for p in sorted(UNITS.iterdir()) if p.is_file()}
        if args.root:
            spec['stage'] = str(build.resolve())
    else:
        if args.target:
            spec['backup'] = args.target
    return spec


def installer_source(spec):
    source = INSTALLER.read_text()
    marker = 'SPEC_JSON = None'
    assert source.count(marker) == 1
    return source.replace(marker, 'SPEC_JSON = ' + repr(json.dumps(spec)), 1)


def ssh_base(args):
    base = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8']
    if args.identity:
        base += ['-i', args.identity]
    if args.known_hosts:
        base += ['-o', 'UserKnownHostsFile=' + args.known_hosts]
    if args.host_key_alias:
        base += ['-o', 'HostKeyAlias=' + args.host_key_alias]
    return base


def scp_base(args):
    return ['scp'] + ssh_base(args)[1:]


def remote_python(args, source, root):
    command = ('sudo ' if root else '') + 'python3 -'
    return subprocess.run(ssh_base(args) + [f'{args.user}@{args.host}', command],
                          input=source, text=True, capture_output=True, timeout=900)


def report(stdout, stderr, code):
    result = None
    for line in stdout.splitlines():
        if line.startswith('ACTION '):
            print(line[len('ACTION '):])
        elif line.startswith('RESULT '):
            result = json.loads(line[len('RESULT '):])
    if result is None:
        print(stderr.strip()[-2000:], file=sys.stderr)
        sys.exit(f'the installer gave no result (exit {code})')
    print(json.dumps({k: v for k, v in result.items() if k != 'actions'}, indent=2))
    if not result.get('ok'):
        sys.exit(2)
    if result.get('watchdog_heartbeat') is False:
        print('The hold watchdog has not run since the deploy: check strehl-hold-watchdog.timer.',
              file=sys.stderr)
        sys.exit(3)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('host', help='the Pi, or `local` with --root')
    p.add_argument('command', choices=['install', 'rollback'])
    p.add_argument('target', nargs='?', help='BUILD_DIR for install; BACKUP_DIR or --latest for rollback')
    p.add_argument('--latest', action='store_true', help='rollback: the newest backup')
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--root', help='place files under this folder instead of a Pi (Linux, as root)')
    p.add_argument('--user', default='strehl')
    p.add_argument('--identity')
    p.add_argument('--known-hosts')
    p.add_argument('--host-key-alias')
    args = p.parse_args()
    if args.command == 'install' and not args.target:
        p.error('install needs BUILD_DIR')
    if args.command == 'rollback' and not (args.target or args.latest):
        p.error('rollback needs BACKUP_DIR or --latest')
    if bool(args.root) != (args.host == 'local'):
        p.error('`local` goes with --root DIR, and --root only with `local`')
    if args.command == 'rollback' and args.target and args.latest:
        p.error('give BACKUP_DIR or --latest, not both')
    stamp = str(int(time.time()))
    spec = plan(args, stamp)

    if args.root:
        r = subprocess.run([sys.executable, '-c', installer_source(spec)], capture_output=True, text=True)
        report(r.stdout, r.stderr, r.returncode)
        return
    if args.command == 'install' and not args.dry_run:
        stage = f'/home/{args.user}/strehl-deploy-{stamp}'
        r = remote_python(args, f'import pathlib\npathlib.Path({stage!r}).mkdir(mode=0o700)\n', root=False)
        if r.returncode:
            sys.exit(f'could not make {stage}: {r.stderr.strip()[-500:]}')
        build = pathlib.Path(args.target)
        for n in NAMES:
            subprocess.run(scp_base(args) + [str(build / n), f'{args.user}@{args.host}:{stage}/{n}'],
                           check=True, timeout=600)
        spec['stage'] = stage
    # A dry install runs as the SSH user: it cannot change what root owns.
    as_root = not (args.dry_run and args.command == 'install')
    r = remote_python(args, installer_source(spec), root=as_root)
    report(r.stdout, r.stderr, r.returncode)


if __name__ == '__main__':
    main()
