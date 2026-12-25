"""compile.py <window folder> <patches folder> <program> : what a new shader text costs, and what the caches save.
Three texts never seen before: each run twice, then once more with Strehl's own cache file taken away (what is
quick then is the driver's own cache). Seconds before the fold begins, mostly the compile."""
import json, pathlib, sys, time
import measure
window, patches = map(pathlib.Path, sys.argv[1:3]); cache = measure.G / 'cache-fold'
ticket = measure.acquire('compile'); log = pathlib.Path(__file__).parent / 'numbers' / 'compile.jsonl'
stamp = int(time.time()) % 1000
try:
    for i in range(3):
        text = (patches / 'near.wgsl').read_text().replace('> 4.0;', f'> 4.{i + 1}{stamp:03d};')
        patch = measure.G / 'temp' / f'new{i}.wgsl'; patch.write_text(text)
        for step in ('first', 'second', 'cache file gone'):
            files = lambda: {f: f.stat().st_mtime for f in cache.rglob('*') if f.is_file()}
            if step == 'cache file gone':
                for f in made: f.unlink()
            before = files()
            r = measure.fold(sys.argv[3], window, ['--as-filled', '--patch', str(patch)], measure.G / 'out' / 'compile')
            if step == 'first': made = [f for f in files() if f not in before]
            row = dict(text=i, step=step, before_fold=round(r['seconds_in_all'] - r['fold_card'], 2), wall=r['wall'], load=r['load'], light=r['light'], cache_files=[f.name[-20:] for f in made])
            print(json.dumps(row), flush=True)
            with open(log, 'a', newline='\n') as f: f.write(json.dumps(row) + '\n')
finally:
    measure.release(ticket)
