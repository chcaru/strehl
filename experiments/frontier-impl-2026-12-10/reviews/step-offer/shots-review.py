"""Review of lane step-offer: offscreen screenshots of the Depth step through
scripts/strehl-control.py (never Computer Use), option on, fixtures
`plan+step-offer` and `plan+step-offer-used`, at three widths. Each shot has
its own scratch settings folder, catalog and LOCALAPPDATA; no camera host.

    python -I shots-review.py --exe EXE --out DIR

Prints one JSON line per shot with the line's words read from the same
build's `plan-view` is not possible offscreen, so only the PNG path and exit.
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
CTL = os.path.join(REPO, 'scripts', 'strehl-control.py')
QUIET = r'C:\strehl-scratch\impl\locks\quiet.flag'


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--exe', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--sizes', default='1680x1050,1440x940,1060x900')
    args = a.parse_args()
    for fixture in ('plan+step-offer', 'plan+step-offer-used'):
        for size in args.sizes.split(','):
            if os.path.exists(QUIET):
                raise SystemExit('quiet.flag present: start nothing')
            folder = os.path.join(os.path.abspath(args.out), fixture.replace('+', '-'), size)
            settings = os.path.join(folder, 'settings')
            local = os.path.join(folder, 'local')
            os.makedirs(settings, exist_ok=True)
            os.makedirs(local, exist_ok=True)
            cfg = os.path.join(settings, 'capture.json')
            with open(cfg, 'w') as f:
                json.dump({'controller': 'http://127.0.0.1:9', 'pairing_key': '5e17' * 12,
                           'receiver_config': os.path.join(settings, 'receiver.json')}, f)
            with open(os.path.join(settings, 'capture-step-offer.json'), 'w') as f:
                json.dump({'offer': True}, f)
            png = os.path.join(folder, 'shot.png')
            env = dict(os.environ, LOCALAPPDATA=local)
            for k in list(env):
                if k.startswith('STREHL_'):
                    del env[k]
            p = subprocess.run([sys.executable, '-I', CTL, '--exe', args.exe, '--timeout', '120',
                                'screenshot', '--route', 'capture', '--capture-settings', cfg,
                                '--capture-fixture', fixture, '--catalog',
                                os.path.join(folder, 'catalog.json'), '--png', png, '--size', size],
                               capture_output=True, text=True, env=env)
            print(json.dumps({'fixture': fixture, 'size': size, 'exit': p.returncode,
                              'png': png if os.path.exists(png) else None}), flush=True)


if __name__ == '__main__':
    main()
