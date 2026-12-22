"""Review of qf-closeupp0: what the solve made of a planted input, against the truth of the plant.
python -I knockread.py <truth csv> <report folder> <align log> <gauge frame> : placed and step rms over the frame, plane px (gauge: that frame the identity in both)"""
import json, re, sys
import numpy as np
T = np.genfromtxt(sys.argv[1], delimiter=',', names=True); R = np.genfromtxt(sys.argv[2] + '/infocus-tracks.csv', delimiter=',', names=True)
r = int(sys.argv[4]); G = np.array([x + 1j * y for x in np.linspace(-2376, 2376, 17) for y in np.linspace(-1584, 1584, 11)])
def gauge(g, rot, x, y):
    a = 1 + g + 1j * rot; b = x + 1j * y; q = a / a[r]; return q, b - q * b[r]
def cmpr(A, B):
    d = np.array([(A[0][k] - B[0][k]) * G + A[1][k] - B[1][k] for k in range(len(A[0]))]); p = np.sqrt((abs(d) ** 2).mean(1))
    s = np.sqrt((abs(np.diff(d, axis=0)) ** 2).mean(1)); return p, s, abs(d).max(1)
t = gauge(T['g'], T['rot'], T['tx'], T['ty'])
for n, m in (('in-focus map', gauge(R['g'], R['rot'], R['tx'], R['ty'])), ('ordinary map', gauge(R['ladder_g'], R['ladder_rot'], R['ladder_tx'], R['ladder_ty']))):
    p, s, x = cmpr(t, m); k = np.argsort(-s)[:4]
    print('%s against the truth: placed rms %.2f (all frames), worst frame %d %.2f, largest at a corner %.2f | step: rms %.2f median %.2f, worst %s' % (n, np.sqrt((p ** 2).mean()), p.argmax(), p.max(), x.max(), np.sqrt((s ** 2).mean()), np.median(s), ', '.join('%d-%d %.2f' % (i, i + 1, s[i]) for i in k)))
j = json.load(open(sys.argv[2] + '/infocus-outcome.json'))
print('chosen in-focus:', j['chose_infocus'], '| keys:', [k for k in j if not isinstance(j[k], (dict, list))])
log = open(sys.argv[3], encoding='utf-8', errors='replace').read()
for q in (r'score [\d.]+ against [\d.]+ px[^\n]{0,60}', r'\d+ planes? on the prior alone', r'\d+ tiles, \d+ kept', r'\d+ of \d+ frames[^\n]{0,80}'):
    m = re.search(q, log); print('log:', m.group(0) if m else None)
