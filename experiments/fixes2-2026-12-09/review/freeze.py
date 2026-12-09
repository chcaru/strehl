"""Review lane (copy of highlights/freeze.py with this lane's lock tag): the byte-freeze rows one at a time, each under render.lock (one render per hold).

  python freeze.py <worktree> <cargo target dir> <log>

Builds the release test first (no lock), then runs `cargo test --release --test byte-freeze` with
STREHL_FREEZE_IDS=<row> and STREHL_FREEZE_REQUIRE=1 per registry row, holding render.lock for each.
Writes every run's output and exit code to <log>.
"""
import os
import pathlib
import subprocess
import sys
import time

wt, target, logp = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
RENDER_LOCK, QUIET = LOCKS / 'render.lock', LOCKS / 'host-quiet.lock'
env = dict(os.environ, CARGO_TARGET_DIR=target, NASM='C:/Users/chris/AppData/Local/bin/NASM/nasm.exe')
base = ['cargo', 'test', '--locked', '--release', '-j', '8', '-p', 'strehl-cli', '--test', 'byte-freeze']
rows = [l.split('\t')[0] for l in open(pathlib.Path(wt) / 'crates/strehl-cli/tests/byte-freezes.tsv', encoding='utf-8')
        if l.strip() and not l.startswith('#')][1:]
with open(logp, 'w', encoding='utf-8') as log:
    rc = subprocess.run(base + ['--no-run'], cwd=wt, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
    log.write(f'\n== build exit {rc}\n')
    log.flush()
    for row in rows:
        while True:
            while QUIET.exists() or RENDER_LOCK.exists():
                time.sleep(20)
            try:
                fd = os.open(str(RENDER_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                continue
            os.write(fd, f'fix2-review-2026-12-09 byte-freeze {row} {time.strftime("%Y-%m-%d %H:%M:%S")}\n'.encode())
            os.close(fd)
            break
        try:
            e = dict(env, STREHL_FREEZE_IDS=row, STREHL_FREEZE_REQUIRE='1')
            rc = subprocess.run(base + ['--', '--nocapture'], cwd=wt, env=e, stdout=log,
                                stderr=subprocess.STDOUT).returncode
        finally:
            RENDER_LOCK.unlink(missing_ok=True)
        log.write(f'\n== {row} exit {rc}\n')
        log.flush()
        print(row, 'exit', rc, flush=True)
