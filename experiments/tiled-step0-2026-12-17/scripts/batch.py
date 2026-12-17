"""Lane step0-analysis: run a queue of renders one at a time through render.py.

    python -I batch.py <queue.txt>

Each queue line: `<tag> <capture or arm dir> [KEY=VALUE ...]`; `#` starts a comment. A tag whose
render/<tag>/sha256.txt reads exit 0 is skipped. Before each render, while quiet.flag exists, waits in steps of
3 minutes (no tight loop). A refusal (exit 4: the owner at the PC, too little memory, the flag) is retried after
3 minutes, up to 40 times. A watchdog stop (exit 3) or an owner-back stop (exit 5) stops the queue and is reported.
"""
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).parent
EXE = r'C:\strehl-scratch\impl\step0-analysis\bin\strehl-cli.exe'
SCR = pathlib.Path('C:/strehl-scratch/impl/step0-analysis/render')
QUIET = pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag')

for line in pathlib.Path(sys.argv[1]).read_text().splitlines():
    line = line.split('#', 1)[0].strip()
    if not line:
        continue
    tag, capture, *kv = line.split()
    done = SCR / tag / 'sha256.txt'
    if done.exists() and 'exit 0' in done.read_text():
        print(time.strftime('%H:%M:%S'), tag, 'already done', flush=True)
        continue
    tries = 0
    while True:
        while QUIET.exists():
            print(time.strftime('%H:%M:%S'), 'quiet.flag present; waiting 3 min', flush=True)
            time.sleep(180)
        rc = subprocess.call([sys.executable, '-I', str(HERE / 'render.py'), tag, EXE, capture, *kv])
        print(time.strftime('%H:%M:%S'), tag, 'exit', rc, flush=True)
        if rc == 4 and tries < 40:
            tries += 1
            time.sleep(180)
            continue
        break
    if rc in (3, 5):
        print('STOPPING the queue after', tag, 'exit', rc, flush=True)
        sys.exit(rc)
