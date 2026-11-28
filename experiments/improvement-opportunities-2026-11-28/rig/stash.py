"""Move the lab bridge's kept RAWs (/home/strehl/lab/work/lab-<pid>-<n>.ARW) to
/home/strehl/lab/raw/<prefix>-<n>.ARW so `lab.py fetch` brings them home.

  stash.py <prefix>
"""
import subprocess
import sys

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
from bench import HOST, OPTIONS  # noqa: E402

program = '''
import os, glob, shutil
os.makedirs('/home/strehl/lab/raw', exist_ok=True)
names = glob.glob('/home/strehl/lab/work/lab-*.ARW')
for p in sorted(names, key=lambda p: int(p.rsplit('-', 1)[1].split('.')[0])):
    n = int(p.rsplit('-', 1)[1].split('.')[0])
    to = '/home/strehl/lab/raw/%s-%%d.ARW' %% n
    shutil.move(p, to)
    print(to, os.path.getsize(to))
st = os.statvfs('/home/strehl')
print('free GB', st.f_bavail * st.f_frsize / 1e9)
''' % sys.argv[1]
r = subprocess.run(['ssh', *OPTIONS, '-o', 'HostKeyAlias=10.0.0.187', 'strehl@' + HOST, 'python3 -'],
                   input=program.encode(), capture_output=True, timeout=120)
print(r.stdout.decode(), r.stderr.decode()[-300:])
