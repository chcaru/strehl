"""python run.py <batch>     lines: <out> <exe> <master> <recipe> <seed|-> <area file|-> <arguments...>   one hold of the lock"""
import os, pathlib, subprocess, sys, time
sys.dont_write_bytecode = True
from lock import held, avail
S = pathlib.Path('C:/strehl-scratch/impl/qf-keyarea')
EXE = {'t': S / 'trial-cli.exe', 't2': S / 'trial2-cli.exe', 'n': S / 'new-cli.exe', 'c26': 'C:/strehl-scratch/impl/qf-c26/package/c26/strehl-cli.exe', 'c24': 'C:/strehl-scratch/impl/qf-c24/package/c24/strehl-cli.exe'}
jobs = [x.split() for x in open(sys.argv[1]) if x.strip() and x[0] != '#']
with held(pathlib.Path(sys.argv[1]).stem):
    for out, exe, master, rec, seed, area, *rest in jobs:
        out = pathlib.Path('G:/strehl-work/qf-keyarea/out') / out
        if out.exists():
            print('have', out.name, flush=True); continue
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
        env.update(LOCALAPPDATA=str(S / 'local'))
        if area not in '-+': env['STREHL_KEYAREA_TRIAL'] = str(S / 'rec' / area)
        cmd = [str(EXE[exe]), 'develop', 'G:/strehl-work/qf-keyarea/in/%s.tiff' % master, '--recipe', str(S / 'rec' / rec), '--side-files' if area == '+' else '--without-side-files', '--out', str(out)]
        if seed == 'seed': cmd.append('--seed-ground-key')
        if rest[0] == 'preset': cmd += ['--export-presets', str(S / 'rec/export-presets.json'), '--preset', rest[1]]
        else: cmd += rest
        t = time.time()
        p = subprocess.run(cmd, env=env, capture_output=True, text=True, creationflags=0x4000)
        with open(S / 'log/runs.txt', 'a') as f: f.write('%s area=%s\n%s\n%s\n' % (' '.join(cmd), area, p.stderr, p.stdout))
        print(out.name, 'exit', p.returncode, '%.0f s' % (time.time() - t), 'free %.0f GB' % avail(), [l for l in p.stderr.splitlines() if 'ground' in l][-1:], '' if p.returncode == 0 else p.stderr[-400:], flush=True)
