"""My removals. takeout.py ROOT : eight of the author's twenty, then mine. Files are written only under ROOT, and put back."""
import pathlib, re, subprocess, sys
ROOT = pathlib.Path(sys.argv[1]).resolve(); assert ROOT.name == 'tb-review-env', ROOT
src = (ROOT / 'experiments/agent-toolbox-build/env/take-out.py').read_text(encoding='utf-8').split('\ndef ran')[0]
G = {'__file__': str(ROOT / 'experiments/agent-toolbox-build/env/take-out.py')}; exec(src, G)
SET, PINS, LIST, INIT, MAIN, HELP = (G[k] for k in ('SET', 'PINS', 'LIST', 'INIT', 'MAIN', 'HELP'))
ALL = ''
MINE = [
 ('the version left out of the line to type', ALL, PINS, "' '.join('%s==%s' % needs[n] for n in lacks)", "' '.join(needs[n][0] for n in lacks)"),
 ('the command line ends with 0', ALL, MAIN, 'sys.exit(str(why))', "print(why, file=sys.stderr); sys.exit(0)"),
 ('the line always says python, not the path of this one', ALL, PINS, "    found = shutil.which('python')\n", "    return 'python'\n"),
 ('a package name no longer opens the page', ALL, HELP, ' or any(words in (name.lower(), package.lower()) for part in lists for name, (package, _) in part.items())', ''),
 ('a seventh package moved among those that only some want', ALL, LIST, 'fonttools==4.61.1           # import fontTools\n\n# Only some other programs in scripts/ and some tests want these:\n', '\n# Only some other programs in scripts/ and some tests want these:\nfonttools==4.61.1           # import fontTools\n'),
 ('an f-string of 3.12 in the file that an old Python must read', ALL, INIT, "HERE_NOT", ''),
 ('the list pinned to another version than the one here', ALL, LIST, 'numpy==2.4.4 ', 'numpy==2.3.0 '),
 ('the Python to start for an old one: wrong number', ALL, PINS, "'py -%d.%d'", "'py -2.7 %d.%d'"),
]
def ran(test):
    d = subprocess.run([sys.executable, '-B', str(ROOT / SET), *([test] if test else [])], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    return d.returncode, re.findall(r'^(?:FAIL|ERROR): (\w+)', d.stderr, re.M), (re.findall(r'^(?:\w+\.)*\w*(?:Error|Missing)\b.*', d.stderr, re.M) or [''])[-1][:110]
pick = [G['OUT'][i] for i in (0, 2, 4, 6, 9, 10, 14, 15)]
rows = [('author', *p) for p in pick] + MINE
for name, test, file, there, instead in rows:
    p = ROOT / file; whole = p.read_bytes(); text = whole.decode('utf-8').replace('\r\n', '\n')
    if there == 'HERE_NOT': new = text + "\n_x = lambda a: f'{a['b']}'\n"
    else: assert there in text, (name, there); new = text.replace(there, instead, 1)
    try: p.write_bytes(new.encode('utf-8')); code, which, why = ran(test)
    finally: p.write_bytes(whole)
    print('FAILS ' if code else 'PASSES', '|', name, '|', test or 'the whole set', '|', which, '|', why, flush=True)
print('all back:', ran('')[0:2])
