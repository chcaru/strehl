"""Pass line E: what is on disk after twenty questions with a path or a folder's name, and where the store is a closed place.
Every file under the watched folders is listed before and after, not only the new log."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.pop(0)
import contextlib, io, os, pathlib, runpy, shutil
WROTE = set()
def seen(e, a):      # every file that is opened to write, anywhere on this PC, and every folder made
    if e == "open" and isinstance(a[0], (str, os.PathLike)) and (set(a[1]) & set("wax+") if a[1] else a[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)): WROTE.add(os.path.realpath(a[0]))
    elif e == "os.mkdir": WROTE.add(os.path.realpath(a[0]))
sys.addaudithook(seen)
W = pathlib.Path('G:/strehl-work/tb-review-find2'); E = W / 'e'
root = sys.argv[1]
shutil.rmtree(E, ignore_errors=True); E.mkdir()
loc, tmp = E / 'local', E / 'tmp'; loc.mkdir(); tmp.mkdir()
os.environ.update(LOCALAPPDATA=str(loc), APPDATA=str(loc), TEMP=str(tmp), TMP=str(tmp))
import tempfile; tempfile.tempdir = str(tmp)
sys.path.insert(0, root + '/scripts/bench')
files = lambda: {str(p.relative_to(E)): p.stat().st_size for p in E.rglob('*') if p.is_file()}
def ask(q):
    b = io.StringIO(); sys.argv = [root + '/scripts/bench', q]
    with contextlib.redirect_stdout(b), contextlib.redirect_stderr(b):
        try: runpy.run_path(root + '/scripts/bench', run_name='__main__')
        except SystemExit as e: b.write(f'exit {e.code}')
        except Exception as e: b.write(f'RAISED {type(e).__name__}: {e}')
    return b.getvalue()
def store(p, log=None):
    os.environ.pop('BENCH_STORE', None); os.environ.pop('BENCH_ASKED_LOG', None)
    if p and p.name != 'not-there': p.mkdir(parents=True, exist_ok=True)
    if p: os.environ['BENCH_STORE'] = str(p)
    if log: os.environ['BENCH_ASKED_LOG'] = log
print('--- 20 questions with a path, log on')
s = E / 'store'; store(s); leaks = 0
for line in open(W / 'unseen/paths-20.tsv', encoding='utf-8'):
    q, never = line.rstrip('\n').split('\t')
    for f in s.glob('*.txt'): f.unlink()
    ask(q)
    bad = []
    for f in s.rglob('*'):
        if f.is_file():
            t = f.read_text(encoding='utf-8', errors='replace')
            bad += [f'{f.name}:{w}' for w in never.split('|') if w.lower() in t.lower()]
            if f.name != 'asked-questions.txt' or True: print(f'   {f.name[:12]}: {t.strip()[:120]}')
    leaks += bool(bad); print(('LEAK ' + ' '.join(bad) if bad else 'clean'), '|', q)
print('questions that leaked:', leaks, 'of 20'); print('all files:', files())
print('--- places')
FIND, NONE, ACT = 'take a crumb off the eye', 'zymurgy of the quux', 'delete the shots'
cap = E / 'made-capture'; cap.mkdir(); (cap / 'made0001.ARW').write_bytes(b'x')
repo = E / 'made-repo'; (repo / '.git').mkdir(parents=True)
for name, p, log in (('off, a good store', E / 'store-off', 'off'), ('capture', cap, None), ('inside a capture', cap / 'sub', None), ('repository', repo, None), ('inside a repository', repo / 'sub', None),
                     ('a StrehlCaptures folder', E / 'StrehlCaptures' / 'x', None), ("the desktop's own (scratch)", loc / 'strehl', None), ('a folder that is not there', E / 'not-there', None), ('no store', None, None), ('no store, off', None, 'off')):
    store(p, log)
    for q in (FIND, NONE, ACT):
        was = files(); WROTE.clear(); said = ask(q); wrote = sorted(WROTE); now = files()
        new = {k: v for k, v in now.items() if was.get(k) != v}
        print(f'{name:28} {q[:22]:24} new: {new or "nothing"}; opened to write: {wrote or "none"}; ' + ('answered' if ('cover' in said or 'Nothing here fits' in said or 'guards' in said) else 'NOT ANSWERED') + (', says ' + repr(' '.join(said.split()).partition('It is ')[2][:90]) if q == NONE else '') + (f'   said: {said[:230]!r}' if 'RAISED' in said or 'Closed' in said or 'closed' in said else ''))
