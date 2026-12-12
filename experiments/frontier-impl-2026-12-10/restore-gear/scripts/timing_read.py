"""Lane restore-gear: the root's rule 51 timing of 2026-12-11, read from its logs (no new timing).

  python timing_read.py <timing out dir> > results/timing-read.txt

Per render (warm-ups shown, not counted): the wall time, the restoration's own elapsed time as the engine logs it at
the end of `restore()` (the "cutoffs R/G/B ...; N s" line: from the tile spectra to the last channel written, the
chroma filter included), its traced phases ("restore trace"), and each pass's fold-trace total. Then per (stack,
fold): means and ranges of A (off) and B (on), the wall difference, and the restoration's elapsed time in B against
the same on the product stack, which passes the tile limit today and is restored in both arms.
"""
import json
import pathlib
import re
import statistics
import sys

root = pathlib.Path(sys.argv[1])
rows = []
for line in (root / 'timing.jsonl').read_text(encoding='utf-8').splitlines():
    r = json.loads(line)
    if 'tag' not in r:
        continue
    log = (root / 'out' / r['tag'] / 'log.txt').read_text(encoding='utf-8', errors='replace')
    m = re.search(r'DN over black\); ([0-9.]+) s', log)
    restore_s = float(m.group(1)) if m else None
    phases = [(p, float(ms)) for p, ms in re.findall(r'restore trace   : (\S.*?) ([0-9]+) ms', log)]
    traced = sum(ms for p, ms in phases if not p.startswith(' ')) / 1000.0
    applied = 'NOT APPLIED' not in log
    folds = [float(x) for x in re.findall(r'fold trace[^\n]*?([0-9.]+) s', log)]
    rows.append(dict(tag=r['tag'], stack=r['stack'], fold=r['fold'], arm=r['arm'], rep=r['repeat'],
                     wall=r['wall_s'], restore_s=restore_s, traced_s=traced, applied=applied, folds=folds,
                     sha=(r.get('master_sha256') or '')[:8]))
    print('%-20s wall %6.1f s  restored %-5s  restore() %5s s  traced phases %5.2f s  master %s' % (
        r['tag'], r['wall_s'], applied, '%.1f' % restore_s if restore_s is not None else '-', traced,
        (r.get('master_sha256') or '')[:8]))

print()
for stack in ('product', 'b7'):
    for fold in ('gpu', 'cpu'):
        a = [x for x in rows if x['stack'] == stack and x['fold'] == fold and x['arm'] == 'A' and x['rep'] != 'warm']
        b = [x for x in rows if x['stack'] == stack and x['fold'] == fold and x['arm'] == 'B' and x['rep'] != 'warm']
        if not a or not b:
            continue
        wa = [x['wall'] for x in a]
        wb = [x['wall'] for x in b]
        rb = [x['restore_s'] for x in b if x['restore_s'] is not None]
        ra = [x['restore_s'] for x in a if x['restore_s'] is not None]
        print('%-7s %s: A %.1f s [%.1f-%.1f], B %.1f s [%.1f-%.1f]; B - A %+.1f s (medians %+.1f); restore() A %s, B %s' % (
            stack, fold, statistics.mean(wa), min(wa), max(wa), statistics.mean(wb), min(wb), max(wb),
            statistics.mean(wb) - statistics.mean(wa), statistics.median(wb) - statistics.median(wa),
            '%.2f s' % statistics.mean(ra) if ra else '-', '%.2f s' % statistics.mean(rb) if rb else '-'))
