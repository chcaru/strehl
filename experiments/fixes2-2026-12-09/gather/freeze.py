"""Byte-freeze with the switch off, under render.lock (gather lane, fix round 2 of 2026-12-09).

  python freeze.py <worktree> <cargo target dir> <log>

Compiles the release byte-freeze test first (no lock), then takes C:/strehl-scratch/sw/locks/render.lock
(O_EXCL, waiting while it or host-quiet.lock exists), runs
`STREHL_FREEZE_REQUIRE=1 cargo test --release --locked -j 8 -p strehl-cli --test byte-freeze` and releases
the lock. Every STREHL_* of the caller is removed. Writes the full output to <log> and the exit code last.
"""
import os
import pathlib
import subprocess
import sys
import time

wt, target, log = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
env.update({'CARGO_TARGET_DIR': target, 'NASM': 'C:/Users/chris/AppData/Local/bin/NASM/nasm.exe'})
base = ['cargo', 'test', '--release', '--locked', '-j', '8', '-p', 'strehl-cli', '--test', 'byte-freeze']
with open(log, 'w', encoding='utf-8', errors='replace') as f:
    rc = subprocess.run(base + ['--no-run'], cwd=wt, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
    f.write(f'compile exit {rc}\n')
    if rc != 0:
        sys.exit(rc)
    while True:
        while (LOCKS / 'host-quiet.lock').exists() or (LOCKS / 'render.lock').exists():
            time.sleep(30)
        try:
            fd = os.open(str(LOCKS / 'render.lock'), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            continue
        os.write(fd, f'fix2-gather byte-freeze {time.strftime("%Y-%m-%d %H:%M:%S")}\n'.encode())
        os.close(fd)
        break
    try:
        env['STREHL_FREEZE_REQUIRE'] = '1'
        rc = subprocess.run(base, cwd=wt, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
    finally:
        (LOCKS / 'render.lock').unlink(missing_ok=True)
    f.write(f'exit {rc}\n')
sys.exit(rc)
