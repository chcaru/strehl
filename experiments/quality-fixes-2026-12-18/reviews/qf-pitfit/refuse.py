"""The refusals, each with the program as built. Nothing here can fold: the stack commands get an empty folder of mine."""
import subprocess, pathlib, os, json
H = pathlib.Path('G:/strehl-work/qf-review-pitfit'); X = 'G:/strehl-work/qf-pitfit/bin/strehl-p3.exe'; R = 'STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast'; P = 'STREHL_PYRAMID_PITS=two-reads'; at = H / 'store/scarab'; by = ['--filled-by', json.load(open(at / 'window.json'))['build']]
base = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | {k: str(H / v) for k, v in (('LOCALAPPDATA', 'local'), ('TEMP', 'tmp'), ('TMP', 'tmp'), ('STREHL_CACHE_DIR', 'cache'))}
def go(name, args, env={}):
    r = subprocess.run([X, *map(str, args)], env=base | env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=100); said = [l for l in (r.stderr + r.stdout).splitlines() if l.strip() and 'FOR A LOOK' not in l and 'switches dropped' not in l]
    print('%-46s exit %d | %s' % (name, r.returncode, ' / '.join(said)[:330]), flush=True)
def win(name, sets, more=(), on='processor'): go(name, ['window', at, *(['--on', on] if on else []), '--out', H / 'ref/x', *by, *[q for s in sets for q in ('--set', s)], *more])
e = dict([P.split('=')]); er = e | dict([R.split('=')])
win('card', [R, P], on='card'); win('no --on', [R, P], on=None); win('both', [R, P], on='both'); win('no haze rule', [P]); win('haze relative', [R.replace('-contrast', ''), P]); win('without haze', [R, P], ['--without', 'haze']); win('haze finest 1', [R, P, 'STREHL_PYRAMID_COARSE_EVIDENCE_FINEST=1']); win('haze contrast other', [R, P, 'STREHL_PYRAMID_COARSE_EVIDENCE_CONTRAST=0.03,0.06'])
for s in ('gate', 'clamp', 'lift', 'pooled', 'noise'): 
    if s not in ('pooled', 'noise'): win('without ' + s, [R, P], ['--without', s])
win('winner', [R, P], ['--winner']); win('typo', [R, 'STREHL_PYRAMID_PITS=two']); win('empty', [R, 'STREHL_PYRAMID_PITS=']); win('capitals', [R, 'STREHL_PYRAMID_PITS=Two-Reads']); win('recipe word as a set', [R, 'pits=two-reads']); win('check without the switch', [R], ['--pits-check', 'placebo']); win('card, check', [R, P], ['--pits-check', 'sums-64'], on='card')
win('mean coarse 1', [R, P, 'STREHL_PYRAMID_MEAN_COARSE=1'])
E2 = H / 'empty'; o = ['--out', H / 'ref/m.tiff']
go('stack, env', ['stack', E2, *o], er); go('stack, env, card fold off', ['stack', E2, *o], er | {'STREHL_GPU_FOLD': 'off'}); go('stack, blanks', ['stack', E2, *o], er | {'STREHL_PYRAMID_PITS': ' two-reads '}); go('stack, estimator', ['stack', E2, *o, '--merge', 'estimator'], er); go('stack --keep-window', ['stack', E2, *o, '--keep-window', '0,0,800,800'], er); go('stack, lower-case name', ['stack', E2, *o], {'strehl_pyramid_pits': 'two-reads'}); go('stack, off (control)', ['stack', E2, *o], {'STREHL_PYRAMID_PITS': 'off'})
go('follow, env', ['follow', E2], er); go('follow --help', ['follow', '--help'])
go('argmax-baseline, env', ['argmax-baseline', E2, '--out', H / 'ref/a.tiff'], er); go('typo, any command', ['probe', E2], {'STREHL_PYRAMID_PITS': 'x'})
