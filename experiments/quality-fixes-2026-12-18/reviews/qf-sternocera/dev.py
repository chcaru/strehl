"""Develops with candidate 25's command line, under the render lock (render.py's own acquire and release).

    python dev.py <batch file>     one job a line: <tag> <master> <recipe> <kind> <out> [<kind> <out> ...]

Kinds: Web, HDR (the owner's export presets, a scratch copy); phone (2,000 px long edge, normal screen); tif (16-bit sRGB, full size, a
normal screen's rendering, for crops). All of a line's files are made in one hold of the lock. The ground key is seeded as Develop does
when it opens a photograph, unless the recipe says it was seeded.
"""
import json
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import render as R

S = pathlib.Path('C:/strehl-scratch/impl/qf-review-sternocera')
KIND = {'Web': ['--export-presets', 'C:/strehl-scratch/impl/qf-sternocera/stage-c/owner/export-presets.json', '--preset', 'Web'],
        'HDR': ['--export-presets', 'C:/strehl-scratch/impl/qf-sternocera/stage-c/owner/export-presets.json', '--preset', 'HDR'],
        'phone': ['--long-edge', '2000', '--sharpen-amount', '0.5', '--sharpen-radius', '0.8', '--sharpen-threshold', '0.016',
                  '--quality', '93'],
        'tif': ['--color-space', 'srgb']}


def job(tag, master, recipe, *rest):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update(LOCALAPPDATA=str(R.LOCAL), STREHL_CACHE_DIR=str(R.WORK / 'devcache'))
    (S / 'log').mkdir(exist_ok=True)
    (R.WORK / 'devcache').mkdir(parents=True, exist_ok=True)
    seeded = json.loads(pathlib.Path(recipe).read_text()).get('ground_key_seeded')
    t = R.acquire(tag, 12.0)
    try:
        for kind, out in zip(rest[::2], rest[1::2]):
            R.refuse_owner_area(out)
            pathlib.Path(out).unlink(missing_ok=True)
            cmd = [R.EXE, 'develop', master, '--recipe', recipe, '--without-side-files', *KIND[kind], '--out', out] + \
                ([] if seeded else ['--seed-ground-key'])
            t0 = time.time()
            rc, stopped, low, peak = R.run_watched(cmd, env, S / 'log' / ('%s-%s.log' % (tag, kind)))
            key = [x.strip() for x in open(S / 'log' / ('%s-%s.log' % (tag, kind)), encoding='utf-8', errors='replace')
                   if 'ground' in x.lower() and not x.startswith(('cmd', 'env'))]
            R.note('%s %s exit %d %s %.0f s peak %.1f GB %s sha256 %s | %s' % (
                tag, kind, rc, stopped, time.time() - t0, peak, out, R.sha(out)[:16] if rc == 0 else None, ' | '.join(key)[:300]))
            if rc or stopped:
                return False
    finally:
        R.release(t)
    return True


for line in open(sys.argv[1], encoding='utf-8'):
    a = line.split('#', 1)[0].split()
    if a and not job(*a):
        sys.exit('job %s failed' % a[0])
