"""Card against processor, somebody's own file, a master that was deleted: python -B last2.py"""
src = open('G:/strehl-work/tb-review-engine-recipe/whole2.py').read().split("with render.held('review whole drawn'")[0].replace("W = G/'whole'", "W = G/'last3'")
exec(src)
rec = json.loads((pathlib.Path('G:/strehl-work/tb3-window/store3/0d51e8906c6fe35784abf9c0/finish.json')).read_text())
rec |= {'key': None, 'files': render.identity(four), 'from': 'made for a test'}
g = W/'given.json'; g.write_text(json.dumps(rec)); F = {'STREHL_RESTORE_FROM': str(g)}
with render.held('review last2', need=14):
    for f in ('on', 'off'):
        go(f'main-{f}', MAIN, fold=f); go(f'mine-{f}', fold=f); go(f'given-{f}', more=F, fold=f)
        go(f'given-pits-{f}', more=F | {'STREHL_PYRAMID_PITS': 'two-reads'}, fold=f)
    o = W/'own'; o.mkdir(); (o/'master.tiff.finish.json').write_text('{"mine": 1}'); go('own-1 no master, a file of my own, unrestored', out=o); print('  mine stands:', (o/'master.tiff.finish.json').read_text()[:20])
    (o/'master.tiff').unlink(); (o/'photo.tiff').unlink(missing_ok=True); go('own-2 the same, restored', more=F, out=o); print('  mine stands:', (o/'master.tiff.finish.json').read_text()[:20].replace('\n', ' '))
    (o/'master.tiff').unlink(); (o/'photo.tiff').unlink(missing_ok=True); go('own-3 master deleted, then unrestored', out=o)
    import tomllib
    h = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
    q = W/'self'; go('self-1', more=F, out=q); mine = q/'master.tiff.finish.json'; was = h(mine)
    (q/'master.tiff').unlink(); (q/'photo.tiff').unlink(); go('self-2 master deleted, its own record named', more={'STREHL_RESTORE_FROM': str(mine)}, out=q)
    made = tomllib.loads((q/'master.tiff.made.toml').read_text('utf-8')); print('  taken', was[:12], '| made.toml says', made.get('restoration_sha256', '-')[:12], '| there now', h(mine)[:12])
