"""Read-only survey: every capture manifest under D:/StrehlCaptures with a plan.subject;
its reference focus against the capture's own focus range."""
import json
import pathlib
import sys

ROOT = pathlib.Path('D:/StrehlCaptures')
rows = []
for d in sorted(ROOT.iterdir()):
    m = d / 'manifest.json'
    if not m.is_file():
        continue
    try:
        v = json.loads(m.read_text())
    except Exception as e:
        print('unreadable', d.name, e, file=sys.stderr)
        continue
    plan = v.get('plan') or {}
    s = plan.get('subject')
    if not s:
        continue
    pos = v.get('focus_positions') or []
    lo, hi = (min(pos), max(pos)) if pos else (plan.get('start'), plan.get('end'))
    ref = s.get('reference_focus')
    prov = (s.get('provenance') or {})
    kind = prov.get('kind') if isinstance(prov, dict) else None
    rings = s.get('rings') or []
    key = json.dumps(rings)[:60]
    if ref is None or lo is None:
        out = None
    else:
        out = 0 if lo <= ref <= hi else (lo - ref if ref < lo else ref - hi)
    rows.append((d.name, v.get('capture_kind'), lo, hi, ref, out, kind, len(rings), hash(json.dumps(rings)) & 0xffff,
                 v.get('started_unix_ms')))
for r in rows:
    print('%-28s %-10s %6s..%-6s ref %-6s outside %-6s %-7s rings %d id %04x' % r[:9])
print(len(rows), 'captures with a subject')
