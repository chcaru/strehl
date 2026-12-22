"""Develops and exports with candidate 23's command line, under the render lock (render.py's own acquire and release).

    python dev.py <batch file>          one job a line, # starts a comment

    fast   <tag> <master> <recipe> <out.avif> [KEY=VALUE ...]             HDR, Rec.2020, full size, speed 8: for measuring
    preset <tag> <master> <recipe> <Web|HDR> <out.avif> [KEY=VALUE ...]   the owner's export preset

Every job seeds the ground key as Develop does (`--seed-ground-key`; a recipe that already holds a backdrop keeps it) and
leaves the dots' and Relief's side files out on purpose. KEY=VALUE pairs go into the child's environment, which otherwise
holds no STREHL_ variable. The lock is given back after each job.
"""
import json
import os
import pathlib
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import render as R

W = pathlib.Path('C:/strehl-scratch/impl/qf-javanicafinish')
PRESETS = W / 'owner' / 'export-presets.json'


def job(kind, tag, master, recipe, *rest):
    preset, rest = (rest[0], rest[1:]) if kind == 'preset' else (None, rest)
    out, kv = pathlib.Path(rest[0]), dict(x.split('=', 1) for x in rest[1:])
    R.refuse_owner_area(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['LOCALAPPDATA'] = str(R.LOCAL)
    env.update(kv)
    cmd = [R.EXE, 'develop', master, '--recipe', recipe, '--seed-ground-key', '--without-side-files', '--out', str(out)]
    cmd += ['--export-presets', str(PRESETS), '--preset', preset] if preset else \
        ['--hdr', '--color-space', 'rec2020', '--quality', '100', '--speed', '8']
    if preset:      # the artist and copyright lines as the published files carry them, read by exiftool into scratch
        t = json.load(open(W / 'owner' / 'tags.json', encoding='utf-8'))[0]
        cmd += ['--artist', t['Artist'], '--copyright', t['Copyright']]
    log = W / 'work' / 'dev' / (tag + '.log')
    log.parent.mkdir(parents=True, exist_ok=True)
    t = R.acquire(tag, 12.0)
    try:
        rc, stopped, low, peak = R.run_watched(cmd, env, log)
    finally:
        R.release(t)
    key = [x.strip() for x in open(log, encoding='utf-8', errors='replace') if 'ground' in x.lower() and not x.startswith(('cmd', 'env'))]
    R.note('%s develop %s exit %d %s %s bytes sha256 %s recipe sha256 %s %s | %s' % (
        tag, preset or 'fast', rc, stopped, out.stat().st_size if out.exists() else None, R.sha(out) if out.exists() else None,
        R.sha(recipe)[:16], kv, ' | '.join(key)[:400]))
    return rc == 0 and not stopped


if __name__ == '__main__':
    for line in open(sys.argv[1], encoding='utf-8'):
        a = line.split('#', 1)[0].split()
        if a and not job(*a):
            sys.exit('job %s failed' % a[1])
