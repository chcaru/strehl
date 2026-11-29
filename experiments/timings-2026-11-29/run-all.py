"""Rule 51 timings of 2026-11-29 on an idle PC, one engine build, one arm at a time
(time-arm.py), in a fixed order: N11 `refused` (typical, triggers everywhere, nothing to
trigger), N3 guide alignment (first pass with a fresh map, later pass with it cached), P3b
highlight fusion on and off. GPU fold (`auto`) and CPU fold (`off`).

  python -I run-all.py ENGINE ROOT

ROOT gets runs/ and caches/ (one per stack and map name; the map name groups arms that share an alignment); arms.jsonl collects one line per arm.
"""
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
S26 = r'D:\StrehlCaptures\stack-1795713444768-14989'
S28 = r'D:\StrehlCaptures\stack-1795860804269-14989'
S29 = r'D:\StrehlCaptures\stack-1795947971615-23060'
N11 = 'STREHL_PIXEL_SHIFT_ASSEMBLY=refused'
N3 = 'STREHL_GUIDE_ALIGN=on'
NOFUSE = 'STREHL_HIGHLIGHT_FUSION=off'

# (label, stack, gpu, env, map name)
PLAN = [
    ('s29-warm-default', S29, 'auto', [], 'm29'),
    ('s29-gpu-off-1', S29, 'auto', [], 'm29'),
    ('s29-gpu-n11-1', S29, 'auto', [N11], 'm29'),
    ('s29-gpu-n11-2', S29, 'auto', [N11], 'm29'),
    ('s29-gpu-off-2', S29, 'auto', [], 'm29'),
    ('s29-cpu-off', S29, 'off', [], 'm29'),
    ('s29-cpu-n11', S29, 'off', [N11], 'm29'),
    ('s29-gpu-n3-first', S29, 'auto', [N3], 'g29'),
    ('s29-gpu-off-first', S29, 'auto', [], 'f29'),
    ('s29-gpu-n3-later', S29, 'auto', [N3], 'g29'),
    ('s29-cpu-n3-later', S29, 'off', [N3], 'g29'),
    ('s29-gpu-nofuse-1', S29, 'auto', [NOFUSE], 'm29'),
    ('s29-gpu-nofuse-2', S29, 'auto', [NOFUSE], 'm29'),
    ('s29-cpu-nofuse', S29, 'off', [NOFUSE], 'm29'),
    ('s28-warm-default', S28, 'auto', [], 'm28'),
    ('s28-gpu-off-1', S28, 'auto', [], 'm28'),
    ('s28-gpu-n11-1', S28, 'auto', [N11], 'm28'),
    ('s28-gpu-n11-2', S28, 'auto', [N11], 'm28'),
    ('s28-gpu-off-2', S28, 'auto', [], 'm28'),
    ('s28-cpu-off', S28, 'off', [], 'm28'),
    ('s28-cpu-n11', S28, 'off', [N11], 'm28'),
    ('s26-warm-default', S26, 'auto', [], 'm26'),
    ('s26-gpu-off', S26, 'auto', [], 'm26'),
    ('s26-gpu-n11', S26, 'auto', [N11], 'm26'),
    ('s26-cpu-off', S26, 'off', [], 'm26'),
    ('s26-cpu-n11', S26, 'off', [N11], 'm26'),
]


def main(engine, root):
    root = pathlib.Path(root)
    runs, caches = root / 'runs', root / 'caches'
    for d in (runs, caches):
        d.mkdir(parents=True, exist_ok=True)
    for i, (label, stack, gpu, env, mapname) in enumerate(PLAN):
        out = runs / f'{i:02d}-{label}'
        if out.exists():
            continue
        # One cache per stack and map name: arms sharing it reuse its alignment map.
        cache = caches / f'{pathlib.Path(stack).name}-{mapname}'
        cmd = [sys.executable, '-I', str(HERE / 'time-arm.py'), engine, stack, str(out), '--label', label,
               '--gpu', gpu, '--cache', str(cache)]
        for e in env:
            cmd += ['--env', e]
        r = subprocess.run(cmd)
        if r.returncode:
            print('FAILED', label, r.returncode, flush=True)


main(sys.argv[1], sys.argv[2])
