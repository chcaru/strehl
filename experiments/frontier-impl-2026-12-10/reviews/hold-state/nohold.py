"""Review of hold-state: with no holds configured, a 12-plane demo stack's journal and the host's
`holds` state compared between the base (e74f4a401) and this branch.
usage: python -I nohold.py <e2e-holds.py> <base bin> <new bin> <out>"""
import importlib.util, json, os, sys

E2E, BASE, NEW, OUT = [os.path.abspath(a) for a in sys.argv[1:5]]
spec = importlib.util.spec_from_file_location('e2e', E2E)
e2e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e2e)


def shape(folder):
    out = []
    for root, _, files in sorted(os.walk(os.path.join(folder, 'journals'))):
        for f in sorted(files):
            p = os.path.join(root, f)
            if f == 'events.jsonl':
                for line in open(p, encoding='utf-8'):
                    o = json.loads(line)
                    out.append((o['event'], tuple(sorted(o)), tuple(sorted(o.get('data') or {}))))
            elif f.endswith('.json'):
                out.append((f, tuple(sorted(json.load(open(p, encoding='utf-8'))))))
    return out


res = {}
for label, bins in (('base', BASE), ('new', NEW)):
    h = e2e.Host(bins, os.path.join(OUT, label), [], 'helper')
    os.remove(os.path.join(h.folder, 'holds.json'))
    h.start()
    try:
        h.plan_and_start(12)
        s = h.until('end', lambda s: s['phase'] in ('complete', 'stopped') and not s['busy'], 120)
        res[label] = dict(shape=shape(h.folder), message=s['message'], holds=s.get('holds'),
                          state_dir=sorted(os.listdir(os.path.join(h.folder, 'state'))) if os.path.isdir(os.path.join(h.folder, 'state')) else [])
    finally:
        h.kill()
b, n = res['base'], res['new']
print(json.dumps(dict(same_journal_shape=b['shape'] == n['shape'], events=len(b['shape']),
                      same_message=b['message'] == n['message'], same_holds_state=b['holds'] == n['holds'],
                      holds_new=n['holds'], state_dir=(b['state_dir'], n['state_dir']))))
