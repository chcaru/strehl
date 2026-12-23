"""Question 6: where the one late frame comes from, read from traces.   python late.py [folder] """
import json
import pathlib
import sys

S = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'C:/strehl-scratch/impl/qf-plate/proof/smooth')
for d in sorted(p for p in S.iterdir() if (p / 'trace.json').exists()):
    t = json.loads((d / 'trace.json').read_text())
    r = t['records']
    t0 = t['started_ms']
    out = []
    for a, b in zip(r, r[1:]):
        gap = b['begin_ms'] - a['begin_ms']
        if gap > 28 and b['phase'] is not None and b['phase'] >= 0 and b['input_ms'] and b['gpu_done_ms'] and b['gpu_done_ms'] - b['input_ms'] > 28:
            out.append('at %.2f s gap %.1f; frame before: poll %.2f, update %.1f, paint-submit %.1f, gpu %.1f, textures %s bytes %s; this: textures %s bytes %s events %s' % (
                (b['begin_ms'] - t0) / 1000, gap, a['poll_ms'], a['update_end_ms'] - a['begin_ms'], a['submitted_ms'] - a['paint_start_ms'],
                a['gpu_done_ms'] - a['submitted_ms'], a['textures'], a['texture_bytes'], b['textures'], b['texture_bytes'], b['events']))
    print(d.name, 'start', round(t0), *(out or ['none late']), sep='\n   ')
    # every upload over 1 MB, and any frame with long poll
    for x in r:
        if (x['texture_bytes'] or 0) > 2e5 or (x['poll_ms'] or 0) > 1.5:
            print('      load at %.2f s: poll %.2f bytes %d' % ((x['begin_ms'] - t0) / 1000, x['poll_ms'], x['texture_bytes']))

