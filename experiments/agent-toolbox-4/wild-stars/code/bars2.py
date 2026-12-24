"""python bars2.py write A B | fold A B : many noise draws written first, then folded in one turn of the lock"""
import sys; mode,a,b=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); sys.argv=['bars.py','beetle','0']
from bars import *; import json
w=lambda s:G/'tmp'/f'w2-{s}'
if mode=='write':
    for s in range(a,b): (w(s)/'fr.json') if 0 else None; fr=write(w(s),s); (w(s)/'fr.json').write_text(json.dumps(fr)); print('written',s,time.strftime('%H:%M:%S'),flush=True)
else:
    while not all((w(s)/'fr.json').exists() for s in range(a,b)): time.sleep(3)
    t=lock()
    try:
        for s in range(a,b):
            fr=json.loads((w(s)/'fr.json').read_text())
            for tag,sel in (('all',slice(None)),('even',slice(0,None,2)),('odd',slice(1,None,2))): fold(w(s),fr[sel],f'{tag}-{s}')
    finally: unlock(t)
    for s in range(a,b): shutil.rmtree(w(s),ignore_errors=True)
