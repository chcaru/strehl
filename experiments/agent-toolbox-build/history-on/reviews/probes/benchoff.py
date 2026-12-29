"""The same calls of the bench with the setting off. benchoff.py <root of a tree> <its programs' folder> <fresh store>. Prints what each
says and the hash of every file that comes of it."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import contextlib, hashlib, io, json, os, pathlib, re, shutil
root, prog, store = (pathlib.Path(a).resolve() for a in sys.argv[1:4]); store.mkdir(parents=True)
assert 'STREHL_EDIT_HISTORY' not in os.environ
os.environ.update(BENCH_STORE=str(store), BENCH_HOME=str(store / 'home'), BENCH_PROGRAM=str(prog / 'strehl.exe'), BENCH_HISTORY=str(prog / 'strehl-history.exe'))
(store / 'home').mkdir()
sys.path.insert(0, str(root / 'scripts'))
import numpy as np
import bench
from bench import history as h
assert str(root).lower() in bench.__file__.lower()
OUT = store / 'out'; OUT.mkdir()
def clean(t):
    t = str(t).replace(str(store), 'STORE').replace(str(root), 'ROOT').replace(str(prog), 'PROG').replace(store.as_posix(), 'STORE')
    return re.sub(r'\b[\d.]+ (?:s|ms|seconds)\b|\d{4}-\d\d-\d\d[ T]?[\d:]*|\d\d:\d\d|master-\d+', 'T', t)
def files(base, keep=lambda p: True):
    for p in sorted(base.rglob('*')):
        if p.is_file() and keep(p):
            t = p.read_bytes()
            for a in (store, root, prog): t = t.replace(json.dumps(str(a))[1:-1].encode(), b'X').replace(str(a).encode(), b'X').replace(a.as_posix().encode(), b'X')
            t = re.sub(rb'"(at|made|time|when)": [\d.]+|"at":\d+|"check":"\w+"|"prev":"\w+"|\d{4}-\d\d-\d\d[ T]?[\d:]*', b'T', t)
            yield str(p.relative_to(base)).replace('\\', '/'), hashlib.sha256(t).hexdigest()[:12]
def call(what, f):
    b = io.StringIO()
    try:
        with contextlib.redirect_stdout(b): got = f()
        got = repr(got) if not isinstance(got, np.ndarray) else hashlib.sha256(got.tobytes()).hexdigest()[:12]
    except BaseException as e: got = f'{type(e).__name__}: {e}'
    print(f'### {what}\n{clean(got)[:900]}\n{clean(b.getvalue())[:900]}')
    return got
def owes(S):
    m = S.master; pathlib.Path(str(m) + '.made.toml').write_text(f'picture = "{m.name}"\npicture_sha256 = "{bench.photograph.fingerprint(m)}"\nmarks = ["NOT TIMED"]\nowed = ["strikes = reject: NOT TIMED: timings"]\nswitch = []\n', 'utf-8')
warm = lambda p: p.light * np.float32([1.1, 1., .9])
after = lambda p: p.picture * np.float32(.9)
for case in ('plain', 'owes', 'note is broken', 'the settings are gone'):
    with contextlib.redirect_stdout(io.StringIO()): S = bench.stack('made with settings')
    note = pathlib.Path(str(S.master) + '.made.toml'); had = note.read_bytes() if note.is_file() else None
    if case == 'owes': owes(S)
    if case == 'note is broken': note.write_text('picture = "half', 'utf-8')
    if case == 'the settings are gone': (S.folder.parent / 'x'); p = pathlib.Path(S.settings_file); p.unlink()
    c = case.replace(' ', '-'); O = OUT / c; O.mkdir()
    pics = {}
    for n, f in {'as it is': lambda: bench.develop(S), 'other settings': lambda: bench.develop(S, {'exposure': .3, 'relief': .6}), 'before': lambda: bench.develop(warm, like=S), 'after': lambda: bench.develop(after, like=S, after='curve')}.items():
        def go(n=n, f=f): pics[n] = f(); return pics[n]
        call(f'{case}: {n}', go)
        if n not in pics: continue
        p = pics[n]; k = n.replace(' ', '-')
        call('  a place', lambda: p.crop((420, 280, 60, 60)))
        call('  marks', lambda: h.marks_of(p))
        for end in ('tiff', 'png', 'jpg'): call(f'  written {end}', lambda: p.write(O / f'{k}.{end}'))
        call('  kept', lambda: p.keep('kept ' + k)); call('  marks of the kept', lambda: h.marks_of(bench.develop(S, version='kept ' + k)) )
    if len(pics) == 4: call(f'{case}: offer', lambda: bench.offer(S, [pics['before'], pics['after']], ask='which one?'))
    call(f'{case}: record', lambda: h.record(S, {'tint': 2.}, name='mine')); call(f'{case}: undo', lambda: h.undo(S)); call(f'{case}: relief', lambda: h.record(S, {'relief': .5}))
    call(f'{case}: heal', lambda: h.record(S, {'heals': [{'center': [.4, .4], 'radius': [.01, .01], 'source_offset': [.05, 0.], 'enabled': True}]}))
    call(f'{case}: layer', lambda: h.layer(S, np.ones((20, 20, 3), 'f4'), at=(5, 5), marks=['drawn'])); call(f'{case}: history', lambda: h.Kept.history(S))
    if had is not None: note.write_bytes(had)
S2 = types = None
# a first step that is refused, on a photograph without a history
class Photo(h.Kept):
    size, turn = (90, 60), 0
    def __init__(self, folder, author): self.folder, self.author, self.settings_file = folder, author, folder / 'made.strehl-edits.json'
d = OUT / 'first'; d.mkdir(); P = Photo(d, 'a'); (d / 'made.strehl-edits.json').write_text('{"version": 1, "global": {}, "regions": [], "hdr": {"reference_white_nits": 203.0, "peak_nits": 1000.0, "quality": 90, "speed": 6}}')
call('a refused first step', lambda: h.record(P, {'nosuch': 3})); call('a refused first undo', lambda: h.undo(P)); call('a refused first step, too much', lambda: h.record(P, {'exposure': 99.}))
print('files of it', {p.name: p.stat().st_size for p in d.iterdir()}); call('history', lambda: h.Kept.history(P)); call('then a good one', lambda: h.record(P, {'exposure': .5}))
print('### files')
for n, s in files(store, lambda p: 'tmp' not in p.relative_to(store).parts): print(n, s)
