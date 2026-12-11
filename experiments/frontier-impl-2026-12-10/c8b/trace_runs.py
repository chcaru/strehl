"""Lane c8b: the stillness trace (capture item C8 step 7) on the furnace series and on real records.

  python trace_runs.py <strehl.exe> <scratch dir> <out dir>

1. memberstack_record.py turns the round's 1 s (stillE) and 3.2 s (stillD) repeat series through a
   furnace start into version-1 records in <scratch>; the trace runs on each whole series (must name
   the furnace-running span) and on its furnace-off groups alone (the failing input: must name
   nothing). stillE is the acceptance control of the specification; the window rule was chosen after
   looking at it, so stillD is the held-out series.
2. The trace on real render records (read only, wherever they are when this runs): lane p4a's version-1
   record of the night's 2 s product stack and lane p4b's version-2 records.
Times are printed at UTC-8 (the rig's local time on 2026-12-10) so the lines do not depend on the
machine running this. Every command's exit code goes to <out>/trace-commands.txt; each trace's lines
and its less-still spans to <out>/trace-<name>.txt, and the furnace series' full traces to
<out>/trace-<name>.json.
"""
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
REAL = {
    'p4a-product-v1': 'C:/strehl-scratch/impl/wt/p4a/experiments/frontier-impl-2026-12-10/p4a/results/product-default.four-shot-groups.json',
    'p4b-D-off-v2': 'C:/strehl-scratch/impl/p4b/out/D-off/result.four-shot-groups.json',
    'p4b-prod-off-v2': 'C:/strehl-scratch/impl/p4b/out/prod-off/result.four-shot-groups.json',
    'p4b-dense92655-off-v2': 'C:/strehl-scratch/impl/p4b/out/dense1796900092655-off/result.four-shot-groups.json',
}


def main():
    exe, scratch, out = sys.argv[1], pathlib.Path(sys.argv[2]).resolve(), pathlib.Path(sys.argv[3]).resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    log = []
    for name in ('stillE', 'stillD'):
        p = subprocess.run([sys.executable, str(HERE / 'memberstack_record.py'), name, str(scratch)],
                           capture_output=True, text=True)
        log.append('exit %d: python memberstack_record.py %s <scratch>' % (p.returncode, name))
        log.extend('  ' + l for l in p.stdout.splitlines())
        assert p.returncode == 0, p.stderr
    jobs = [(n + s, scratch / ('%s-record%s.json' % (n, s)), True) for n in ('stillE', 'stillD') for s in ('', '-off')]
    jobs += [(k, pathlib.Path(v), False) for k, v in REAL.items()]
    for name, rec, keep in jobs:
        if not rec.exists():
            log.append('missing: %s (%s)' % (name, rec))
            continue
        js = scratch / ('trace-%s.json' % name)
        args = ['stillness', 'trace', str(rec), '--utc-offset-minutes', '-480', '--json', str(js)]
        p = subprocess.run([exe] + args, capture_output=True, text=True)
        log.append('exit %d: strehl %s' % (p.returncode, ' '.join(args).replace(str(scratch), '<scratch>')))
        assert p.returncode == 0, p.stderr
        t = json.loads(js.read_text(encoding='utf-8'))
        scored = [g for g in t['groups'] if g['score'] is not None]
        txt = ['# %s: %s' % (name, str(rec).replace(str(scratch), '<scratch>')),
               'record version %d, %d groups, %d measured; baseline %s, spread %s, single-group limit %s' % (
                   t['record_version'], len(t['groups']), len(scored),
                   *('%.3f' % v if v is not None else '-' for v in (t['baseline'], t['spread'], t['limit'])))]
        txt += ['line: ' + l for l in t['lines']]
        txt += ['span: planes %d-%d, %d groups, rms %.3f' % (s['first_plane'], s['last_plane'], s['groups'], s['score_rms'])
                for s in t['less_still']]
        txt.append('scores: ' + ' '.join('%s%s' % ('-' if g['score'] is None else '%.2f' % g['score'], '*' if g['less_still'] else '')
                                          for g in t['groups']))
        (out / ('trace-%s.txt' % name)).write_text('\n'.join(txt) + '\n', encoding='utf-8')
        if keep:
            (out / ('trace-%s.json' % name)).write_text(js.read_text(encoding='utf-8'), encoding='utf-8')
        print('\n'.join(txt), flush=True)
    (out / 'trace-commands.txt').write_text('\n'.join(log) + '\n', encoding='utf-8')
    print('\n'.join(log))


if __name__ == '__main__':
    main()
