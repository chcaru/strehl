"""Review of the d6-gainmap build: malformed and reordered variants of one gain-map file (the scarab's Web file),
read by libavif 1.4.2 (avifdec to PNG, avifgainmaputil printmetadata and tonemap at the alternate headroom) with a
timeout, and by headless Edge 159 (one page of all variants; screenshot).

Variants: truncations at every box boundary of meta minus one byte and inside mdat; meta's children permuted
(iloc offsets unchanged, the sizes do not move); mdat moved before meta with iloc offsets rewritten (a valid file);
grpl removed; tmap payload with version 1, a zero gamma, a zero denominator, cut short (iloc length - 20).

  python fuzz.py <file.avif>
"""
import json
import pathlib
import subprocess
import sys

S = pathlib.Path('C:/strehl-scratch/impl/review-d6b')
AV = S / 'tools' / 'libavif'
F = S / 'fuzz'
F.mkdir(exist_ok=True)
src = pathlib.Path(sys.argv[1]).read_bytes()


def be(b, o, n):
    return int.from_bytes(b[o:o + n], 'big')


def boxes(b, off, end):
    out = []
    while off + 8 <= end:
        size = be(b, off, 4)
        out.append((bytes(b[off + 4:off + 8]), off, off + size))
        off += size
    return out


top = boxes(src, 0, len(src))
ftyp, meta, mdat = [x for x in top]
kids = boxes(src, meta[1] + 12, meta[2])   # meta is a full box: 8 + 4
variants = {}
for t, s, e in kids:
    variants[f'trunc-in-{t.decode()}'] = src[:e - 1]
variants['trunc-mdat-start'] = src[:mdat[1] + 100]
variants['trunc-mdat-half'] = src[:(mdat[1] + mdat[2]) // 2]
variants['trunc-last-byte'] = src[:-1]
head = src[meta[1]:meta[1] + 12]
body = {t: src[s:e] for t, s, e in kids}
order = [t for t, _, _ in kids]
for name, perm in (('grpl-first', [b'grpl'] + [t for t in order if t != b'grpl']),
                   ('iprp-before-iloc', [b'hdlr', b'pitm', b'iprp', b'iloc', b'iinf', b'iref', b'grpl']),
                   ('reversed-after-hdlr', [b'hdlr'] + order[1:][::-1])):
    newmeta = head + b''.join(body[t] for t in perm)
    assert len(newmeta) == meta[2] - meta[1]
    variants[f'reorder-meta-{name}'] = src[:meta[1]] + newmeta + src[meta[2]:]
# mdat before meta, iloc offsets rewritten
il = [x for x in kids if x[0] == b'iloc'][0]
mlen = mdat[2] - mdat[1]
b = bytearray(src[:ftyp[2]] + src[mdat[1]:mdat[2]] + src[meta[1]:meta[2]])
shift = mlen - (meta[2] - meta[1])  # mdat moved forward by the meta's length; data moves back
ilo = ftyp[2] + mlen + (il[1] - meta[1])
n = be(b, ilo + 12 + 2, 2)
p = ilo + 12 + 4
for _ in range(n):
    off = be(b, p + 6, 4)
    b[p + 6:p + 10] = (off - (meta[2] - meta[1])).to_bytes(4, 'big')
    p += 14
variants['mdat-before-meta-offsets-fixed'] = bytes(b)
# grpl removed: shrink meta
newmeta = bytearray(head + b''.join(body[t] for t in order if t != b'grpl'))
newmeta[0:4] = len(newmeta).to_bytes(4, 'big')
gl = len(body[b'grpl'])
b = bytearray(src[:meta[1]] + bytes(newmeta) + src[meta[2]:])
ilo = meta[1] + 12 + sum(len(body[t]) for t in order[:order.index(b'iloc')])
n = be(b, ilo + 12 + 2, 2)
p = ilo + 12 + 4
for _ in range(n):
    off = be(b, p + 6, 4)
    b[p + 6:p + 10] = (off - gl).to_bytes(4, 'big')
    p += 14
variants['grpl-removed'] = bytes(b)
# tmap payload corruptions (item 2, by iloc)
ilo = il[1]
n = be(src, ilo + 12 + 2, 2)
p = ilo + 12 + 4
loc = {}
for _ in range(n):
    loc[be(src, p, 2)] = (be(src, p + 6, 4), be(src, p + 10, 4), p)
    p += 14
to, tl, tp = loc[2]
def patch(off, val):
    b = bytearray(src)
    b[to + off:to + off + len(val)] = val
    return bytes(b)
variants['tmap-version-1'] = patch(0, b'\x01')
variants['tmap-gamma-0-ch0'] = patch(6 + 16 + 16, (0).to_bytes(4, 'big'))
variants['tmap-denominator-0-ch0-min'] = patch(6 + 16 + 4, (0).to_bytes(4, 'big'))
b = bytearray(src)
b[tp + 10:tp + 14] = (tl - 20).to_bytes(4, 'big')
variants['tmap-cut-short'] = bytes(b)

res = {}
for name, data in variants.items():
    f = F / f'{name}.avif'
    f.write_bytes(data)
    r = {}
    for tool, cmd in (('avifdec', [AV / 'avifdec.exe', f, F / f'{name}.png']),
                      ('printmetadata', [AV / 'avifgainmaputil.exe', 'printmetadata', f]),
                      ('tonemap', [AV / 'avifgainmaputil.exe', 'tonemap', f, F / f'{name}.tm.png', '--headroom', '2.3'])):
        try:
            p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, timeout=120)
            r[tool] = p.returncode
            if p.returncode not in (0, 1):
                r[tool + '_tail'] = (p.stdout + p.stderr)[-200:]
        except subprocess.TimeoutExpired:
            r[tool] = 'timeout'
    res[name] = r
    print(name, r, flush=True)
(S / 'results').mkdir(exist_ok=True)
(S / 'results' / 'fuzz.json').write_text(json.dumps(res, indent=1))
html = ''.join(f'<div style="display:inline-block;margin:4px"><div style="font:12px sans-serif;color:#ddd">{n}</div>'
               f'<img src="{(F / (n + ".avif")).as_uri()}" style="width:180px;height:120px;object-fit:cover;background:#444"></div>'
               for n in variants)
(F / 'page.html').write_text(f'<!doctype html><html><body style="margin:0;background:#202020">{html}</body></html>')
