"""The program before the change against the one after it, the switch unset: the outputs that the lane did not compare.

    BENCH_LOCKS=.. python engine-bytes.py <before.exe> <after.exe> <master.tiff> <a folder of your own>
Must fail: the pinned run (another edge given) must differ. And what the switch does with bad values.
"""
import hashlib, json, os, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'scripts'))
from bench import pace

before, after, master, work = sys.argv[1:5]
work = pathlib.Path(work)
work.mkdir(parents=True, exist_ok=True)
(work / 'r.json').write_text('{"version": 1}')
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | {'LOCALAPPDATA': str(work), 'TEMP': str(work), 'TMP': str(work)}
sha = lambda f: hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()
print('before', sha(before)[:16], '| after', sha(after)[:16])


def run(program, out, extra, more=None):
    args = [program, 'develop', master, '--recipe', work / 'r.json', '--seed-ground-key', '--out', work / out, *extra]
    pace.run([str(a) for a in args], env | (more or {}), work / 'log.txt', heavy='a whole picture')
    h = sha(work / out)
    (work / out).unlink()
    return h


FORMS = {'web.jpg': ('--long-edge', '2560', '--quality', '90', '--sharpen-amount', '0.5'),
         'print.tiff': ('--color-space', 'display-p3'),
         'hdr.avif': ('--hdr', '--long-edge', '2560')}
for name, extra in FORMS.items():
    try:
        a, b = run(before, name, extra), run(after, name, extra)
        print(f'{name}: {a[:16]} {b[:16]}', 'the same bytes' if a == b else 'DIFFERENT', flush=True)
    except Exception as e:
        print(f'{name}: {type(e).__name__} {str(e)[-300:]}', flush=True)
c = run(after, 'web.jpg', FORMS['web.jpg'], {'STREHL_COLOUR_LIMIT': 'srgb=3fd2f8b1'})
print('web.jpg with another edge named:', c[:16], flush=True)
