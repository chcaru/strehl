"""Run a lab script on the studio Pi with the experimental bridge (bytes-safe variant of
experiments/capture-pipeline-2026-11-20/ptp-lab/run-lab.py).

  lab.py run <script.txt> <log.jsonl> [timeout_s]
  lab.py fetch <local folder>           copy /home/strehl/lab/raw/* here and delete them there
  lab.py remove                         delete /home/strehl/lab

`run` needs the controller disconnected from the camera and the camera powered. A script is
one bridge command per line, fields separated by spaces; `#` lines are comments. `quit` is
appended, which restores the camera settings the script saved. Prints no keys.
"""
import json
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'outputs/shelly-power-2026-11-18'))
from bench import HOST, OPTIONS, state  # noqa: E402

LAB = '/home/strehl/lab'
HOSTOPT = [*OPTIONS, '-o', 'HostKeyAlias=10.0.0.187']


def ssh(script, timeout):
    return subprocess.run(['ssh', *HOSTOPT, 'strehl@' + HOST, 'python3 -'], input=script.encode(),
                          capture_output=True, timeout=timeout)


op = sys.argv[1]
if op == 'run':
    s = state()
    assert not s['connected'] and not s['busy'], 'disconnect the controller from the camera first'
    lines = [l.strip() for l in pathlib.Path(sys.argv[2]).read_text().splitlines()]
    cmds = ['\t'.join(l.split()) for l in lines if l and not l.startswith('#')]
    timeout = int(sys.argv[4]) if len(sys.argv) > 4 else 120
    program = '''
import subprocess, glob, os, sys
cmds = %r
p = subprocess.run([%r, 'serve-host', '/run/strehl-raw'], input=('\\n'.join(cmds) + '\\nquit\\n').encode(),
                   capture_output=True, timeout=%d)
sys.stdout.buffer.write(p.stdout)
sys.stdout.buffer.write(('\\n#EXIT %%d ' %% p.returncode).encode() + p.stderr[-1500:].replace(b'\\n', b' | ') + b'\\n')
left = glob.glob('/run/strehl-raw/lab-*')
for f in left:
    os.remove(f)
sys.stdout.buffer.write(('#LEFTOVER %%d\\n' %% len(left)).encode())
''' % (cmds, LAB + '/strehl-sony-ptp-lab', timeout)
    r = ssh(program, timeout + 30)
    out = r.stdout.replace(b'\r\n', b'\n')
    pathlib.Path(sys.argv[3]).write_bytes(out)
    n = 0
    for raw in out.splitlines():
        line = raw.decode('utf-8', 'replace')
        if line.startswith('#'):
            print(line[:400])
        elif line.strip():
            n += 1
            try:
                v = json.loads(line)
            except ValueError:
                print('??', line[:200])
                continue
            if v.get('ok') is False:
                print('ERROR', line[:300])
    print(n, 'lines ->', sys.argv[3], '| ssh exit', r.returncode, r.stderr[-300:].decode('utf-8', 'replace'))
elif op == 'fetch':
    out = pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    subprocess.run(['scp', '-q', '-r', *HOSTOPT, 'strehl@' + HOST + ':' + LAB + '/raw/.', str(out)], check=True)
    files = sorted(out.glob('*.ARW'))
    size = sum(f.stat().st_size for f in files)
    dt = time.time() - t0
    print('%d RAWs here, %.1f GB, %.0f s' % (len(files), size / 1e9, dt))
    r = ssh('import shutil\nshutil.rmtree("/home/strehl/lab/raw", ignore_errors=True)\nprint("remote RAWs removed")', 60)
    print(r.stdout.decode().strip())
elif op == 'remove':
    r = ssh('import shutil\nshutil.rmtree(%r, ignore_errors=True)\nprint("removed")' % LAB, 60)
    print(r.stdout.decode().strip())
else:
    raise SystemExit(__doc__)
