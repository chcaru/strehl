"""hands4.py <writers> <steps each>: so many programs write one history at once, each its own slider, as agents and a person do. Every accepted step has to be there at the end, in both files."""
from kit import *
OUT = R / 'tmp' / f'hands-{time.time_ns()}'; OUT.mkdir(parents=True); ST = OUT / 'state'; run = made(OUT / 'run', 90, 60); e = run / 'result.strehl-edits.json'; h = run / 'result.strehl-history.jsonl'
n, k = int(sys.argv[1]), int(sys.argv[2]); S = ['contrast', 'shadows', 'whites', 'tint', 'vibrance', 'blacks', 'highlights', 'temperature'][:n]; model(HEAD, e, ST, 'begin', True)
env(ST, True); took, no, last, slow = [], [], {}, [0] * n
def hand(i):
    for j in range(k):
        t = time.time(); g = step(HEAD, e, ST, lambda s: s['global'].update({S[i]: float(j % 90 + 1)}), i == 0, by=f'agent {i}'); slow[i] = max(slow[i], time.time() - t)
        if 'refused' in g: no.append((i, j, g['refused'][:160]))
        else: took.append(g['done']['lines'][0] if 'done' in g else g); last[S[i]] = float(j % 90 + 1)
T = [threading.Thread(target=hand, args=(i,)) for i in range(n)]; [t.start() for t in T]; [t.join() for t in T]
L = [json.loads(l) for l in h.read_text('utf-8').splitlines()]; r = model(HEAD, e, ST, 'settings')
say('accepted', len(took)); say('numbers given twice', len(took) - len(set(took))); say('of them there', sum(1 for t in took if t < len(L) and L[t]['n'] == t and L[t]['do'] == 'step')); say('steps in the file', sum(l['do'] == 'step' for l in L)); say('refused', (len(no), sorted({x[2] for x in no})))
say('the end stands', all(r['settings']['global'][a] == b for a, b in last.items())); say('read only, noticed', (r['read_only'], r['noticed'])); say('both files alike', h.read_bytes() == h.with_name('result.strehl-history.spare.jsonl').read_bytes()); say('the longest wait of each hand, in seconds, only to see whether somebody starves', [round(x, 1) for x in slow])
