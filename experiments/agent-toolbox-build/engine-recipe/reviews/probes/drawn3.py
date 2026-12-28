"""Third look: a small drawn stack, main e5c4661d1, dd47e97d3 and the older main, switch unset and given: python -B drawn3.py"""
import glob
B = 'G:/strehl-work/tb-review-engine-recipe/bin/'; NEWMAIN = glob.glob(B + 'strehl-main-e5c4661d1-*.exe')[0]; HEAD = glob.glob(B + 'strehl-dd47e97d3-*.exe')[0]
exec(open('G:/strehl-work/tb-review-engine-recipe/whole.py').read().split("with render.held('review whole drawn'")[0].replace("W = G/'whole'", "W = G/'drawn3'"))
rec = json.loads((pathlib.Path('G:/strehl-work/tb3-window/store3/0d51e8906c6fe35784abf9c0/finish.json')).read_text())
g = W/'given.json'; g.write_text(json.dumps(rec | {'key': None, 'files': render.identity(four), 'from': 'made for a test'}))
with render.held('review drawn3', need=14):
    for f in ('on', 'off'):
        go(f'oldmain-{f}', MAIN, fold=f); go(f'newmain-{f}', NEWMAIN, fold=f); go(f'head-{f}', HEAD, fold=f); go(f'head-given-{f}', HEAD, more={'STREHL_RESTORE_FROM': str(g)}, fold=f)
        go(f'one-newmain-{f}', NEWMAIN, stack=one, fold=f); go(f'one-head-{f}', HEAD, stack=one, fold=f)
