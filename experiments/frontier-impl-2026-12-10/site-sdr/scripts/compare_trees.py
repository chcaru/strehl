"""Lane site-sdr: compare two staging trees and two manifests, file by file, by SHA-256.

  python compare_trees.py <staging-a> <staging-b> <manifest-a> <manifest-b> [album ...]

Prints every file only in one tree or with different bytes, the counts, and whether the manifests
are equal once `generatedAt` (the build's clock) is set aside. Exit 0 when everything is equal,
1 otherwise.
"""
import hashlib
import json
import pathlib
import sys


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tree(root, albums):
    out = {}
    for album in albums or [p.name for p in root.iterdir() if p.is_dir()]:
        base = root / album
        for p in sorted(base.rglob('*')):
            if p.is_file():
                out[p.relative_to(root).as_posix()] = sha(p)
    return out


a_root, b_root = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
ma, mb = (json.loads(pathlib.Path(p).read_text(encoding='utf-8')) for p in sys.argv[3:5])
albums = sys.argv[5:]
a, b = tree(a_root, albums), tree(b_root, albums)
only_a = sorted(set(a) - set(b))
only_b = sorted(set(b) - set(a))
diff = sorted(k for k in set(a) & set(b) if a[k] != b[k])
for k in only_a:
    print('only in A', k)
for k in only_b:
    print('only in B', k)
for k in diff:
    print('differs  ', k)
same = len(set(a) & set(b)) - len(diff)
print(f'files: A {len(a)}, B {len(b)}, identical {same}, different {len(diff)}, '
      f'only A {len(only_a)}, only B {len(only_b)}')
ma.pop('generatedAt', None)
mb.pop('generatedAt', None)
if albums:
    ma['albums'] = [x for x in ma['albums'] if x['id'] in albums]
    mb['albums'] = [x for x in mb['albums'] if x['id'] in albums]
manifest_same = ma == mb
print('manifests equal apart from generatedAt:', manifest_same)
sys.exit(0 if not (only_a or only_b or diff) and manifest_same else 1)
