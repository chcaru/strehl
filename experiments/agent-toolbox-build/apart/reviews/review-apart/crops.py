"""Line A on photographs that the piles do not hold: a crop in the settings of the person, one that comes as a step, a history of another photograph."""
from common import *
import shutil
from bench import compose, develop
from bench.history import offered, record

CROP = {'min': [.1, .2], 'max': [.8, .9]}


def page(S, name='p'):
    c = quiet(lambda: compose(S, name, S.steps()))[0]
    return c, quiet(c.picture)[0]


print('a crop in the settings, no history')
os.environ.pop('STREHL_EDIT_HISTORY')
s = copy(pages.done('one', WORK / 'ref', 0))
folder = s / 'made-with-settings'
for f in folder.glob('master.strehl-history*'):
    shutil.rmtree(f) if f.is_dir() else f.unlink()
file = folder / 'master.strehl-edits.json'
d = json.loads(file.read_text('utf-8'))
file.write_text(json.dumps(d | {'crop': CROP}), 'utf-8')
plain = copy(s)
with pages.at(s):
    S = quiet(pages.opened)[0]
    print('  S.frame before:', S.frame and S.frame.rect)
    c, a = page(S)
    print('  page', c.size, 'mm, picture', a.shape, '; S.frame after:', S.frame and S.frame.rect)
    print('  against the export (its settings file):', off(a, export(plain, 'the settings file')))
    c2, b = page(S)
    print('  the same call once more, as in a second run:', c2.size, off(a, b))
    c3, b = page(S, 'another name')
    print('  a page of a new name:', c3.size, b.shape, off(b, export(plain, 'the settings file')))
os.environ['STREHL_EDIT_HISTORY'] = 'on'

print('the same crop, with a history of one step')
s = copy(pages.done('one', WORK / 'ref', 0))
file = s / 'made-with-settings' / 'master.strehl-edits.json'
d = json.loads(file.read_text('utf-8'))
file.write_text(json.dumps(d | {'crop': CROP}), 'utf-8')
with pages.at(s):
    S = quiet(pages.opened)[0]
    quiet(record, S, {'exposure': -.3}, name='deeper')
    print('  steps:', [(q.n, q.by, q.says[:50]) for q in S.steps()], '; frame', S.frame and S.frame.rect)
    c, a = page(S)
    print('  page', c.size, a.shape)
    print('  against the reference of line A:', off(a, export(copy(s))))
    with pages.at(copy(s)):
        T = quiet(pages.opened)[0]
        got = quiet(lambda: develop(T).whole())[0]
        out = store().with_suffix('.tiff')
        quiet(lambda: develop(T, out=out))
        import tifffile
        print('  develop(S, out=), as somebody exports it:', tifffile.imread(out).shape, '; frame', T.frame and T.frame.rect)
    quiet(lambda: develop(S).whole())
    c, b = page(S)
    print('  the page once develop(S) was called in between:', c.size, b.shape, '; frame', S.frame and S.frame.rect, off(a, b))
    print(' ', [line for line in quiet(lambda: repr(c))[0].splitlines() if 'nothing' in line or 'frame' in line])

print("a history of another photograph beside this one")
s, t = copy(pages.done('one', WORK / 'ref')), copy(pages.done('three', WORK / 'ref'))
with pages.at(t):
    master = t / 'made-with-settings' / 'master.tiff'
    import tifffile
    a = tifffile.imread(master)
    from bench import small
    small.write(master, small.light(soft=True))
    T = quiet(pages.opened)[0]
    tried('offered', lambda: str(offered(T)[1]))
    tried('S.steps()', lambda: repr(T.steps())[:200])
