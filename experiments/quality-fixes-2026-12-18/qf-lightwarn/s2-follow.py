"""qf-lightwarn: this lane's checker on each one-plane capture of the second rig session, read only.

    python -I s2-follow.py <s2 caps folder> <work dir>
    python -I s2-follow.py - <work dir> <capture> [<capture> ...]     (the same on named captures)

Each capture is one four-shot group: there is no neighbouring plane, so only the gate's gains inside the group
can say the light changed. Under the lock (run-lw.py's acquire), `strehl follow` of this lane's build runs on each
capture with its own STREHL_CACHE_DIR and LOCALAPPDATA in <work>; its `light` lines and the journal line's gains
are kept in <work>/s2.json. The captures' listings are compared before and after.
"""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location('R', HERE / 'run-lw.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
CLI = pathlib.Path(R.BUILDS['lw'])


def main():
    work = pathlib.Path(sys.argv[2]).resolve()
    if sys.argv[1] == '-':
        caps = [pathlib.Path(a) for a in sys.argv[3:]]
    else:
        caps = sorted(p for p in pathlib.Path(sys.argv[1]).iterdir() if (p / 'events.jsonl').is_file())
    R.refuse_owner_area(work)
    work.mkdir(parents=True)
    out = {'cli_sha256': R.sha(CLI), 'captures': []}
    ticket = R.acquire('s2-follow')
    try:
        for cap in caps:
            before = R.listing(cap)
            cache = work / ('cache-' + cap.name)
            env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
            env.update({'STREHL_CACHE_DIR': str(cache), 'LOCALAPPDATA': str(work / 'local')})
            log = work / (cap.name + '.log')
            with open(log, 'w', encoding='utf-8', errors='replace') as f:
                p = subprocess.run([str(CLI), 'follow', str(cap), '--interval-ms', '200', '--idle-timeout-s', '60'],
                                   env=env, stdout=f, stderr=subprocess.STDOUT, timeout=600)
            text = log.read_text(encoding='utf-8', errors='replace').splitlines()
            js = sorted((cache / 'follow').glob('*.jsonl'))
            lines = [json.loads(x) for x in js[0].read_text(encoding='utf-8').splitlines()] if js else []
            rec = {'capture': cap.name, 'exit': p.returncode, 'input_unchanged': before == R.listing(cap),
                   'light': [x for x in text if x.startswith('light ')][-1:],
                   'gains': [v.get('gains') for v in lines], 'light_seconds': [v.get('light_seconds') for v in lines]}
            out['captures'].append(rec)
            print(json.dumps(rec), flush=True)
    finally:
        R.release(ticket)
    (work / 's2.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
