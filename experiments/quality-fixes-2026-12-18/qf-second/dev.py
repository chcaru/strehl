"""One master as shown: the bar's recipe, Strehl's own Develop.   python -B dev.py <master.tiff> <name>"""
from lib import *
def develop(m, name):
    from bench import render
    r = json.loads((OWN / 'bar/seen.json').read_text()); rec = TMP / 'recipe.json'; rec.write_text(json.dumps(r)); o = SEEN / f'{name}.tiff'
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_', 'BENCH_'))} | dict(STREHL_CACHE_DIR=str(ME / 'local/cache'), RAYON_NUM_THREADS='8')
    with render.held(f'develop {name}', need=14): p = subprocess.run([PROGRAM, 'develop', str(m), '--recipe', str(rec), '--seed-ground-key', '--without-side-files', '--out', str(o)], env=env, capture_output=True, text=True, creationflags=0x4000)
    print(name, 'exit', p.returncode, [l for l in (p.stdout + p.stderr).splitlines() if 'ground key' in l][:1], p.stderr[-300:] if p.returncode else '', flush=True); assert p.returncode == 0
if __name__ == '__main__': develop(*sys.argv[1:])
