"""kill.py with the true strehl on the small made stack. This probe holds one turn of the PC for all of it; the fills get a lock folder of their own, so that no dead
ticket is left among those of others."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pathlib
src = (pathlib.Path(__file__).parent / 'kill.py').read_text('utf-8')
def r(a, b):
    global src
    assert src.count(a) == 1, a; src = src.replace(a, b)
i, j = src.index("    moments = ["), src.index("    for how, x in moments")
src = src[:i] + "    moments = [('birth', x) for x in (0, 1, 5, 20, 100, 400)] + [('after', 0)] * 3 + [('outside', x) for x in (.5, 1, 2, 3, 4.5, 6)]\n    own = tempfile.mkdtemp(prefix='kill-locks-'); (pathlib.Path(own) / 'queue').mkdir()\n" + src[j:]
r("os.environ | {'BENCH_STORE': str(store)}", "os.environ | {'BENCH_STORE': str(store), 'BENCH_LOCKS': own}")
r("if os.environ.get('IN_JOB'): main()", "if os.environ.get('IN_JOB'):\n    sys.path.insert(0, str(W / 'scripts')); from bench import render\n    with render.held('the review: the bench is ended beside a small made stack'): main()")
exec(compile(src, 'kill.py', 'exec'))
