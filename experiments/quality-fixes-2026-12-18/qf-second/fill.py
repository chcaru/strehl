"""Fills the windows of a capture, one after another, each a whole render in its turn on the card.   python -B fill.py harsh|crossed [how many]"""
from lib import *
import hashlib, bench
bench.PACE['STREHL_READ_AHEAD_MB'] = '512'; c = sys.argv[1]; old = json.loads((CHOSEN[c] / 'run.json').read_text('utf-8')); f = OUT / f'windows-{c}.json'; r = json.loads(f.read_text()) if f.exists() else []
assert old['set'] == SWITCHES and hashlib.sha256(open(old['map'], 'rb').read()).hexdigest() == old['map_sha256'] and os.path.isdir(old['capture'])
for at in CENTRES[:int(sys.argv[2]) if len(sys.argv) > 2 else 3]:
    if any(q['at'] == list(at) for q in r): continue
    t = time.time(); w = bench.window(old['capture'], at=at, size=SIZE, map=old['map'], turn=1, switches=SWITCHES); v = w.wide
    r.append(dict(at=at, folder=str(w.folder), corner=v.where(0, 0), shape=v.shape, planes=len(w.numbers), worst=w.worst)); f.write_text(json.dumps(r)); print(c, at, 'corner', v.where(0, 0), v.shape, len(w.numbers), 'planes; worst', w.worst, 'refused', len(w.refused or ()), '%.0f s' % (time.time() - t), flush=True)
