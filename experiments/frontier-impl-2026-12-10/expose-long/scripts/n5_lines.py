"""Lane expose-long, night 5: each render's restoration lines and group lines, and the per-channel restored MTF at
0.3 cycles/px against the target (the "weaker red and blue" question).

  python n5_lines.py <out.json> <lines.txt>
"""
import json
import pathlib
import re
import sys

OUT = pathlib.Path('C:/strehl-scratch/impl/expose-long/n5/out')
res = {}
keep = []
for d in sorted(OUT.iterdir()):
    log = d / 'log.txt'
    if not log.exists():
        continue
    lines = [ln.rstrip() for ln in log.read_text(encoding='utf-8', errors='replace').splitlines()
             if not ln.startswith('STREHL_UI_PROGRESS')]
    r = {}
    for ln in lines:
        s = ln.strip()
        m = re.match(r'([RGB]): cutoff ([0-9.]+) .*system -> restored \(target\) MTF at 0.2/0.3/0.4 '
                     r'([0-9.]+)->([0-9.]+) \(([0-9.]+)\) ([0-9.]+)->([0-9.]+) \(([0-9.]+)\)', s)
        if m:
            r['mtf_' + m.group(1)] = dict(cutoff=float(m.group(2)), sys02=float(m.group(3)), out02=float(m.group(4)),
                                          sys03=float(m.group(6)), out03=float(m.group(7)), target03=float(m.group(8)))
        m = re.match(r'([RGB]): noise power in 0.30-0.50 cycles/px x([0-9.]+) designed', s)
        if m:
            r['rise_' + m.group(1)] = float(m.group(2))
        if 'cutoffs R/G/B' in s:
            r['cutoff_source'] = s[:300]
        if s.startswith('optical restore : ON (default') or s.startswith('optical restore : NOT') or \
                s.startswith('optical restore : OFF'):
            r['restoration'] = s[:200]
        if ln.startswith('four-shot groups:'):
            r['groups'] = s[len('four-shot groups:'):].strip()[:160]
        if 'highlight' in s.lower() and ('fused' in s.lower() or 'NOT fused' in s):
            r.setdefault('highlight', []).append(s[:220])
        m = re.search(r'exit (-?\d+) wall (\d+) s', s)
        if m:
            r['exit'], r['wall_s'] = int(m.group(1)), int(m.group(2))
        if any(k in s for k in ('optical restore', 'cutoffs R/G/B', 'detail          :', 'four-shot groups:',
                                'R: cutoff', 'G: cutoff', 'B: cutoff', 'noise power in', 'blend transfer SET',
                                'usable in-focus')) or 'fused' in s:
            keep.append('%s | %s' % (d.name, s[:400]))
    sha = (d / 'sha256.txt').read_text().split() if (d / 'sha256.txt').exists() else ['?']
    r['master_sha256'] = sha[0]
    res[d.name] = r
    mt = ' '.join('%s %.2f/%.2f' % (c, r['mtf_' + c]['out03'], r['mtf_' + c]['target03'])
                  for c in 'RGB' if 'mtf_' + c in r)
    print('%-7s %s | MTF0.3 out/target %s | rise %s' % (
        d.name, sha[0][:12], mt, '/'.join('%.2f' % r.get('rise_' + c, 0) for c in 'RGB')))
pathlib.Path(sys.argv[1]).write_text(json.dumps(res, indent=1) + '\n')
pathlib.Path(sys.argv[2]).write_text('\n'.join(keep) + '\n', encoding='utf-8')
