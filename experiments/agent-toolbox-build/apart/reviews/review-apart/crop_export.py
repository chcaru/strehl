"""The person's crop once more, against what somebody gets who writes the photograph with main's bench: develop(S, out=), nothing said of a frame."""
from common import *
import shutil
import tifffile
from bench import compose

CROP = {'min': [.1, .2], 'max': [.8, .9]}


def mains(of):
    out = store().with_suffix('.tiff')
    subprocess.run([sys.executable, '-B', '-c', "import sys; sys.path.insert(0, sys.argv[1]); from bench import *; develop(stack('made with settings', author='night agent'), out=sys.argv[2])",
                    os.environ['APART_MAIN'], str(out)], env=dict(os.environ, BENCH_STORE=str(of)), check=True, capture_output=True)
    return tifffile.imread(out)


for history in (False, True):
    print('with a history' if history else 'without a history')
    s = copy(pages.done('one', WORK / 'ref', 0))
    folder = s / 'made-with-settings'
    if not history:
        os.environ.pop('STREHL_EDIT_HISTORY', None)
        for f in folder.glob('master.strehl-history*'):
            shutil.rmtree(f) if f.is_dir() else f.unlink()
    file = folder / 'master.strehl-edits.json'
    file.write_text(json.dumps(json.loads(file.read_text('utf-8')) | {'crop': CROP}), 'utf-8')
    want = mains(copy(s))
    with pages.at(s):
        S = quiet(pages.opened)[0]
        for run in (1, 2):
            c = quiet(lambda: compose(S, 'p', S.steps()))[0]
            a = quiet(c.picture)[0]
            print(f'  run {run}: page {a.shape}, export {want.shape}:', off(a, want))
        c = quiet(lambda: compose(S, 'later', S.steps()))[0]
        print('  a page begun later:', off(quiet(c.picture)[0], want), '; S.frame:', S.frame and S.frame.rect)
        # The frame is changed after the page was laid, and the code runs again.
        S.frame = {'crop': (100, 100, 300, 300)}
        c = quiet(lambda: compose(S, 'later', S.steps()))[0]
        a = quiet(c.picture)[0]
        with pages.at(copy(s)):
            T = quiet(pages.opened)[0]
        print('  S.frame changed after, the code run again: picture', a.shape, 'where an export has (300, 300, 3)')
        print('   ', [line for line in repr(c).splitlines() if 'Look' in line])
    os.environ['STREHL_EDIT_HISTORY'] = 'on'
