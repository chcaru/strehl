"""Round seven: each question of the search's sets on two trees: main and the lane. argv: the scripts folder of each. Prints which answers differ."""
import importlib.util, json, pathlib, subprocess, sys
ONE = '''
import importlib.util, json, sys; sys.path.insert(0, sys.argv[1]); s = importlib.util.spec_from_file_location("t", sys.argv[1] + "/test-help.py"); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
A = T.Asking; A.setUpClass(); out = []
for name, rows in A.sets().items():
    for q, calls in rows: how, _, best = A.known[q]; out.append([name, q, calls, how, [c for _, c in best[:3]]])
print("OUT" + json.dumps(out))
'''
got = [json.loads(subprocess.run([sys.executable, '-B', '-c', ONE, t], capture_output=True, encoding='utf-8', errors='replace').stdout.rpartition('OUT')[2]) for t in sys.argv[1:3]]
for t, rows in zip(('main', 'lane'), got):
    m = [r for r in rows if r[0].startswith(('build', 'held')) and r[2]]; sure = [r for r in m if r[3] == 'sure']
    print(t, 'of the measured sets', len(m), 'questions with a call; first name right', sum(r[4][0] in r[2] for r in m if r[4]), '; sure', len(sure), 'and right', sum(r[4][0] in r[2] for r in sure), '; among three', sum(bool(set(r[4]) & set(r[2])) for r in m))
b = {(r[0], r[1]): r for r in got[1]}
for r in got[0]:
    o = b.get((r[0], r[1]))
    if o and (o[3], o[4][:1]) != (r[3], r[4][:1]): print('  ', r[0], '|', r[1][:70], '| wants', r[2], '| main', r[3], r[4], '| lane', o[3], o[4])
