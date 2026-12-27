"""Point 7: plain queries of the reviewer's, written before any was tried; the call that each should lead to, and where it stands in the list."""
from rev import *
import bench, io, contextlib, re
Q = [('run the same crop with five different settings', 'arms'), ('does the new flag change anything here', 'arms'), ('try both options and compare them to the current result', 'arms'),
     ('keep the folded result so I need not fold it again', 'arms'),
     ('is the picture softer than the frames it was made from', 'drawing'), ('contrast of the small scales compared with the raw frames', 'drawing'),
     ('how much sharpness did the merge lose at each frequency', 'drawing'),
     ('did my change make anything else worse', 'price'), ('checkerboard artefact around highlights', 'price'), ('did the highlights change colour', 'price'),
     ('put the best single frame next to each version', 'sheet'), ('turn off sharpening in the finished picture', 'finish'),
     # more, of the pages
     ('which switches does the engine have', 'switches'), ('stack the whole photo again with the new setting', 'render'), ('STREHL_PYRAMID_ONE_EXPOSURE', 'switch'), ('strehl_site_lift_detail', 'switch'), ('SITE_LIFT_DETAIL', 'switch'), ('what does STREHL_SITE_LIFT_DETAIL do', 'switch')]
good = 0
for k, (q, want) in enumerate(Q):
    o = io.StringIO()
    with contextlib.redirect_stdout(o): bench.help(q)
    names = re.findall(r'(?m)^  (\w+) \(', o.getvalue()); first = o.getvalue().strip().splitlines()[0]
    ok = want in names if k < 14 else 'a switch of the engine' in o.getvalue(); good += ok * (k < 12)
    print('yes' if ok else 'NO ', q, '| wants', want, '| gave', names or first[:110])
print(good, 'of 12')
