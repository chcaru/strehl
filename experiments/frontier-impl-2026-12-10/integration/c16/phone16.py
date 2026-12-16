"""Candidate 16, check 6 (the phone page at more widths): the demo host (c16 bins) with Fan `on: desktop`,
settle 60 s, held by the c16 desktop-agent example in a scratch folder; one stack of 3 planes; while the hold
is kept, headless Edge (its own scratch profile) renders the host's page at each width; then the agent's
hold is released through the host (Release now) and every process is stopped.

  python -I phone16.py --bin <c16 bins> --out <scratch> --pngs <folder> [width ...]
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
X = os.path.abspath(os.path.join(HERE, '..', '..'))
spec = importlib.util.spec_from_file_location('r2', os.path.join(X, 'session-hold', 'e2e-round2.py'))
r2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r2)
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bin', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--pngs', required=True)
    a.add_argument('widths', nargs='*', type=int)
    args = a.parse_args()
    bins, out, pngs = (os.path.abspath(x) for x in (args.bin, args.out, args.pngs))
    widths = args.widths or [390, 800]
    os.makedirs(pngs, exist_ok=True)
    h, folder, st, agent = r2.desktop_host(bins, out, 'phone', 60)
    r = dict(widths={})
    try:
        s, e1 = r2.stack(h, lambda: h.plan_and_start(planes=3), 180)
        r['kept'] = bool(r2.named(e1, 'hold_kept')) and r2.read(st) == 'held'
        for w in widths:
            prof = os.path.join(out, f'edge-{w}')
            png = os.path.join(pngs, f'phone-kept-{w}.png')
            p = subprocess.run([EDGE, '--headless=new', '--disable-gpu', '--no-first-run',
                                '--no-default-browser-check', f'--user-data-dir={prof}', f'--window-size={w},1800',
                                '--virtual-time-budget=8000', '--hide-scrollbars', f'--screenshot={png}',
                                h.url() + '/#key=' + h.key], capture_output=True, text=True, timeout=120)
            r['widths'][w] = dict(exit=p.returncode, png=png if os.path.exists(png) else None)
            shutil.rmtree(prof, ignore_errors=True)
        r['still_kept'] = (r2.row(h, 'Fan') or {}).get('state') == 'held'
        h.command({'op': 'hold_release_now', 'name': 'Fan'})
        r['released'] = r2.wait(lambda: r2.read(st) == 'released', 30)
        r['passed'] = r['kept'] and r['released'] and all(v['png'] for v in r['widths'].values())
    except Exception as ex:
        r['passed'] = False
        r['error'] = repr(ex)
    finally:
        r2.stop_all(agent, folder, h)
    print(json.dumps(r), flush=True)
    sys.exit(0 if r['passed'] else 1)


if __name__ == '__main__':
    main()
