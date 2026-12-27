import pathlib, shutil, sys
from bench import judge
R = pathlib.Path('G:/strehl-work/tb-review-judge')
for a, b in [x.split('=') for x in sys.argv[1:]]:
    d = judge(R/'d'/a); out = R/'r'/b; out.mkdir(parents=True)
    for f in d.files: shutil.copy(f, out)
    (out/'what-to-do.txt').write_text(repr(d).replace(str(d.folder), str(out)).replace(d.folder.as_posix(), out.as_posix()), 'utf-8')

