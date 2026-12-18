"""Candidate 19, part 2, the follow-up runs (under the same quiet flag): candidate 19 with its three switches on
against off on candidate 18's sweep and ladder cells, to show what switched off costs and what switched on adds.

  python -I extra19.py <out> --flag-is-mine [sweep] [ladder]

sweep: N on, N off, N off, N on (the stand-in's wide subject, headless; CPU per sweep position, peak memory).
ladder: N on, N off, N off, N on, N on, N off (the Depth step, registry8, 20 s of redraws; update, cost, interval).
Each run checks the quiet rule before and after, as smooth19.py; every run writes its summary; the cell's summary
says complete or why it stopped. The idle probe before and after the cell is written with it.
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('s19', os.path.join(HERE, 'smooth19.py'))
s19 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s19)
s18 = s19.s18
ORDERS = {'sweep': ['on', 'off', 'off', 'on'], 'ladder': ['on', 'off', 'off', 'on', 'on', 'off']}


def main():
    args = sys.argv[1:]
    out = os.path.abspath(args.pop(0))
    if '--flag-is-mine' in args:
        s19.FLAG_IS_MINE = True
        args.remove('--flag-is-mine')
    cells = args or ['sweep', 'ladder']
    for cell in cells:
        before = s18.idle()[0]
        summary = {'cell': cell, 'order': ORDERS[cell], 'runs': {}, 'complete': False}
        os.makedirs(os.path.join(out, cell), exist_ok=True)
        for n, variant in enumerate(ORDERS[cell]):
            why = s19.quiet_now()
            if why:
                summary['stopped'] = f'run {n} not started: {why}'
                break
            d = os.path.join(out, cell, f'{n:02d}-{variant}')
            log = os.path.join(out, f'{cell}-{n:02d}-{variant}.log')
            # Both runs are N; only the switches differ (smooth19's env_for, the three switches off).
            s18.env_for = (lambda base, switches_off=False, for_launcher=False, v=variant:
                           s19.env_for(base, switches_off=(v == 'off'), for_launcher=for_launcher))
            load_before = s18.idle()[0]
            if cell == 'sweep':
                peak = s18.Peak(s19.EXE['N'])
                try:
                    rc, res = s18.run_sweep('N', d, log)
                except Exception as e:  # noqa: BLE001
                    rc, res = 1, {'error': repr(e)[:400]}
                res['memory'] = peak.result()
            else:
                peak = s18.Peak(s19.EXE['N'])
                rc, res = s18.run_ladder('N', d, log)
                res = {'exit': rc, 'summary': res, 'memory': peak.result()}
            res['host_load'] = {'before': load_before, 'after': s18.idle()[0]}
            why = s19.quiet_now()
            print(cell, n, variant, json.dumps(res)[:500], flush=True)
            if why:
                if os.path.exists(d):
                    os.rename(d, d + '-discarded')
                summary['stopped'] = f'run {n} discarded: {why}'
                break
            summary['runs'][f'{n:02d}-{variant}'] = res
            s19.write(os.path.join(out, cell, 'summary.json'), summary)
        summary['complete'] = len(summary['runs']) == len(ORDERS[cell])
        summary['idle_probe'] = {'before': before, 'after': s18.idle()[0]}
        s19.write(os.path.join(out, cell, 'summary.json'), summary)
        print(cell, 'probe', json.dumps(summary['idle_probe']), flush=True)
    print('DONE', flush=True)


if __name__ == '__main__':
    main()
