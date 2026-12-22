"""Review, delta: how often a kept capture's queue was too full for the next group when it was due (the host's `buffer_full`).
python -I pending.py <run> [...]   RAWs taken minus RAWs saved on the PC (receipts, the PC's clock) at each `capture_intent`
(the host's clock); with 5 or more of the 8 places taken a four-shot group must wait. The clocks' offset is bounded by the first receipts."""
import json, pathlib, sys
for r in sys.argv[1:]:
    p = pathlib.Path(r)
    ev = [json.loads(l) for l in open(p / 'events.jsonl', encoding='utf-8')]
    rc = sorted(json.loads(l)['saved_unix_ms'] for l in open(p / 'transfer-receipts.jsonl', encoding='utf-8') if '"saved_unix_ms"' in l)
    taken, full, n, wait, t0 = 0, 0, 0, 0, None
    for e in ev:
        if e['event'] == 'capture_intent':
            held = taken - sum(1 for t in rc if t <= e['unix_ms'])
            n += 1
            if held + 4 > 8:
                full += 1
                need = rc[taken - 5] if taken >= 5 else 0
                wait += max(0, need - e['unix_ms'])
        elif e['event'] == 'capture_buffered':
            taken += 4
    print(f'{p.name:<34} {n} groups, {full} had to wait for the queue ({100*full/max(n,1):.0f} %), {wait/max(full,1)/1000:.1f} s each')
