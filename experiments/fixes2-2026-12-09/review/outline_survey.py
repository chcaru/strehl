"""Independent read-only survey for the review lane: every capture manifest reachable from
D:/StrehlCaptures (recursive) and from the desktop catalog's stack sources, judged by the
engine's rule (strehl_core::subject::outline_fits_capture) and the host's rule
(strehl_capture::model::manifest_subject), margin 2000."""
import json
import os
import pathlib
import sys

MARGIN = 2000.0
roots = [pathlib.Path('D:/StrehlCaptures')]
manifests = set()
for r in roots:
    for p in r.rglob('manifest.json'):
        manifests.add(p.resolve())
cat = pathlib.Path(os.environ['LOCALAPPDATA']) / 'Strehl' / 'projects.json'
catalog_sources = 0
try:
    v = json.loads(cat.read_text(encoding='utf-8'))
    def walk(o):
        if isinstance(o, dict):
            for k, x in o.items():
                if k == 'source' and isinstance(x, str):
                    yield x
                else:
                    yield from walk(x)
        elif isinstance(o, list):
            for x in o:
                yield from walk(x)
    for s in walk(v):
        m = pathlib.Path(s) / 'manifest.json'
        catalog_sources += 1
        if m.is_file():
            manifests.add(m.resolve())
except Exception as e:
    print('catalog unreadable', e, file=sys.stderr)


def core(ref, positions, start, end):
    pos = [p for p in positions if isinstance(p, (int, float))]
    if pos:
        lo, hi = min(pos), max(pos)
    elif start == 0 and end == 0:
        return 'ok-unset', None
    else:
        lo, hi = start, end
    if ref is None or lo is None or hi is None:
        return 'ok-unjudged', None
    lo, hi = min(lo, hi), max(lo, hi)
    out = max(lo - ref, ref - hi, 0)
    return ('REFUSED' if out > MARGIN else 'ok'), out


def host(ref, positions, start, end):
    pos = [p for p in positions if isinstance(p, int) and 0 <= p <= 65535]
    if not pos:
        pos = [p for p in (start, end) if isinstance(p, int) and 0 <= p <= 65535 and p != 0]
    if ref is None or not pos:
        return 'ok-unjudged'
    out = max(min(pos) - ref, ref - max(pos), 0)
    return 'REFUSED' if out > MARGIN else 'ok'


rows = []
counts = {}
for m in sorted(manifests):
    try:
        v = json.loads(m.read_text(encoding='utf-8'))
    except Exception as e:
        print('unreadable', m, e, file=sys.stderr)
        continue
    plan = v.get('plan') or {}
    s = plan.get('subject')
    if not s:
        counts['no subject'] = counts.get('no subject', 0) + 1
        continue
    ref = s.get('reference_focus')
    positions = v.get('focus_positions') or []
    c, out = core(ref, positions, plan.get('start'), plan.get('end'))
    h = host(ref, positions, plan.get('start'), plan.get('end'))
    counts[c] = counts.get(c, 0) + 1
    pos = [p for p in positions if isinstance(p, (int, float))]
    rng = '%s..%s' % ((min(pos), max(pos)) if pos else (plan.get('start'), plan.get('end')))
    rows.append((str(m.parent), v.get('capture_kind'), rng, ref, out, c, h,
                 (s.get('provenance') or {}).get('kind') if isinstance(s.get('provenance'), dict) else None))
for r in rows:
    print('%-70s %-9s %-14s ref %-6s out %-6s core %-11s host %-11s %s' % r)
print('manifests', len(manifests), 'catalog sources', catalog_sources)
print(counts)
print('core/host disagree:', [r[0] for r in rows if (r[5] == 'REFUSED') != (r[6] == 'REFUSED')])
