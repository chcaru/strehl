"""Lane rig-night4: start a python script detached (no inherited handles), output to <scratch>/<log>.log/.err; print its pid.

    python detach.py LOGNAME script.py ARGS...
"""
import os
import subprocess
import sys

log = sys.argv[1]
scr = os.environ.get('STREHL_RIG_SCR', 'C:/strehl-scratch/impl/rig-night4/s')
out = open(os.path.join(scr, log + '.log'), 'ab')
err = open(os.path.join(scr, log + '.err'), 'ab')
p = subprocess.Popen([sys.executable, '-u'] + sys.argv[2:], stdout=out, stderr=err, stdin=subprocess.DEVNULL,
                     close_fds=True, creationflags=0x00000008 | 0x00000200)   # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
print(p.pid)
