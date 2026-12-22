"""qf-lightwarn, review round: the checker of this head on real files, and its journal between builds (rule 56).

    python -I round2.py <strehl.exe> <red-0.85 copy> <work dir> <night 11 capture> <its journal by 222f5b67b>

Under the lock (run-lw.py's acquire). Scratch caches and LOCALAPPDATA; the captures' listings are compared before and
after. 1. This head's checker on the review's copy whose red falls to 0.85 at plane 44. 2. Candidates 22 and 23
resume that journal; this head resumes theirs; each whole and cut half way. 3. This head's checker on the whole night 11
capture: the `light` field of every line against the one 222f5b67b wrote. Writes <work>/round2.txt.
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

NEW, RED, WORK, N11, N11_OLD = (pathlib.Path(a).resolve() for a in sys.argv[1:6])
OLD = {k: pathlib.Path(r'C:\strehl-scratch\impl\integration') / k / 'package' / 'strehl-cli.exe' for k in ('c22b', 'c23')}
CUT = 43
OUT = []


def say(x):
    OUT.append(x)
    print(x, flush=True)


def lines(cache):
    f = list((cache / 'follow').glob('*.jsonl'))
    return f[0], [json.loads(x) for x in f[0].read_text(encoding='utf-8').splitlines() if x.strip()]


def follow(exe, run, cache, tag, seed=None, cut=None):
    if seed:
        src, ls = lines(seed)
        (cache / 'follow').mkdir(parents=True)
        (cache / 'follow' / src.name).write_text(
            ''.join(json.dumps(v) + '\n' for v in ls if cut is None or v.get('plane', 0) <= cut), encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update(LOCALAPPDATA=str(WORK / 'local'), STREHL_CACHE_DIR=str(cache))
    log = WORK / (tag + '.log')
    with open(log, 'w', encoding='utf-8', errors='replace') as f:
        rc = subprocess.run([str(exe), 'follow', str(run), '--interval-ms', '200', '--idle-timeout-s', '120'], env=env,
                            stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=600,
                            creationflags=0x00004000).returncode
    ls = lines(cache)[1]
    say('%-34s exit %d, %d lines, %d with the light' % (tag, rc, len(ls), sum('light' in v for v in ls)))
    for x in log.read_text(encoding='utf-8').splitlines():
        if x.startswith('light  ') and 'report only' not in x:
            say('    ' + x)


def main():
    R.refuse_owner_area(WORK)
    WORK.mkdir(parents=True)
    (WORK / 'local').mkdir()
    before = {r: R.listing(r) for r in (RED, N11)}
    say('strehl.exe sha256 ' + R.sha(NEW))
    ticket = R.acquire('round2')
    try:
        follow(NEW, RED, WORK / 'new', 'new')
        for k, exe in OLD.items():
            follow(exe, RED, WORK / k, k)
            for cut in (None, CUT):
                c = '' if cut is None else '-cut'
                follow(exe, RED, WORK / (k + '-on-new' + c), k + '-on-new' + c, WORK / 'new', cut)
                follow(NEW, RED, WORK / ('new-on-' + k + c), 'new-on-' + k + c, WORK / k, cut)
        follow(NEW, N11, WORK / 'n11', 'n11')
    finally:
        R.release(ticket)
    a = {(v['plane'], v['group_id']): v['light'] for v in lines(WORK / 'n11')[1] if 'light' in v}
    b = {(v['plane'], v['group_id']): v['light'] for v in
         (json.loads(x) for x in N11_OLD.read_text(encoding='utf-8').splitlines()) if 'light' in v}
    say('night 11, the light field: %d lines here, %d by 222f5b67b, equal: %s' % (len(a), len(b), a == b))
    say('captures unchanged: %s' % all(R.listing(r) == v for r, v in before.items()))
    (WORK / 'round2.txt').write_text('\n'.join(OUT) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
