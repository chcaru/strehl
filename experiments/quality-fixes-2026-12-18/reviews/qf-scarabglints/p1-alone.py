"""Does the switch move the restoration's own measure? The bench's finish(alone=True): the window measured by itself, by three recipes."""
from rv import *
import re
for name in NAMES[:2]:
    w = inner(name)
    for arm, s in {'today': {}, 'cure': ARMS['cure'], 'both': ARMS['both']}.items():
        try:
            with render.held('rv ' + name, need=14):
                a = bench.finish(w, HAZE | AFTER | s, alone=True, camera=None if w.about.get('noise') else CAMERA, filled_by=w.build)
        except Exception as why:
            print(name, arm, 'REFUSED', re.sub(r'[A-Z]:[\\/]\S*', '(path)', str(why))[-600:], flush=True); continue
        said = a.said if isinstance(a.said, str) else '\n'.join(a.said)
        print('##', name, arm)
        for x in said.splitlines():
            if re.search('target|cutoff|designed|in-focus tiles|half', x): print('  ', re.sub(r'[A-Z]:[\\/]\S*', '(path)', re.sub(r'stack-\d+-\d+', 'stack-X', x)).strip()[:300], flush=True)
