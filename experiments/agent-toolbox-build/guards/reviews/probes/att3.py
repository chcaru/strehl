"""With the engine, on the made stack: do options and switches that the bench lets by write over a file? Needs a card slot."""
import os, sys, pathlib, json, contextlib, io
R = pathlib.Path('G:/strehl-work/tb-review-guards'); X = R/'tmp'/f'att3-{os.getpid()}'
for d in ('home','locks/queue','made capture'): (X/d).mkdir(parents=True)
os.environ.update(BENCH_HOME=str(X/'home'), BENCH_LOCKS=str(X/'locks'), BENCH_STORE=str(X/'store')); (X/'store').mkdir()
sys.path.insert(0, str(R/'tree/scripts'))
import bench
from bench import render, closed
render.available = lambda: 64
stack = pathlib.Path(str(bench.made_stack().folder if hasattr(bench.made_stack(),'folder') else bench.made_stack()))
print('stack', stack.name)
def tell(name, f, victim):
    try: r = f(); s = f"went on, exit {r.get('exit') if isinstance(r, dict) else r}"
    except BaseException as e: s = f'refused: {type(e).__name__}: {str(e)[:400]}'
    b = victim.read_bytes(); print(f'- {name}: {s}\n    the shot now: {len(b)} bytes, {b[:24]!r}', flush=True)
for word in ('--index-map', '--confidence-map', '--n-eff-map'):
    victim = X/'made capture'/f'shot{word}.ARW'; victim.write_bytes(b'a shot nobody can take again')
    rec = X/f'r{word}.recipe.toml'; rec.write_text('format = 0\n[engine]\narguments = ' + json.dumps(['--merge','pyramid','--srgb', word, str(victim)]) + '\n')
    tell('a recipe with ' + word, lambda: render.fold(stack, recipe=rec), victim)
    for log in (X/'home').rglob('render.log'): last = log
    print('    log:', last.read_text(errors='replace')[-300:].replace('\n', ' | ')) if (X/'home/renders').exists() else None
victim = X/'by-switch.bin'; victim.write_bytes(b'a file of a person')
tell('a switch the bench refuses (the engine alone, not the bench)', lambda: bench._run([os.environ['BENCH_PROGRAM'],'stack',stack,'--merge','pyramid','--srgb','--out',X/'p.tiff'],
     bench._environment(X, bench.RENDER | {'STREHL_CONFIDENCE_MAP': str(victim)}), X/'log.txt')[-0:][:0] or 'ok', victim)
