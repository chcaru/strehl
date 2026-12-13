"""Lane frame-blur, round 7: the three changes end to end through the built engine.

  python r7_e2e.py <strehl.exe> <scratch>

1. An unknown switch value: `strehl follow` on B7 with STREHL_FOLLOW_SMEAR=1: it must run every plane (exit 0), say
   the value once, and measure nothing.
2. The verdict kept and carried: `strehl follow` with the switch on, then `strehl stack` on the same capture with
   the same private engine cache (as the desktop's closing render shares its cache with its checker), for n2 (shaken)
   and n1 (still); and `strehl stack` on n2 with a fresh cache (no check record). The render log must carry the
   `moved` line for n2 with its checker's record, and none for n1 or without a record.
Renders run on the CPU (STREHL_GPU_FOLD=off, STREHL_RESTORE_DEVICE=off), so no GPU lock is taken; below-normal
priority; the desktop's default four-shot environment otherwise (as render.py). Capture listings compared before and
after. No timings.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

exe, scr = sys.argv[1], pathlib.Path(sys.argv[2])
C = 'C:/strehl-scratch/impl/rig/caps'
CAPS = {'B7': C + '/stack-1796952883206-8919', 'n1': C + '/night3/stack-1797077710177-12054',
        'n2': C + '/night3/stack-1797078314399-12054'}


def base_env(cache):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['STREHL_CACHE_DIR'] = str(cache)
    return env


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).iterdir())]


def follow(tag, cache, value):
    env = base_env(cache)
    if value is not None:
        env['STREHL_FOLLOW_SMEAR'] = value
    before = listing(CAPS[tag])
    p = subprocess.run([exe, 'follow', CAPS[tag], '--interval-ms', '50'], env=env, capture_output=True, text=True,
                       creationflags=0x00004000)
    j = re.search(r'^journal\s+:\s+(.+?) \(', p.stdout, re.M).group(1)
    lines = [json.loads(l) for l in open(j)]
    return p, lines, before == listing(CAPS[tag])


def stack(tag, cache, out):
    env = base_env(cache)
    env.update({'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'off', 'STREHL_RESTORE_DEVICE': 'off',
                'STREHL_TEMPORAL_ENERGY': 'off', 'STREHL_DEPTH_MAP': 'on', 'STREHL_ALIGN_TILES': 'infocus',
                'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key', 'STREHL_GROUND_REGION': 'robust',
                'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
                'STREHL_RESTORE_GLINTS': 'carry'})
    out.mkdir(parents=True, exist_ok=True)
    before = listing(CAPS[tag])
    p = subprocess.run([exe, 'stack', CAPS[tag], '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff')],
                       env=env, capture_output=True, text=True, creationflags=0x00004000)
    (out / 'log.txt').write_text(p.stdout + p.stderr, encoding='utf-8')
    moved = [l for l in (p.stdout + p.stderr).splitlines() if l.startswith('moved')]
    shutil.rmtree(out, ignore_errors=True)
    return p.returncode, moved, before == listing(CAPS[tag])


results = {}
# 1
cache = scr / 'c-b7'
cache.mkdir(parents=True, exist_ok=True)
p, lines, same = follow('B7', cache, '1')
said = [l for l in p.stdout.splitlines() if l.startswith('moved')]
results['invalid'] = dict(exit=p.returncode, planes=len(lines), smear_fields=sum('smear' in l for l in lines),
                          said=said, capture_unchanged=same)
print('1. STREHL_FOLLOW_SMEAR=1 on B7:', json.dumps(results['invalid']), flush=True)
shutil.rmtree(cache)
# 2
for tag in ('n2', 'n1'):
    cache = scr / ('c-' + tag)
    cache.mkdir(parents=True, exist_ok=True)
    p, lines, same = follow(tag, cache, 'on')
    rec = [l for l in lines if 'stack_smear' in l]
    rc, moved, same2 = stack(tag, cache, scr / ('r-' + tag))
    results[tag] = dict(follow_exit=p.returncode, record=rec[-1] if rec else None, stack_exit=rc, render_moved=moved,
                        capture_unchanged=same and same2)
    print('2. %s:' % tag, json.dumps(results[tag]), flush=True)
    shutil.rmtree(cache)
cache = scr / 'c-n2-fresh'
cache.mkdir(parents=True, exist_ok=True)
rc, moved, same = stack('n2', cache, scr / 'r-n2-fresh')
results['n2_fresh_cache'] = dict(stack_exit=rc, render_moved=moved, capture_unchanged=same)
print('2. n2 with a fresh cache (no check record):', json.dumps(results['n2_fresh_cache']), flush=True)
shutil.rmtree(cache)
(scr / 'e2e.json').write_text(json.dumps(results, indent=1))
