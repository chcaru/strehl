"""The two copies for the measure of help: the same source, one with the paragraph in its AGENTS.md and
one without, and the job's own folder.

    python copies.py <new folder> <commit>      # BENCH_PROGRAM names a strehl; one short render on the card

Neither copy holds `experiments/`, where this record and its answers lie; the job's folder holds no word
on what is true of the stack.
"""
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TAKEN = ('AGENTS.md', 'README.md', 'CONTRIBUTING.md', 'docs', 'scripts', 'crates')
BEFORE = 'For scripted desktop work,'

out, commit = Path(sys.argv[1]).resolve(), sys.argv[2]
out.mkdir()
packed = subprocess.run(['git', 'archive', commit, '--', *TAKEN], cwd=ROOT, check=True, capture_output=True).stdout
for name in ('a', 'b'):
    with tarfile.open(fileobj=io.BytesIO(packed)) as t:
        t.extractall(out / name, filter='data')
text = (out / 'b' / 'AGENTS.md').read_text(encoding='utf-8')
assert text.count(BEFORE) == 1 and 'scripts/bench' not in text
paragraph = (HERE / 'paragraph.txt').read_text(encoding='utf-8').strip()
for name, rules in (('a', text.replace(BEFORE, f'{paragraph}\n\n{BEFORE}')), ('b', text)):
    (out / name / 'AGENTS.md').write_text(rules, encoding='utf-8', newline='\n')

sys.path.insert(0, str(ROOT / 'scripts'))
import bench                                                                    # noqa: E402

made = bench.made_stack(out / 'drawn')
job = out / 'job'
shutil.copytree(made.stack, job / 'shots', ignore=shutil.ignore_patterns('made.json'))
done = subprocess.run([os.environ['BENCH_PROGRAM'], 'stack', job / 'shots', '--merge', 'pyramid', '--srgb', '--out',
                       job / 'photo.tiff', '--linear-master', job / 'master.tiff'],
                      env=bench._environment(out / 'drawn', bench.RENDER | bench.PACE), capture_output=True)
(job / 'render.log').write_bytes(done.stdout + done.stderr)
shutil.rmtree(out / 'drawn')
print(f'render ended with {done.returncode}\nwith the paragraph: {out / "a"}\nwithout: {out / "b"}\nthe job: {job}')
sys.exit(done.returncode)
