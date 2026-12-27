"""The glints of the one-exposure master laid over the cure's whole master: python -B mix-whole.py <on master.tiff> [folder for the mixed master] [folder of judged.py] [final]
Its tests, with the inputs that must fail: python -B test-mix.py

It asks four things and refuses at the first that is wrong: is the record beside the master its own, with exactly the switches that were asked for; is every px
a number; do the two masters lie on each other at the kept windows; is every px of the mix a number. It writes `master.part.tiff`, strip by strip, each strip
read with REACH px more on both sides (two strips in memory, never a master), and gives it its name last: a `master.tiff` is whole and has its record.

ONE master may pass the third question though it is over the line: RULED, by its fingerprint. Then the mix is a TRIAL: its folder and its record say so, unless the
fourth word is `final`: then the record says by whose word."""
from base import *
import hashlib, json, re, shutil, tomllib                                       # noqa: E401
import tifffile
import mask as M, hand                                                          # noqa: E401
from bench import render

ROWS, ROOT, LINE = 512, HERE.parents[2], 5e-4
PROGRAM_IS, MAP_IS = '5ab563decc18fbb9afd7', '99f1f078922988c7'
ASKED = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_SITE_HITS': 'reject', 'STREHL_GLINT_LAYER_CONSERVE': '3',
         'STREHL_PYRAMID_ONE_EXPOSURE': 'on', 'STREHL_SITE_LIFT_DETAIL': 'whole'}
PLACES = {'STREHL_CACHE_DIR', 'STREHL_HIGHLIGHT_REPORT', 'STREHL_WARPMAP'}      # what the driver sets anew for each render; their values are never printed
RULED = {'5841a434f4752d4a': 'over the line, and taken for a TRIAL alone: the independent reader\'s ruling in the section "The refused master" of its review, and the root\'s word on it'}
FINAL = RULED['5841a434f4752d4a'].split(',')[0] + ', and taken for the final by the root\'s written word, after the independent reader had read the trial (the section "The trial" of its review) and with the two mends of part 13'
sha = lambda p: hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest()
numbers = lambda file: sum(int((~np.isfinite(np.asarray(m[y:y + ROWS]))).any(-1).sum() if m.ndim == 3 else (~np.isfinite(np.asarray(m[y:y + ROWS]))).sum())
                           for m in [tifffile.memmap(file, mode='r')] for y in range(0, len(m), ROWS))


class Not(SystemExit):
    """A reason in words. Nothing was mixed."""
    def __init__(self, words):
        super().__init__(words + '. Nothing was mixed')


def named(on, placed=MAP_IS):
    """Is the record beside this master of this very file, and does it name the switches that were asked for and no others?"""
    on = pathlib.Path(on); note, run = pathlib.Path(f'{on}.made.toml'), on.with_name('run.json')
    if not note.is_file() or not run.is_file():
        raise Not('no record (.made.toml and run.json) lies beside this master')
    note, run, is_ = tomllib.loads(note.read_text('utf-8')), json.loads(run.read_text('utf-8')), sha(on)
    if note.get('picture_sha256') != is_ or run.get('master') != is_:
        raise Not(f'the record is of another file: this master is {is_[:16]}, the .made.toml says {str(note.get("picture_sha256"))[:16]}, run.json {str(run.get("master"))[:16]}')
    if run.get('exit') != 0 or run.get('stopped') or not run.get('capture_unchanged'):
        raise Not('its render did not end well, or the capture changed while it was read')
    said = dict(o.split(':')[0].split(' = ') for o in note.get('owed', []))
    if said != ASKED:
        raise Not('the .made.toml names other switches: ' + differ(said, ASKED))
    ran, want = {k: v for k, v in run.get('switches', {}).items() if k not in PLACES}, render.MACHINE | render.DESKTOP | ASKED
    if ran != want:
        raise Not('run.json names other switches: ' + differ(ran, want))
    if not str(note.get('program_sha256')).startswith(PROGRAM_IS) or placed and not str(run['key'].get('map')).startswith(placed):
        raise Not('it was made by another program or on another placement')


def differ(a, b):
    return '; '.join(f'{k} is {a.get(k, "not named")}, asked was {b.get(k, "nothing")}' for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k))


def kernels(log):
    """What the restoration of a render was, out of its log: the lines that `lie` depends on, and which fold it was."""
    log = pathlib.Path(log)
    if not log.is_file():
        return ['   no log beside it']
    keep = [line.strip() for line in log.read_text('utf-8', errors='replace').splitlines() if re.search(r'^gpu fold  |target Gaussian sigma|^\s+[RGB]: cutoff|^detail  ', line)]
    return ['   ' + line[:230] for line in dict.fromkeys(keep)]


def lie(on, cure=None):
    """Is this master the one of the windows? Its light on each kept window against the window's own fold. All three are told, whatever the first says.
    Gives '' where they lie on each other, and the words of the ruling where the master is over the line and is in RULED."""
    bad = []
    for name in ('scarab-1', 'scarab-2', 'scarab-3'):
        w = arms.place(name, 256); x0, y0 = w.where(0, 0); h, wd = w.shape; c = np.s_[256:-256, 256:-256]
        a = np.load(G / 'out' / f'both2-{name}.npy', mmap_mode='r')[c]; b = strip(on, y0 + 256, x0 + 256, h - 512, wd - 512); d = np.abs(a - b)[::3, ::3]
        off = float(np.quantile(d, .99)); s = np.s_[::3, ::3]; r = float(np.median(b[s][..., 1][a[s][..., 1] > .02] / a[s][..., 1][a[s][..., 1] > .02]))
        print(f'{name}: 99 % of the window lie within {off:.6f} of this master, the middle {np.median(d):.6f}, the most {d.max():.4f}; its light over the window\'s {r:.5f}', flush=True)
        bad += [name] if not off <= LINE else []
    if bad and (words := RULED.get(sha(on)[:16])):
        print(f'{", ".join(bad)}: over the line of {LINE}. THIS ONE MASTER GOES ON: {words}', flush=True); return words
    if bad:
        print('\n'.join(['the restoration of this master, from its log:', *kernels(pathlib.Path(on).with_name('render.log')), 'and of the cure\'s whole master:', *kernels((cure or MASTER['cure']).with_name('render.log'))]))
        raise Not(f'{", ".join(bad)}: this master is not the render that the windows foretold, over the line of {LINE}. Hold the two lists above against each other. Another target sigma: '
                  'finish the windows again with kernels moved to it and ask again; the line stays. The same numbers: it is another merge, and must not be mixed. See part 4 of the record')
    return ''


def lay(on, cure, out, held=(), gone=None, wider=()):
    """Writes the mix into `out`, a copy of the cure's file. Gives the px touched and covered, and the whole mask in 8 bits, as the file lies.
    `gone`: px that go back to the cure, True where, as the file lies: pieces that were looked at and failed (judged.py)."""
    P, C, X = (tifffile.memmap(f, mode=m) for f, m in ((on, 'r'), (cure, 'r'), (out, 'r+')))
    if P.shape != C.shape or P.dtype != np.float32 or C.dtype != np.float32:
        raise Not(f'the two masters differ in form: {P.shape} {P.dtype} and {C.shape} {C.dtype}')
    whole, touched, covered, none, W = np.zeros(C.shape[:2], np.uint8), 0, 0., 0, C.shape[1]
    for y in range(0, len(C), ROWS):
        a, b = max(0, y - M.REACH - 16), min(len(C), y + ROWS + M.REACH + 16); o, c = np.array(P[a:b]), np.array(C[a:b]); s = np.s_[y - a:min(y + ROWS, len(C)) - a]
        m = M.rule(o, c)
        if len(wider):
            i, j = np.mgrid[a:b, :W]; m = hand.wider(m, i, W - 1 - j, wider)
        m = m[s]
        if len(held):                                                           # upright x is the file's row, upright y runs against its column
            i, j = np.mgrid[y:y + len(m), :W]; m = hand.less(m, i, W - 1 - j, held)
        if gone is not None: m = np.where(gone[y:y + len(m)], 0, m).astype(m.dtype)
        hit = m > 0; v = M.mix(o[s], c[s], m); X[y:y + len(m)][hit] = v[hit]; none += int((~np.isfinite(X[y:y + len(m)])).any(-1).sum())
        touched += int(hit.sum()); covered += float(m.sum()); whole[y:y + len(m)] = np.ceil(m * 255)
    X.flush()
    if none:
        raise Not(f'{none} px of the mix are no number')
    return touched, covered, whole


def record(on, cure, note, part, beside, touched, covered, held, trial, back, wider, final):
    """`master.tiff.made.toml`: what `remake` asks of a merge. `note`: what the cure's merge owes."""
    one = tomllib.loads(pathlib.Path(f'{on}.made.toml').read_text('utf-8')); q = json.dumps
    owed = list(dict.fromkeys([*note['owed'], *one['owed'], 'the mix of two merges by a mask, made for this one photograph: an independent reading']))
    beside.write_text('\n'.join([
        '# Two merges of one stack, mixed by a mask: experiments/quality-fixes-2026-12-18/qf-scarabglints.md', 'format = 0', 'picture = "master.tiff"', f'picture_sha256 = {q(sha(part))}',
        f'of = {{ skin = {q(sha(cure))}, glints = {q(sha(on))} }}', f'mask = {{ px_touched = {touched}, px_covered = {round(covered)} }}',
        f'held_by_hand = {q([f"{X},{Y}, {r} px, share {s}: {why}" for X, Y, r, s, why in held])}', f'given_back = {q(back)}', f'edge_moved_by_hand = {q([f"{line}, {px} px out, soft over {soft} px: {why}" for line, _, px, soft, why in wider])}',
        f'marks = {q(sorted({*note["marks"], *one["marks"], "MIXED", *(["TRIAL"] if trial and not final else [])}))}', *([f'trial = {q(trial)}'] if trial and not final else []), *([f'ruled = {q(final)}'] if trial and final else []), f'owed = {q(owed)}']) + '\n', 'utf-8')


def make(on, cure, out, note, held=(), trial='', gone=None, back=(), wider=(), final=''):
    """`out`, a folder, gets master.tiff, its record, the depth map and mask.npy. Both masters were asked before."""
    on, cure, out = map(pathlib.Path, (on, cure, out)); whole_, part = out / 'master.tiff', out / 'master.part.tiff'
    if trial and not final and 'TRIAL' not in out.name:
        raise Not(f'this master is for a trial alone, and the folder {out.name} does not say TRIAL')
    if whole_.exists():
        raise Not(f'{whole_} is there: nothing is written over')
    for what, f in (('the new master', on), ('the cure\'s', cure)):
        if n := numbers(f):
            raise Not(f'{n} px of {what} are no number')
    out.mkdir(parents=True, exist_ok=True); shutil.copyfile(cure, part)
    touched, covered, whole = lay(on, cure, part, held, gone, wider)                         # if this stops, only the .part is left; the next run writes over it
    shutil.copyfile(cure.with_name('result.depth.tif'), out / 'result.depth.tif'); np.save(out / 'mask.npy', whole)
    record(on, cure, note, part, out / 'master.tiff.made.toml', touched, covered, held, trial, list(back), wider, final); os.replace(part, whole_)
    return whole_, touched, covered


if __name__ == '__main__':
    on = pathlib.Path(sys.argv[1]); card = tomllib.loads((ROOT / 'finishes/green-scarab-a2/finish.toml').read_text('utf-8')); of = sha(MASTER['cure'])
    named(on); trial = lie(on); out, gone, back = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else G / ('mixed-TRIAL' if trial else 'mixed'), None, []
    if len(sys.argv) > 3:                                                       # judged.py's folder: which pieces went back, and why
        gone, back = np.load(pathlib.Path(sys.argv[3]) / 'gone.npy', mmap_mode='r'), json.loads((pathlib.Path(sys.argv[3]) / 'back.json').read_text('utf-8'))
    final, touched, covered = make(on, MASTER['cure'], out, next(m for m in card['merge'] if m['sha256'] == of), hand.HELD, trial, gone, back, hand.WIDER, FINAL if 'final' in sys.argv[4:] else '')
    print(f'{final}: px that are no number: 0 in both masters and in the mix; {touched} px touched, {touched / (9504 * 6336):.2%} of the frame; {len(back)} pieces given back; sha256 {sha(final)}')
