"""qf-review-pinned: which captures in the corpus have highlight groups, and their shortest rung's frames.

    python -I corpus.py <out.tsv> <root> [<root> ...]

Reads only each capture's events.jsonl. A capture's frames are numbered in raw-ready order (one event per
group, one frame per file it lists) (frame-000001 ... in
the order the host wrote them); each raw-ready event carries its tier and exposure. Prints per capture: frames,
tiers, the shutters by tier, and the frame numbers of the shortest highlight shutter (at most 24, spread).
"""
import json
import pathlib
import sys

out = open(sys.argv[1], 'w')
out.write('capture\tframes\tbase_shutters\thl_shutters\tshortest\tn_shortest\tsample_frames\n')
for root in sys.argv[2:]:
    for cap in sorted(pathlib.Path(root).glob('**/stack-*')):
        ev = cap / 'events.jsonl'
        if not ev.is_file():
            continue
        frames = sorted(cap.glob('frame-*.ARW*'))
        rr = []
        for line in open(ev, encoding='utf-8', errors='replace'):
            if '"raw-ready"' not in line:
                continue
            try:
                d = json.loads(line)['data']
            except Exception:
                continue
            files = (((d.get('response') or {}).get('camera_reply') or {}).get('files')) or [None]
            for _ in files:   # one event per group: one frame per file, in order
                rr.append((d.get('tier'), (d.get('exposure') or {}).get('shutter')))
        hl = [(i, s) for i, (t, s) in enumerate(rr, 1) if t == 'highlight' and s]
        base = sorted({s for t, s in rr if t == 'base' and s})
        if not hl:
            continue

        def secs(code):
            return (code >> 16) / (code & 0xffff) if code & 0xffff else float('inf')
        shortest = min({s for _, s in hl}, key=secs)
        idx = [i for i, s in hl if s == shortest]
        pick = idx[:: max(1, len(idx) // 24)][:24]
        out.write('%s\t%d\t%s\t%s\t%s\t%d\t%s\n' % (
            cap, len(frames), ','.join('%.4g' % secs(s) for s in base),
            ','.join('%.4g' % secs(s) for s in sorted({s for _, s in hl}, key=secs)), '%.4g' % secs(shortest),
            len(idx), ','.join(str(i) for i in pick)))
out.close()
print(open(sys.argv[1]).read())
