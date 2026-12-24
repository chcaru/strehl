"""What a fold must refuse (rule 52).   python -B refuse.py <kept folder> <program> <scratch folder>

The kept folder holds a window another build filled; the scratch folder must not exist and needs room
for a copy of it. Prints one line a case: what was done, the exit code, what the program said.
"""
import json, pathlib, shutil, subprocess, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
import bench

kept, program, scratch = (pathlib.Path(a) for a in sys.argv[1:4])
scratch.mkdir()
head = json.loads((kept / 'window.json').read_text())
whole = bench.Window(kept).wide.whole


def fold(folder, name, *more):
    out = scratch / 'out'
    shutil.rmtree(out, ignore_errors=True)
    r = subprocess.run([program, 'window', folder, '--as-filled', '--out', out, *more], capture_output=True, encoding='utf8',
                       env=bench._environment(scratch, {}))
    says = [s for s in r.stderr.splitlines() if s.lower().startswith(('error', 'note', 'for a look'))]
    print('%-34s exit %d: %s' % (name, r.returncode, ' | '.join(says)[:260]), flush=True)
    if r.returncode == 0:
        _, _, w, h = head['rect']
        light = np.fromfile(out / 'light-card.f32', '<f4').reshape(-1, h, w)
        about = json.loads((out / 'fold.json').read_text())
        a = bench.Window(kept).wide
        off = np.abs(a._stand(bench._picture(a, light)) - whole).max()
        print('%-34s same build %s, worst from the whole, border and all: %.1f DN' % ('', about['same_build'], off), flush=True)


by = head['build'][:12]
fold(kept, 'another build, not named')
fold(kept, 'another build, wrongly named', '--filled-by', '0' * 12)
fold(kept, 'another build, named', '--filled-by', by)
mine = scratch / 'mine'
mine.mkdir()
for name in ('planes.bin', 'whole.f32'):
    shutil.copyfile(kept / name, mine / name)
own = dict(head, build=bench._sha(program.read_bytes()))
(mine / 'window.json').write_text(json.dumps(own))
fold(mine, 'its own build')
k = 84
first, after = (head['frames'][q]['blocks'][0][0] for q in (k, k + 1))
with open(mine / 'planes.bin', 'r+b') as f:
    f.seek(first)
    f.write(bytes(after - first))
fold(mine, 'plane %d zeroed on disk' % head['frames'][k]['plane'])
shutil.rmtree(scratch)
