"""One tree, asked with the whole answer of search(): the four figures for each set, with the doubt read from the words. python three.py TREE OUT SET ..."""
import sys, os, json, re, pathlib, tempfile, time
tree, out, *sets = sys.argv[1:]; sys.path.insert(0, tree + '/scripts'); os.environ['BENCH_STORE'] = tempfile.mkdtemp(dir='G:/strehl-work/tb-review-find/tmp'); os.environ.pop('BENCH_SHELF', None)
import bench; H = sys.modules['bench.help']; assert pathlib.Path(H.__file__).is_relative_to(pathlib.Path(tree).resolve())
N = re.compile(r'^  (\w+) \((?:a call|a page|not built yet|for a photograph with a history|what cannot[^)]*)\):', re.M); got = {}
for s in sets:
    c = dict.fromkeys('call found wrong wrong_sure guess_right_first guess_right3 guess_wrong3 guess none told claimed_sure first_wrong_sure sure'.split(), 0)
    for l in open(s, encoding='utf-8'):
        if not l.strip() or l[0] == '#': continue
        q, k, *_ = [p.strip() for p in l.split(' | ')]; k = [] if k == 'none' else [x for x in k.split() if not x.startswith('shelf:')]
        t = H.search(q); n = N.findall(t)[:3]; no = t.startswith(('Nothing', 'No call')); g = 'but this is a guess' in ' '.join(t.split()); right = not no and bool(set(n) & set(k))
        got[q] = [right if k else no, 'nothing' if no else 'guess' if g else 'sure', n]
        if k:
            c['call'] += 1; c['found'] += right; c['wrong'] += not no and not right; c['wrong_sure'] += not no and not right and not g
            c['guess'] += g; c['guess_right_first'] += g and n[0] in k; c['guess_right3'] += g and right; c['guess_wrong3'] += g and not right; c['sure'] += not no and not g; c['first_wrong_sure'] += not no and not g and n[0] not in k
        else: c['none'] += 1; c['told'] += no; c['claimed_sure'] += not no and not g
    print(pathlib.Path(s).name, c, flush=True)
json.dump(got, open(out, 'w'), ensure_ascii=False, indent=0)
