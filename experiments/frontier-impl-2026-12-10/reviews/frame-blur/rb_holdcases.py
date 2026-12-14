"""Review of round 15: the hold sentence against every capture journal at hand.

  python rb_holdcases.py <out.json> <folder with capture folders> [...]

A line-for-line port of `follow_smear::hold_sentence_in` (b4bf4cd92) over each capture's `events.jsonl` (read only),
with the facts the sentence rests on: each `hold_applied` (name, outcome, adopted, takeover), the names in
`holds_settled`, any `hold_marked` (reason), and the end's `holds` summary (`held`, each hold's outcome, ended,
settled_at). The port is checked against the built engine on the captures where the stack speaks (the record says
which). Printed: one line per capture with hold events, grouped by the sentence it would give.
"""
import json
import pathlib
import sys


def sentence(text):
    applied, settled, summary, marked = [], set(), None, []
    facts = []
    for l in text.splitlines():
        if '"hold' not in l:
            continue
        try:
            e = json.loads(l)
        except ValueError:
            continue
        d = e.get('data') or {}
        ev = e.get('event')
        if ev == 'hold_applied':
            name = d.get('name')
            if isinstance(name, str):
                applied = [(n, h) for n, h in applied if n != name]
                applied.append((name, d.get('outcome') == 'held'))
                facts.append('applied %s outcome=%s adopted=%s' % (name, d.get('outcome'), d.get('adopted')))
        elif ev == 'holds_settled':
            for n in d.get('holds') or []:
                if isinstance(n, str):
                    settled.add(n)
            facts.append('settled %s' % (d.get('holds'),))
        elif ev == 'holds':
            summary = d
            facts.append('summary held=%s %s' % (d.get('held'), [(h.get('name'), h.get('outcome'), h.get('ended'),
                                                                   'settled_at' if isinstance(h.get('settled_at_unix_ms'), int) else 'no settled_at')
                                                                  for h in d.get('holds') or []]))
        elif ev and ev.startswith('hold'):
            facts.append('%s %s' % (ev, {k: d.get(k) for k in ('name', 'reason', 'from_plane', 'ended') if k in d}))
    if not applied:
        return None, facts
    missed = []
    for name, held in applied:
        h = None
        if summary is not None:
            for x in summary.get('holds') or []:
                if x.get('name') == name:
                    h = x
                    break
        ok = held and name in settled and (h is None or (h.get('outcome') == 'held' and h.get('ended') != 'watchdog'
                                                       and isinstance(h.get('settled_at_unix_ms'), int)))
        if not ok:
            missed.append(name)
    if not missed and summary is not None and summary.get('held') is False:
        missed = [n for n, _ in applied]
    if not missed:
        return None, facts
    names = missed[0] if len(missed) == 1 else '%s and %s' % (', '.join(missed[:-1]), missed[-1])
    was, is_, it = ('was', 'is', 'it') if len(missed) == 1 else ('were', 'are', 'them')
    return ('%s %s not held and settled for this capture and %s the likely cause: re-shoot with %s held and settled.'
            % (names, was, is_, it)), facts


out = []
for root in map(pathlib.Path, sys.argv[2:]):
    for ev in sorted(root.glob('*/events.jsonl')):
        text = ev.read_text(encoding='utf-8', errors='replace')
        s, facts = sentence(text)
        if not facts:
            continue
        out.append(dict(capture=str(ev.parent), sentence=s, facts=facts))
pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
for x in out:
    print('%s | %s | %s' % (pathlib.Path(x['capture']).name, 'SENTENCE' if x['sentence'] else 'nothing',
                            '; '.join(x['facts'])[:260]))
