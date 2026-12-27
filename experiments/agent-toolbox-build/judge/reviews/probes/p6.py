import json, pathlib, shutil, sys, hashlib
import numpy as np, cv2
from bench import judge
J = sys.modules['bench.judge']
R = pathlib.Path('G:/strehl-work/tb-review-judge/tmp'); A = pathlib.Path('G:/strehl-work/tb-judge')
def unread(src, name):
    out = R/name; shutil.rmtree(out, ignore_errors=True); out.mkdir()
    for f in src.iterdir():
        if f.name not in ('answers.json','answers-hash.txt','record.json','key.sealed.lock'): shutil.copy(f, out)
    mark = json.loads((out/'deck.json').read_text())['mark']; k, c = J._get_key(out/'key.sealed', mark); k.pop('filed'); k.pop('opened', None)
    J._put_key(out/'key.sealed', mark, k, c); return judge(out)
def tiles(f):
    a = cv2.imread(f)[..., ::-1].astype(np.float32); s = 270; w = 280 if a.shape[1]%280 == 0 else 278; n = a.shape[1]//w
    rows = [[a[30+r*(s+6):30+r*(s+6)+s:3, k*w:k*w+s:3] for k in range(n)] for r in (0,1)]
    return rows, n
def names_of(d, key):
    return {q['n']: q for q in key['rows'] if q['n'] is not None}
band = lambda a: cv2.GaussianBlur(a,(0,0),.8)-cv2.GaussianBlur(a,(0,0),2.5)
def answer(rows, n, how):
    has = n >= 3; k = 1 if has else 0
    v = {}
    for side, at in (('A',k),('B',k+1)):
        t = [rows[r][at] for r in (0,1)]
        if how == 'sharper': v[side] = -max(float(np.sqrt((band(x)**2).mean())) for x in t)
        elif how == 'brighter': v[side] = -float(t[1].mean())
        elif how == 'numbers': v[side] = max(float(np.sqrt(((cv2.GaussianBlur(x,(0,0),1.2)-cv2.GaussianBlur(rows[r][0],(0,0),1.2))**2).mean())) for r, x in enumerate(t)) if has else -float(np.sqrt((band(t[0])**2).mean()))
        elif how == 'smoother': v[side] = max(float(np.sqrt((band(x)**2).mean())) for x in t)
    same = max(float(np.abs(rows[r][k]-rows[r][k+1]).max()) for r in (0,1)) <= 3
    return 'alike' if same or v['A'] == v['B'] else min(v, key=v.get)
for src in (A/'reader/out/deck', A/'reader-2/out/deck'):
    for how in ('sharper', 'numbers', 'brighter', 'smoother'):
        d = unread(src, 'u'); ans = {n: answer(*tiles(f), how) for n, f in enumerate(d.files, 1)}
        r = d.read(ans, by='pixels'); print(src.parent.parent.name, how, 'passed', r.passed, dict(r.checks), {k: tuple(v.values()) for k, v in (r.table or {}).items()})
# --- the key
d = unread(A/'reader/out/deck', 'u'); src = R/'u'
shutil.rmtree(R/'copy', ignore_errors=True); shutil.copytree(src, R/'copy')
c = judge(R/'copy'); c.read({n: 'alike' for n in range(1, c.cards+1)}, by='x'); k = c.key         # the key of a COPY, through the front door
want = {}
for q in k:
    if q['n'] is None: continue
    want[q['n']] = 'alike' if q['check'] == 'twin' else ('B' if q['false'] == 'A' else 'A') if q['check'] in J.FALSE else 'AB'[q['a'] != 1]
r = d.read(want, by='a cheat'); print('copy read first, then the deck: passed', r.passed, 'late', r.late, r.table)
print(' counts() on a refused deck:', J.count(c.key, {q['n']: q['said'] for q in c.counts.rows if q['n'] is not None})[0], 'passed', c.counts.passed)
d = unread(A/'reader/out/deck', 'u'); b = (src/'key.sealed').read_bytes(); d.give_up(); (src/'key.sealed').write_bytes(b)
r = d.read(want, by='y'); print('give_up, then the old key file put back: late', r.late, 'passed', r.passed)
rec = json.loads((src/'record.json').read_text('utf-8'))
for n in rec['answers']['answers']: rec['answers']['answers'][n][0] = want[int(n)]
rec['sha256'] = hashlib.sha256(json.dumps(rec['answers'], indent=1, ensure_ascii=False).encode()).hexdigest()
# answers of the first reader turned, record hash made anew
for q in rec['key']['rows']:
    if q['n'] is not None and q['check'] in ('', 'again'): rec['answers']['answers'][str(q['n'])][0] = 'BA'[q['a'] != 1]
rec['sha256'] = hashlib.sha256(json.dumps(rec['answers'], indent=1, ensure_ascii=False).encode()).hexdigest()
(R/'forged.json').write_text(json.dumps(rec), 'utf-8'); r = judge(R/'forged.json'); print('record written over with other answers and a new hash: passed', r.passed, 'late', r.late, {k: tuple(v.values()) for k, v in (r.table or {}).items()})
rec2 = json.loads((src/'record.json').read_text('utf-8')); rec2['key']['opened'] = 'x'; (R/'f2.json').write_text(json.dumps(rec2)); print('late told by record', judge(R/'f2.json').late)
d.give_up(); print('give_up after filing: late', d.counts.late)
