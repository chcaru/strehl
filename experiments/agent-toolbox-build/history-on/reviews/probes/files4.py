"""The files that off1.py left, main's beside the head's: it looked at none of them, for its own folder is called tmp."""
import hashlib, json, pathlib, re, sys
for D in sorted(pathlib.Path('G:/strehl-work/tb-review-history-on/tmp').glob('off1-*')):
    if not (D / 'head/run').exists() or not (D / 'main/run').exists(): continue
    def files(k):
        out = {}
        for base in ('run', 'state'):
            for p in sorted((D / k / base).rglob('*')):
                q = p.relative_to(D / k)
                if p.is_file() and not {'cache', 'tmp', 'local', 'roaming'} & set(q.parts) and not p.name.startswith(('session', 'request')):
                    t = p.read_bytes().replace(json.dumps(str(D / k))[1:-1].encode(), b'ROOT').replace(str(D / k).encode(), b'ROOT')
                    if p.suffix in ('.json', '.jsonl', '.log'): t = re.sub(rb'[0-9a-f]{32,64}|\b\d{10,13}\b|\d+\.\d{4,}', b'#', t)
                    out.setdefault(re.sub(r'\d{10,}|[0-9a-f]{32,}|[0-9a-f-]{36}', '#', str(q)), []).append((hashlib.sha256(t).hexdigest()[:12], p))
        return {k: sorted(v) for k, v in out.items()}
    a, b = files('main'), files('head'); same = [k for k in a if k in b and [x for x, _ in a[k]] == [x for x, _ in b[k]]]
    print(D.name, len(a), len(b), 'same', len(same), 'only one has', sorted(a.keys() ^ b.keys())); print('  same:', same); print('  differ:', [(k, [str(p.name) for _, p in a[k]][:2], a[k][0][1].stat().st_size, b[k][0][1].stat().st_size) for k in a if k in b and k not in same])
