"""The glints of the one-exposure master laid over the cure's whole master: python -B mix-whole.py <on master.tiff> [folder for the mixed master]
python -B mix-whole.py --test       the same steps on two files cut from the kept window: the strips against one piece, and the refusals

First it asks whether the two lie on each other, on the kept windows, and refuses if not. Then it copies the cure's master with its depth map and
writes the mix into the copy, strip by strip, each strip read with REACH px more on both sides: two strips in memory, never a master. Beside it lies the record
that `remake` reads: the marks and debts of both merges, and MIXED."""
from base import *
import hashlib, json, shutil, tomllib                                           # noqa: E401
import tifffile
import mask as M

ROWS, ROOT = 512, HERE.parents[2]
sha = lambda p: hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest()


def lie(on):
    """Is this master the one of the windows? Its light on each kept window against the window's own fold."""
    for name in ('scarab-1', 'scarab-2', 'scarab-3'):
        w = arms.place(name, 256); x0, y0 = w.where(0, 0); h, wd = w.shape; c = np.s_[256:-256, 256:-256]
        a = np.load(G / 'out' / f'both2-{name}.npy', mmap_mode='r')[c]; b = strip(on, y0 + 256, x0 + 256, h - 512, wd - 512)
        off = float(np.quantile(np.abs(a - b)[::3, ::3], .99)); print(f'{name}: 99 % of the window lie within {off:.6f} of this master', flush=True)
        if off > 5e-4:
            raise SystemExit(f'{name}: this master is not the render that the windows foretold ({off:.4f}, not under 0.0005). Nothing was mixed')


def named(on):
    """Does the record beside this master name both switches? The light alone tells `on` with `whole` from `on` alone by little."""
    note = pathlib.Path(f'{on}.made.toml'); owed = tomllib.loads(note.read_text('utf-8'))['owed'] if note.is_file() else []
    for s in ('STREHL_PYRAMID_ONE_EXPOSURE = on', 'STREHL_SITE_LIFT_DETAIL = whole'):
        if not any(o.startswith(s + ':') for o in owed):
            raise SystemExit(f'the record beside this master does not name {s}. Nothing was mixed')


def lay(on, cure, out):
    """Writes the mix into `out`, a copy of the cure's file. Gives the px touched and covered, and the mask at a quarter, as the file lies."""
    P, C, X = (tifffile.memmap(f, mode=m) for f, m in ((on, 'r'), (cure, 'r'), (out, 'r+')))
    if P.shape != C.shape or P.dtype != np.float32:
        raise SystemExit(f'the two masters differ in form: {P.shape} and {C.shape}. Nothing was mixed')
    small, touched, covered = np.zeros((-(-len(C) // 4), -(-C.shape[1] // 4)), np.uint8), 0, 0.
    for y in range(0, len(C), ROWS):
        a, b = max(0, y - M.REACH), min(len(C), y + ROWS + M.REACH); o, c = np.array(P[a:b]), np.array(C[a:b]); s = np.s_[y - a:min(y + ROWS, len(C)) - a]
        m = M.rule(o, c)[s]; hit = m > 0; v = M.mix(o[s], c[s], m); X[y:y + len(m)][hit] = v[hit]
        touched += int(hit.sum()); covered += float(m.sum()); small[y // 4:y // 4 + len(m[::4])] = (m[::4, ::4] * 255).round()
    X.flush(); return touched, covered, small


def record(on, out, touched, covered):
    """`master.tiff.made.toml`: what `remake` asks of a merge."""
    card = tomllib.loads((ROOT / 'finishes/green-scarab-a2/finish.toml').read_text('utf-8')); q = json.dumps
    cure = next(m for m in card['merge'] if m['sha256'] == sha(MASTER['cure'])); one = tomllib.loads(pathlib.Path(f'{on}.made.toml').read_text('utf-8'))
    owed = list(dict.fromkeys([*cure['owed'], *one['owed'], 'the mix of two merges by a mask, made for this one photograph: an independent reading']))
    pathlib.Path(f'{out}.made.toml').write_text('\n'.join([
        '# Two merges of one stack, mixed by a mask: experiments/quality-fixes-2026-12-18/qf-scarabglints.md', 'format = 0', 'picture = "master.tiff"', f'picture_sha256 = {q(sha(out))}',
        f'of = {q({"skin": sha(MASTER["cure"]), "glints": sha(on)}).replace(":", " =")}', f'mask = {q(dict(px_touched=touched, px_covered=round(covered))).replace(":", " =")}',
        f'marks = {q(sorted({*cure["marks"], *one["marks"], "MIXED"}))}', f'owed = {q(owed)}']) + '\n', 'utf-8')


if __name__ == '__main__' and sys.argv[1:] == ['--test']:
    name = 'scarab-2'; w = arms.place(name, 256); x0, y0 = w.where(0, 0); h, wd = w.shape; t = G / 'tmp'
    o, c = np.load(G / 'out' / f'both2-{name}.npy'), strip(MASTER['cure'], y0, x0, h, wd); files = [t / f'{k}.tiff' for k in ('one', 'cure', 'mixed')]
    for f, v in zip(files, (o, c, c)):
        tifffile.imwrite(f, v, photometric='rgb')
    touched, covered, small = lay(*files); got, m = tifffile.imread(files[2]), M.rule(o, c); want = M.mix(o, c, m)
    turned = np.rot90(M.rule(np.rot90(o).copy(), np.rot90(c).copy()), -1); print(f'the file lies turned: the mask of the turned place is off by {np.abs(turned - m).max():.6f} at most')
    print(f'in strips of {ROWS} against one piece: {int((got != want).any(-1).sum())} px differ of {touched} touched; px outside the mask that changed: {int((got != c).any(-1)[m == 0].sum())}')
    n, M.REACH = M.REACH, 4; shutil.copyfile(files[1], files[2]); lay(*files); print(f'must differ: strips that reach 4 px and not {n}: {int((tifffile.imread(files[2]) != want).any(-1).sum())} px')
    for f in files:
        f.unlink()
    try:
        lie(MASTER['today']); print('WRONG: another master was taken')
    except SystemExit as e:
        print('must refuse, today\'s master given for `on`:', e)
    a, b = (np.load(G / 'out' / f'{k}-{name}.npy', mmap_mode='r')[256:-256:3, 256:-256:3] for k in ('on', 'both2')); print(f'`on` alone against both, 99 %: {np.quantile(np.abs(a - b), .99):.6f}')
    for f in [MASTER['today'], *(G / 'trial').glob('*/hand-*/master.tiff')]:
        try:
            named(f); print('its record names both switches')
        except SystemExit as e:
            print('refused:', e)
elif __name__ == '__main__':
    on = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else G / 'mixed') / 'master.tiff'
    if out.exists():
        raise SystemExit(f'{out} is there: nothing is written over')
    named(on); lie(on); out.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(MASTER['cure'], out); shutil.copyfile(MASTER['cure'].with_name('result.depth.tif'), out.with_name('result.depth.tif'))
    touched, covered, small = lay(on, MASTER['cure'], out); np.save(out.with_name('mask-quarter.npy'), small); record(on, out, touched, covered)
    print(f'{out}: {touched} px touched, {touched / (9504 * 6336):.2%} of the frame; sha256 {sha(out)}')
