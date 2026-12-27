"""The look at the mend: my four that passed unseen, and three new. takeout2.py ROOT ; writes only under ROOT, and puts back."""
import pathlib, re, subprocess, sys
ROOT = pathlib.Path(sys.argv[1]).resolve(); assert ROOT.name == 'tb-review-env' and ROOT.parent.name == 'wt', ROOT
B = 'scripts/bench/'
ROWS = [
 ('again: always says python', B + 'pins.py', 'if found and same(found) == same(sys.executable):', 'if True:'),
 ('again: nonsense behind py -', B + 'pins.py', "('py -' if", "('py -2.7 ' if"),
 ('again: f-string of 3.12 in __init__', B + '__init__.py', None, "\n_x = lambda a: f'{a['b']}'\n"),
 ('again: numpy 2.3.0 in the list', B + 'requirements.txt', 'numpy==2.4.4 ', 'numpy==2.3.0 '),
 ('new: the newest that fits is refused', B + 'pins.py', '<= newest:', '< newest:'),
 ('new: the list says the sets ran on 3.13.1', B + 'requirements.txt', 'ran on 3.12.10 ', 'ran on 3.13.1 '),
 ('new: the two headings of the page change places', B + 'help.py', "zip(('The bench does not start without:', 'Only some other programs and tests want:'), lists)", "zip(('Only some other programs and tests want:', 'The bench does not start without:'), lists)"),
]
def ran():
    d = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/test-bench-env.py')], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    return d.returncode, re.findall(r'^(?:FAIL|ERROR): (\w+)', d.stderr, re.M), re.findall(r'^Ran .*', d.stderr, re.M)
for name, file, there, instead in ROWS:
    p = ROOT / file; whole = p.read_bytes(); text = whole.decode('utf-8').replace('\r\n', '\n')
    assert there is None or text.count(there) == 1, (name, text.count(there))
    try: p.write_bytes((text + instead if there is None else text.replace(there, instead)).encode('utf-8')); r = ran()
    finally: p.write_bytes(whole)
    print('SEEN  ' if r[0] else 'UNSEEN', '|', name, '|', *sorted(set(r[1])), flush=True)
print('all back:', ran())
