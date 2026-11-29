"""One timed render arm, shaped like the desktop's (jobs.rs render_command with default
settings and a retained master): `strehl stack SOURCE --merge pyramid --srgb --out ...
--linear-master ...`, every inherited STREHL_* removed, then STREHL_UI_PROGRESS=1,
STREHL_TEMPORAL_ENERGY=off, STREHL_FOLD_TRACE=1, the fold device, an isolated cache (alignment maps
included, as the desktop's), STREHL_PIXEL_SHIFT=remosaic for a four-shot capture, and the arm's own switches.

  python -I time-arm.py ENGINE SOURCE OUT_DIR --label L --gpu auto|off --cache DIR
         [--warpmap FILE] [--env KEY=VALUE ...] [--keep]

Prints one JSON line (and appends it to OUT_DIR/../arms.jsonl): wall time, the engine's
own stage lines (folded, total, fold trace), output hashes, and the host's load before and
during the run (other processes' share). The TIFFs are hashed and deleted unless --keep;
the log is kept. The capture is only read.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path

import psutil


def digest(path):
    if not path.exists():
        return None
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('engine', type=Path)
    p.add_argument('source', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('--label', required=True)
    p.add_argument('--gpu', choices=['auto', 'on', 'off'], required=True)
    p.add_argument('--cache', type=Path, required=True)
    p.add_argument('--warpmap', type=Path, help='an existing map to load (the desktop sets none)')
    p.add_argument('--env', action='append', default=[])
    p.add_argument('--keep', action='store_true')
    a = p.parse_args()
    source, out = a.source.resolve(), a.out.resolve()
    assert source.is_dir() and not out.is_relative_to(source)
    out.mkdir(parents=True, exist_ok=False)
    partial, master = out / 'result.partial.tiff', out / 'master.partial.tiff'
    command = [str(a.engine), 'stack', str(source), '--merge', 'pyramid', '--srgb', '--out', str(partial),
               '--linear-master', str(master)]
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith('STREHL_') and k.upper() != 'RAYON_NUM_THREADS'}
    env.update(STREHL_UI_PROGRESS='1', STREHL_GPU_FOLD=a.gpu, STREHL_TEMPORAL_ENERGY='off',
               STREHL_FOLD_TRACE='1', STREHL_CACHE_DIR=str(a.cache.resolve()))
    if a.warpmap:
        env['STREHL_WARPMAP'] = str(a.warpmap.resolve())
    if (source / 'manifest.json').exists() and json.loads((source / 'manifest.json').read_text()).get(
            'pixel_shift_shots', 1) == 4:
        env['STREHL_PIXEL_SHIFT'] = 'remosaic'
    env.update(item.split('=', 1) for item in a.env)
    map_existed = a.cache.exists() and any(a.cache.rglob('*'))
    psutil.cpu_percent(interval=None)
    load_before = psutil.cpu_percent(interval=2.0)
    log = out / 'render.log'
    samples = []
    started = time.perf_counter()
    with log.open('xb') as stream:
        child = subprocess.Popen(command, env=env, cwd=out, stdin=subprocess.DEVNULL, stdout=stream,
                                 stderr=subprocess.STDOUT)
        own = psutil.Process(child.pid)
        while child.poll() is None:
            try:
                total = psutil.cpu_percent(interval=1.0)
                mine = sum(c.cpu_percent(interval=None) for c in [own] + own.children(recursive=True))
                samples.append((total, mine / psutil.cpu_count()))
            except psutil.NoSuchProcess:
                break
        child.wait()
    wall = time.perf_counter() - started
    text = log.read_text(encoding='utf-8', errors='replace')
    assert child.returncode == 0, f'engine exited {child.returncode}: {log}'
    lines = [line for line in text.splitlines() if not line.startswith('STREHL_UI_PROGRESS')]
    stage = [line for line in lines if re.match(
        r'^(folded|total|gpu fold|fold trace|alignment|decod|highlight|collapse|write|guide|assembl|pixel)', line,
        re.I)]
    others = [max(0.0, t - m) for t, m in samples]
    record = dict(label=a.label, gpu=a.gpu, env=a.env, source=str(source), engine=str(a.engine),
                  engine_sha256=digest(a.engine)[:16], map_existed=map_existed, wall_s=round(wall, 2),
                  stage_lines=stage[:60], result_sha256=digest(partial), master_sha256=digest(master),
                  host_load_before_pct=load_before,
                  host_other_mean_pct=round(sum(others) / len(others), 1) if others else None,
                  host_other_max_pct=round(max(others), 1) if others else None,
                  unix=time.time(), out=str(out))
    if not a.keep:
        for f in out.glob('*.tiff'):
            f.unlink()
    print(json.dumps(record), flush=True)
    with (out.parent / 'arms.jsonl').open('a') as f:
        f.write(json.dumps(record) + '\n')


if __name__ == '__main__':
    main()
