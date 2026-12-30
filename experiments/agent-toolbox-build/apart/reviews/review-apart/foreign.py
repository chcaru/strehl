"""psd-tools, a reader that shares no line with the bench, on every kind of file: names, order, folders, places, depth, the dots of each layer, the flat
picture inside, and all layers laid over each other by psd-tools itself. PSD_TOOLS names the folder that it lies in."""
from common import *
sys.path.append(os.environ['PSD_TOOLS'])
from psd_tools import PSDImage
from bench import compose, panes

made = store()
made.mkdir()


def held(c, f, bits):
    ours, theirs = quiet(panes, f)[0], PSDImage.open(f)
    layers = [q for q in theirs.descendants() if not q.is_group()]
    top = 65535 if bits == 16 else 255
    wrong = []
    for a, b in itertools.zip_longest(ours, layers):
        if a is None or b is None or a.name != b.name or a.place != (b.left, b.top, b.width, b.height) or (a.group or '') != ('' if b.parent is theirs else b.parent.name):
            wrong.append((a and a.name, b and b.name, 'name, place or folder'))
            continue
        x = b.numpy()
        if x is None or not a.place[2]:
            wrong += [(a.name, 'no dots')] if a.place[2] else []
            continue
        x = np.round(x.astype(np.float64) * top).astype(np.int64)
        if x.shape != a.dots.shape or (x != a.dots).any():
            wrong.append((a.name, 'dots', x.shape, a.dots.shape))
    flat = np.round(theirs.numpy().astype(np.float64) * top).astype(np.int64)
    said = f'  {f.name}: version {theirs.version}, {theirs.depth} bits, {len(layers)} layers; wrong {wrong}; flat off {int((flat[..., :3] != ours.flat()).any(-1).sum())}'
    try:
        over = np.round(np.asarray(theirs.composite(force=True, ignore_preview=True).convert('RGB')).astype(np.float64))
        want = ours.flat() if bits == 8 else (ours.flat().astype(np.uint32) + 128) // 257
        d = np.abs(over - want).max(-1)
        said += f'; laid over each other by psd-tools, of 255: at the most {int(d.max())}, more than 2 in {int((d > 2).sum())} of {d.size} dots'
    except Exception as why:                        # noqa: BLE001
        said += f'; not laid over each other: {type(why).__name__}: {str(why)[:90]}'
    print(said)


print('the plate')
os.environ['BENCH_STORE'] = str(store())
pathlib.Path(os.environ['BENCH_STORE']).mkdir()
c = quiet(pages.begun, 'plate', 0, pages.GROUPS['plate'])[0]
for kind in ('psd', 'psb'):
    for bits in (8, 16):
        f = quiet(c.write, made / f'plate-{bits}.{kind}', bits=bits)[0]
        held(c, f, bits)
c.apart, c.turn, c.tilt = 1, 52, 8
held(c, quiet(c.write, made / 'turned-8.psb', bits=8, dpi=120)[0], 8)
print('pile two, flat')
with pages.at(copy(pages.done('two', WORK / 'ref'))):
    S = quiet(pages.opened)[0]
    c = quiet(lambda: compose(S, 'p', S.steps()))[0]
    for kind in ('psd', 'psb'):
        held(c, quiet(c.write, made / f'pile-16.{kind}')[0], 16)
