"""Lane rig-night11: blocks C2, E and F under the second hold, one after another (each a `d11sets.py` call).

    python d11chain.py POS

Stops at the first non-zero exit. The STOP-CHAIN file in the scratch folder stops it between sets.
"""
import subprocess
import sys
import time

import nl

POS = sys.argv[1]
SETS = [
    ['C2', POS, 'on', '100:8:6', '--move-away', '17'],
    ['E', POS, 'on', '100:2.5:8', '320:2.5:8', '400:2:8', '800:1:8', '100:2:4', '--rounds', '4'],
    ['F', POS, 'on', '100:0.125:4', '100:0.04:4', '100:0.0333333333:4', '100:0.02:4', '100:0.0166666667:4',
     '100:0.01:4', '100:0.008:4', '100:0.004:4'],
]
for s in SETS:
    if (nl.SCR / 'STOP-CHAIN').exists():
        print('chain stopped before', s[0], flush=True)
        break
    print(time.strftime('%H:%M:%S'), 'set', ' '.join(s), flush=True)
    r = subprocess.run([sys.executable, 'd11sets.py'] + s)
    print(time.strftime('%H:%M:%S'), 'set', s[0], 'exit', r.returncode, flush=True)
    if r.returncode:
        break
