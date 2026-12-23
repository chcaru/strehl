"""The package against its own receipt, against the worktree's sources and against candidate 24's source copy."""
import hashlib, json, pathlib      # noqa: E401
P, O = (pathlib.Path('C:/strehl-scratch/impl') / x for x in ('qf-c25/package/c25', 'qf-c24/package/c24'))
W = pathlib.Path('C:/strehl-scratch/impl/wt/qf-c25')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()      # noqa: E731
d = json.loads((P / 'desktop-package.json').read_text(encoding='utf-8'))
print(d['build_id'], 'receipt', len(d['files']), 'differing', [f['path'] for f in d['files'] if sha(P / f['path']) != f['sha256']])
json.dump({f['path']: f['sha256'] for f in d['files']}, open(P.parent / 'c25.json', 'w'), indent=1)
for f in d['files'][:3]:
    print(f['path'], f['sha256'], (P / f['path']).stat().st_size)
def src(q): return {p.relative_to(q / 'source').as_posix(): sha(p) for p in (q / 'source').rglob('*') if p.is_file()}
a, b = src(P), None
print('sources', len(a), 'not equal to the worktree', [k for k in a if k != 'desktop-source.json' and sha(W / k) != a[k]])
import zipfile
z = next(O.glob('strehl-source.zip')); y = zipfile.ZipFile(z); b = {n.split('/', 1)[1]: hashlib.sha256(y.read(n)).hexdigest() for n in y.namelist() if not n.endswith('/')}
print('against candidate 24: new', sorted(set(a) - set(b)), 'changed', sorted(k for k in a if k in b and a[k] != b[k]), 'gone', sorted(set(b) - set(a)))
