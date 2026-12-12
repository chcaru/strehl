"""Review of lane restore-gear, beetle pass: what the RAW measures (frames.py) and the capture records say.

  python beetle_frames.py <frames.jsonl> <caps folder> > beetle-frames.txt

1. Timeline per stack from `events.jsonl`: camera power age, hold applied / settled / released, first and last
   group, the shutter, focus readback against request, retakes.
2. Per stack, per tile: the peak of `s_mid` over planes (best focus; first member of each group, retakes
   excluded) and the plane where it peaks. Medians over tiles, and the same stacks against each other tile by tile
   (n2 / n4, n1 / n3, ...).
3. Per plane: the median over tiles of s_mid in that plane, over the same tile's peak in the stack (a focus sweep
   profile), and its time since the hold settled; the direction ratio; drift of the first member against the
   stack's first frame and the four members' spread inside each group.
"""
import collections
import json
import pathlib
import sys

import numpy as np

NAMES = {'stack-1797077710177-12054': 'n1 1 s', 'stack-1797078314399-12054': 'n2 3.2 s',
         'stack-1797078967033-12054': 'n3 1 s', 'stack-1797079348439-12054': 'n4 3.2 s'}


def timeline(folder):
    ev = [json.loads(l) for l in (folder / 'events.jsonl').read_text().splitlines()]
    t = {e['event']: e for e in ev}
    t0 = ev[0]['unix_ms']
    hold = next(e for e in ev if e['event'] == 'hold_applied')
    settled = next(e for e in ev if e['event'] == 'holds_settled')
    rel = next(e for e in ev if e['event'] == 'hold_released')
    cap = [e for e in ev if e['event'] == 'capture_buffered']
    foc = [e for e in ev if e['event'] == 'focus_complete']
    off = [e['data']['response']['readback'] - e['data']['response']['requested'] for e in foc]
    sh = cap[0]['data']['exposure']['shutter']
    power = next(e for e in ev if e['event'] == 'camera_power')['data']
    rt = [e['data'] for e in ev if e['event'] == 'retake_intent']

    def hm(ms):
        import time
        return time.strftime('%H:%M:%S', time.localtime(ms / 1000))
    print('%-9s created %s; camera on %s s; hold %s, settled %s (+%.0f s), first group %s, last %s, released %s; '
          'shutter code %s; focus readback - request: %s; retakes %s' % (
              NAMES[folder.name], hm(t0), power.get('on_for_s'), hm(hold['data']['held_at_unix_ms']),
              hm(settled['unix_ms']), (settled['unix_ms'] - hold['data']['held_at_unix_ms']) / 1000,
              hm(cap[0]['unix_ms']), hm(cap[-1]['unix_ms']), hm(rel['data']['released_at_unix_ms']), sh,
              sorted(set(off)), [(r['ordinal'], r['reason'][:60]) for r in rt]))
    return settled['unix_ms']


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    caps = pathlib.Path(sys.argv[2])
    print('== 1. timelines')
    settled = {s: timeline(caps / s) for s in NAMES}
    by = collections.defaultdict(list)
    for r in rows:
        by[r['stack']].append(r)
    print('\n== 2. best focus per tile (s_mid peak over planes, first members, retaken groups replaced)')
    peaks = {}
    for s, rs in by.items():
        # the last group of each ordinal (a retake replaces), first member
        last = {}
        for r in rs:
            if r['member'] == 1:
                last[r['ordinal']] = r
        planes = [last[k] for k in sorted(last)]
        M = np.array([p['s_mid'] for p in planes])  # planes x tiles
        H = np.array([p['s_hi'] for p in planes])
        peaks[s] = dict(mid=M.max(0), hi=H.max(0), arg=M.argmax(0), M=M, planes=planes)
        print('%-9s planes %d tiles %d: peak s_mid median %.4g, s_hi median %.4g; peak plane median %.1f '
              '[10-90 %% %.0f-%.0f]; tiles peaking at the first or last plane %.2f' % (
                  NAMES[s], M.shape[0], M.shape[1], np.median(M.max(0)), np.median(H.max(0)),
                  np.median(M.argmax(0)), *np.percentile(M.argmax(0), [10, 90]),
                  float(np.mean((M.argmax(0) == 0) | (M.argmax(0) == M.shape[0] - 1)))))
    ks = list(NAMES)
    print('   tile by tile, peak s_mid ratio (sqrt, amplitude) median [quartiles]; peak plane difference median')
    for a, b in ((ks[1], ks[3]), (ks[1], ks[0]), (ks[3], ks[2]), (ks[0], ks[2])):
        r = np.sqrt(peaks[a]['mid'] / peaks[b]['mid'])
        rh = np.sqrt(peaks[a]['hi'] / peaks[b]['hi'])
        print('   %s / %s: mid %.3f [%.3f, %.3f]; hi %.3f [%.3f, %.3f]; plane %+.1f' % (
            NAMES[a], NAMES[b], np.median(r), *np.percentile(r, [25, 75]), np.median(rh),
            *np.percentile(rh, [25, 75]), np.median(peaks[a]['arg'] - peaks[b]['arg'])))
    print('\n== 3. per plane (first members): sweep profile, time since settle, direction, drift, member spread')
    for s, rs in by.items():
        P = peaks[s]
        print('-- %s' % NAMES[s])
        groups = collections.defaultdict(list)
        for r in rs:
            groups[(r['ordinal'], r['group'])].append(r)
        for k, p in enumerate(P['planes']):
            prof = float(np.median(P['M'][k] / P['mid']))
            mem = groups[(p['ordinal'], p['group'])]
            spread = max(np.hypot(m['in_group'][0], m['in_group'][1]) for m in mem)
            d = [np.median(m['dir']) for m in mem]
            sm = [np.median(m['s_mid']) for m in mem]
            print('   plane %2d focus %s t+%4.0f s  profile %.3f  members s_mid %s  dir %s  drift %+.2f %+.2f  '
                  'in-group max %.2f' % (p['ordinal'], p['focus'], (p['t_ms'] - settled[s]) / 1000, prof,
                                         ' '.join('%.3g' % v for v in sm), ' '.join('%.2f' % v for v in d),
                                         p['drift'][0], p['drift'][1], spread))


if __name__ == '__main__':
    main()
