"""Lane restore-level: summarise scan.tsv (scan_logs.py) by distinct render outcome.

    python -I summarise_scan.py <scan.tsv>

Era: a log under C:\\strehl-scratch\\impl\\ outside the worktrees, or under experiments/frontier-impl-2026-12-10 or
experiments/frontier-2026-12-10, is from a build with the stepped clip level (fix round 2 of 2026-12-09); any other
committed log is older (always the base range) and is listed apart.

An outcome is (capture or log folder, used, planned, missing, hot, raised, fused planes, member plan, fallback,
target, fit, effective tiles); copies of one log, and repeat renders with the same outcome, count once.
Classes, for step-era outcomes whose render fused highlight groups on at least one plane:
- BASE-EARLY: judged at the base range (no raised line), 8 to 15 used, fewer than planned minus missing: the rule
  stopped at the base level with tiles near clipping that a fused ceiling might have let in.
- BASE-ALL: judged at the base range with every planned tile used (no higher level can add one).
- BASE-RICH: judged at the base range with 16 or more used.
- RAISED: judged at a fused ceiling.
- SHORT: under 8 used.
"""
import collections
import csv
import sys


def era(f):
    f = f.replace('/', '\\')
    if '\\experiments\\' in f:
        return 'step' if ('frontier-impl-2026-12-10' in f or 'frontier-2026-12-10' in f) else 'old'
    return 'step' if '\\strehl-scratch\\impl\\' in f else 'old'


def main(path):
    rows = list(csv.DictReader(open(path, encoding='utf-8'), delimiter='\t'))
    seen = collections.OrderedDict()
    for r in rows:
        parts = r['file'].replace('/', '\\').split('\\')
        ident = r['capture'].replace('\\', '/').rstrip('/').split('/')[-1] if r['capture'] else parts[-2]
        key = (era(r['file']), ident, r['used'], r['planned'], r['missing'], r['hot'], r['raised'],
               r['fused_planes'], r['member'], r['fallback'], r['target'], r['fit'], r['eff'])
        seen.setdefault(key, []).append(r['file'])
    cls = collections.defaultdict(list)
    for key, files in seen.items():
        r = dict(zip(['era', 'ident', 'used', 'planned', 'missing', 'hot', 'raised', 'fused', 'member', 'fallback',
                      'target', 'fit', 'eff'], key))
        fused = int(r['fused']) if r['fused'] else 0
        used = int(r['used'])
        avail = int(r['planned']) - int(r['missing'])
        if r['era'] == 'old':
            c = 'OLD-BUILD'
        elif fused == 0:
            c = 'NO-FUSION'
        elif used < 8:
            c = 'SHORT'
        elif r['raised']:
            c = 'RAISED'
        elif used >= 16:
            c = 'BASE-RICH'
        elif used >= avail:
            c = 'BASE-ALL'
        else:
            c = 'BASE-EARLY'
        cls[c].append((r, files))
    for c in ('BASE-EARLY', 'BASE-ALL', 'BASE-RICH', 'RAISED', 'SHORT', 'NO-FUSION', 'OLD-BUILD'):
        print('== %s: %d distinct outcomes, %d logs' % (c, len(cls[c]), sum(len(f) for _, f in cls[c])))
        for r, files in sorted(cls[c], key=lambda x: (int(x[0]['used']), x[0]['ident'])):
            print('  %-34s used %s/%s planned (missing %s, hot %s) raised %s fused %s member %s fallback %s '
                  'target %s fit %s eff %s | %d logs, e.g. %s'
                  % (r['ident'][:34], r['used'], r['planned'], r['missing'], r['hot'], r['raised'] or '-', r['fused'],
                     r['member'] or '-', r['fallback'] or '-', r['target'] or '-', r['fit'], r['eff'] or '-',
                     len(files), min(files, key=len).replace('C:\\strehl-scratch\\', '')))


if __name__ == '__main__':
    main(*sys.argv[1:])
