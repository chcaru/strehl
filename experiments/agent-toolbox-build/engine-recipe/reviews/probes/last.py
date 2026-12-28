"""Odds and ends on the drawn stack: python -B last.py"""
import re
src = open('G:/strehl-work/tb-review-engine-recipe/whole.py').read().split("with render.held('review whole drawn'")[0].replace("W = G/'whole'", "W = G/'last'")
exec(src)
import tomllib
h = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
rec = json.loads((pathlib.Path('G:/strehl-work/tb3-window/store3/0d51e8906c6fe35784abf9c0/finish.json')).read_text())
rec |= {'key': None, 'files': render.identity(four), 'from': 'made for a test'}
g = W/'given.json'; g.write_text(json.dumps(rec)); F = {'STREHL_RESTORE_FROM': str(g)}
with render.held('review last', need=14):
    o = W/'same'; go('s1', more=F, out=o); mine = o/'master.tiff.finish.json'; was = h(mine)
    go('s2 takes the file that lies beside its own master', more={'STREHL_RESTORE_FROM': str(mine)}, out=o)
    made = tomllib.loads((o/'master.tiff.made.toml').read_text('utf-8'))
    print('  made.toml says', made.get('restoration_sha256', '-')[:12], '| taken was', was[:12], '| there now', h(mine)[:12])
    # a whole render into a capture folder (a copy of the drawn stack)
    c = W/'cap'; shutil.copytree(four, c); before = sorted(p.name for p in c.iterdir())
    for exe, n in ((MAIN, 'main'), (MINE, 'mine')):
        r = subprocess.run([exe, 'stack', str(c), '--merge', 'pyramid', '--srgb', '--out', str(W/f'{n}.tiff'), '--linear-master', str(c/f'{n}-master.tiff')], env=base | R4 | F | {'STREHL_CACHE_DIR': str(W/'cache'), 'LOCALAPPDATA': str(W/'cache')}, capture_output=True, text=True, encoding='utf-8', errors='replace')
        print(n, 'master into the capture folder: exit', r.returncode, sorted(set(p.name for p in c.iterdir()) - set(before)), ' '.join(r.stderr[r.stderr.find('Error'):].split())[:200] if r.returncode else '')
    # a recipe of format 1 in earnest
    f = W/'x.recipe.toml'; f.write_text('format = 1\n'); go('format 1, a real run', args=('--recipe', str(f)))
    # a window: filled by mine with a restoration; its finish.json edited as the refusal tells; and read by main's program
    st = W/'winstore'
    for n, e in (('fill', MINE),):
        go(n, e, more=F, args=('--keep-window', '0,0,1000,1000', '--window-store', str(st)))
    k = next(p for p in st.iterdir() if p.is_dir()); print('window record:', {x: str(v)[:80] for x, v in json.loads((k/'finish.json').read_text()).items() if x in ('files', 'from')}, 'in window.json the path stands:', str(g).replace('\\', '/') in (k/'window.json').read_text().replace('\\\\', '/'))
    def win(exe, name, *a):
        r = subprocess.run([exe, 'window', str(k), '--finish', '--as-filled', '--out', str(W/name), *a], env=base | {'STREHL_CACHE_DIR': str(W/'cache'), 'LOCALAPPDATA': str(W/'cache')}, capture_output=True, text=True, encoding='utf-8', errors='replace')
        t = [p for p in (W/name).glob('finished*.tif*')] if (W/name).exists() else []
        print(f'  window by {name}: exit {r.returncode}', [h(p)[:12] for p in t], ' '.join(r.stderr[r.stderr.find('Error'):].split())[:330] if r.returncode else '')
    win(MINE, 'w-mine'); win(MAIN, 'w-main')
    win(MAIN, 'w-main-look', '--filled-by', json.loads((k/'window.json').read_text())['build'])
    t = (k/'finish.json').read_text(); (k/'finish.json').write_text(t.replace(rec['files'], 'cd' * 32)); win(MINE, 'w-after-editing-files'); (k/'finish.json').write_text(t)
