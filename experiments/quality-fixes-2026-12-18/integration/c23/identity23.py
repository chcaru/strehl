"""Candidate 23: every differing byte between two builds of the package, placed in the PE file.
    python -I identity23.py <package A> <package B>
"""
import json, pathlib, struct, sys, zipfile, hashlib
A, B = map(pathlib.Path, sys.argv[1:3])
ida, idb = (json.loads((p / 'desktop-package.json').read_text())['build_id'].encode() for p in (A, B))
def pe(b):
    e = struct.unpack_from('<I', b, 0x3c)[0]
    n, ts, _, _, opt = struct.unpack_from('<HIIIH', b, e + 6)
    o = e + 24; magic = struct.unpack_from('<H', b, o)[0]
    dd = o + (112 if magic == 0x20b else 96)
    secs = []
    for i in range(n):
        s = o + opt + 40 * i
        name = b[s:s+8].rstrip(b'\0').decode()
        vs, va, rs, rp = struct.unpack_from('<IIII', b, s + 8)
        secs.append((name, va, vs, rp, rs))
    off = lambda rva: next((rp + rva - va for _, va, vs, rp, rs in secs if va <= rva < va + max(vs, rs)), None)
    f = [('COFF link time', e + 8, 4), ('optional-header checksum', o + 64, 4)]
    drva, dsz = struct.unpack_from('<II', b, dd + 6 * 8)
    if drva:
        d0 = off(drva)
        for i in range(dsz // 28):
            q = d0 + 28 * i
            f.append(('debug entry %d time' % i, q + 4, 4))
            typ, size, rva, ptr = struct.unpack_from('<IIII', b, q + 12)
            f.append(('debug entry %d data type %d (%d bytes)' % (i, typ, size), ptr, size))
    erva = struct.unpack_from('<I', b, dd)[0]
    if erva: f.append(('export directory time', off(erva) + 4, 4))
    return f, secs
for x in ('Strehl.exe', 'strehl-cli.exe'):
    a, b = (A / x).read_bytes(), (B / x).read_bytes()
    print('==', x, len(a), len(b), 'same size', len(a) == len(b))
    if len(a) != len(b): continue
    f, secs = pe(b)
    k, p = [], b.find(idb)
    while p >= 0:
        k.append((p, a[p:p+len(ida)] == ida)); p = b.find(idb, p + 1)
    print(' build id in B at', [(hex(p), 'A holds its own id there' if m else 'A DIFFERS') for p, m in k])
    diff = [i for i in range(len(a)) if a[i] != b[i]] if a != b else []
    print(' differing bytes', len(diff))
    spots = [('build id', p, len(idb)) for p, m in k if m] + f
    left = []; count = {}
    for i in diff:
        n = next((n for n, s, l in spots if s <= i < s + l), None)
        if n is None: left.append(i)
        else: count.setdefault(n, []).append(i)
    for n, v in count.items(): print('  %-44s %3d bytes, %s..%s' % (n, len(v), hex(v[0]), hex(v[-1])))
    print('  UNEXPLAINED', len(left))
    run = []
    for i in left:
        if run and i - run[-1][1] <= 8: run[-1][1] = i
        else: run.append([i, i])
    for s, e in run[:40]:
        sec = next((n for n, va, vs, rp, rs in secs if rp <= s < rp + rs), 'header')
        print('   ', hex(s), hex(e), sec, a[max(0, s-24):e+24], '|', b[max(0, s-24):e+24])
fa = {p.relative_to(A).as_posix(): p for p in A.rglob('*') if p.is_file()}
fb = {p.relative_to(B).as_posix(): p for p in B.rglob('*') if p.is_file()}
print('== other files: only A', sorted(set(fa) - set(fb))[:10], 'only B', sorted(set(fb) - set(fa))[:10])
for n in sorted(set(fa) & set(fb)):
    x, y = fa[n].read_bytes(), fb[n].read_bytes()
    if x != y and not n.endswith('.exe'):
        print('  differs', n, len(x), len(y), 'equal after CRLF to LF:', x.replace(b'\r\n', b'\n') == y.replace(b'\r\n', b'\n'))
za, zb = zipfile.ZipFile(A / 'strehl-source.zip'), zipfile.ZipFile(B / 'strehl-source.zip')
na, nb = set(za.namelist()), set(zb.namelist())
print('  zip members', len(na), len(nb), 'names equal', na == nb, 'contents differ:', [n for n in sorted(na & nb) if za.read(n) != zb.read(n)])
