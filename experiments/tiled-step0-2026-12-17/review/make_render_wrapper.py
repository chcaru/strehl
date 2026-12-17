"""Review of lane step0-analysis: derive this review's render wrapper from the lane's render.py.

The lane's isolation is kept unchanged (private empty cache, scratch LOCALAPPDATA, no STREHL_WARPMAP, the root's
memory switches, gpu.lock, 33 GB at the start, a watchdog at 10 GB and on the owner's return under 15 GB, input listing
compared before and after). Only the scratch folders and the lock owner's name change.

    python -I make_render_wrapper.py
"""
import pathlib

here = pathlib.Path(__file__).parent
src = (here.parent / 'scripts' / 'render.py').read_text(encoding='utf-8')
subs = [
    ("SCR = pathlib.Path('C:/strehl-scratch/impl/step0-analysis/render')",
     "SCR = pathlib.Path('C:/strehl-scratch/impl/review-step0/render')"),
    ("LOCAL = pathlib.Path('C:/strehl-scratch/impl/step0-analysis/local')",
     "LOCAL = pathlib.Path('C:/strehl-scratch/impl/review-step0/local')"),
    ("'step0-analysis %s %s\\n'", "'review-step0 %s %s\\n'"),
]
for a, b in subs:
    assert src.count(a) == 1, a
    src = src.replace(a, b)
(here / 'render_review.py').write_text(src, encoding='utf-8')
print('written', here / 'render_review.py')
