"""Which functions differ between two programs: disassembly (dumpbin) cut at .pdata's function starts, addresses taken out.
    python -B fncmp.py <a.exe> <a.asm> <b.exe> <b.asm>  -> functions only in a, only in b, with their size and instruction classes"""
import bisect, collections, hashlib, json, re, struct, sys      # noqa: E401
def pdata(p):      # noqa: E302
    b = open(p, 'rb').read()
    pe = struct.unpack_from('<I', b, 60)[0]; n = struct.unpack_from('<H', b, pe + 6)[0]; opt = pe + 24      # noqa: E702
    base = struct.unpack_from('<Q', b, opt + 24)[0]; rva, size = struct.unpack_from('<II', b, opt + 112 + 24)      # noqa: E702
    sec = [struct.unpack_from('<8sIIII', b, opt + struct.unpack_from('<H', b, pe + 20)[0] + 40 * i) for i in range(n)]
    off = next(rva - v + r for _, vs, v, rs, r in sec if v <= rva < v + max(vs, rs))
    out = []
    for o in range(off, off + size, 12):
        s, e, u = struct.unpack_from('<III', b, o)
        if not s: continue      # noqa: E701
        uo = next((u - v + r for _, vs, v, rs, r in sec if v <= u < v + max(vs, rs)), None)
        chained = uo is not None and (b[uo] >> 3) & 4
        out.append((base + s, base + e, bool(chained)))
    return sorted(out)
def load(exe, asm):      # noqa: E302
    fn = [f for f in pdata(exe) if not f[2]]
    starts = [f[0] for f in fn]
    F = collections.defaultdict(list)
    for line in open(asm, encoding='latin1'):
        m = re.match(r'  ([0-9A-F]{16}): (\S+) *(.*)', line)
        if not m: continue      # noqa: E701
        a = int(m[1], 16); i = bisect.bisect_right(starts, a) - 1      # noqa: E702
        if i < 0: continue      # noqa: E701
        ops = re.sub(r'\b0000000[0-9A-F]{9}\b(?!h)', lambda t: 'L%d' % (int(t[0], 16) - starts[i]) if starts[i] <= int(t[0], 16) < (starts[i + 1] if i + 1 < len(starts) else 1 << 63) else 'X', m[3])
        ops = re.sub(r'\[0000000[0-9A-F]{9}h\]', '[X]', ops)
        F[starts[i]].append(m[2] + ' ' + re.sub(r'\b[0-9A-F]{6,}h', 'K', ops))
    return {s: (len(v), hashlib.md5('\n'.join(v).encode()).hexdigest(), v) for s, v in F.items()}
if __name__ == '__main__':      # noqa: E305
    A, B = load(sys.argv[1], sys.argv[2]), load(sys.argv[3], sys.argv[4])
    ca, cb = (collections.Counter(h for _, h, _ in X.values()) for X in (A, B))
    print('functions', len(A), len(B), 'the same code', sum((ca & cb).values()))
    out = {}
    for name, X, other in (('a', A, cb), ('b', B, ca)):
        only = sorted(((n, s, v) for s, (n, h, v) in X.items() if not other[h]), key=lambda t: -t[0])
        print(name, 'only', len(only), 'instructions', sum(n for n, _, _ in only))
        out[name] = [(hex(s), n, sum(1 for x in v if re.match(r'(v?(mul|add|sub|div|sqrt|max|min)[ps][sd])', x))) for n, s, v in only]
        for s, n, f in out[name][:45]: print('  ', s, n, 'float ops', f)      # noqa: E701
    json.dump(out, open('fncmp.json', 'w'))
