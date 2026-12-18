"""Make integration/c19/drive19.py from closeup-cal-review/drive.py: paths one folder deeper, and the switch
argument `c19off` sets candidate 19's three switches off (candidate 18's two stay at their defaults)."""
import pathlib
import sys

exps = pathlib.Path(sys.argv[1])
src = (exps / 'closeup-cal-review' / 'drive.py').read_text(encoding='utf-8')
subs = [
    ('"""Review of lane closeup-cal:', '"""Candidate 19 (a copy of closeup-cal-review/drive.py, made by mkdrive19.py: paths one folder deeper;\n'
     'switch `c19off` sets STREHL_CAP_WORDS, STREHL_REQUEST_QUEUE and STREHL_HOLD_LEAVING off).\n\nReview of lane closeup-cal:'),
    ("REPO = HERE.parents[2]\nRIG = HERE.parent / 'rig-night'",
     "REPO = HERE.parents[3]\nRIG = HERE.parents[1] / 'rig-night'\nREVIEW = HERE.parents[1] / 'closeup-cal-review'"),
    ("str(HERE / 'fakehost.py')", "str(REVIEW / 'fakehost.py')"),
    ("if switch == 'off':\n    env['STREHL_SWEEP_EXTEND'] = 'off'",
     "if switch == 'c19off':\n    env.update(STREHL_CAP_WORDS='off', STREHL_REQUEST_QUEUE='off', STREHL_HOLD_LEAVING='off')\n"
     "if switch == 'off':\n    env['STREHL_SWEEP_EXTEND'] = 'off'"),
]
for a, b in subs:
    assert src.count(a) == 1, a
    src = src.replace(a, b)
out = exps / 'integration' / 'c19' / 'drive19.py'
out.write_text(src, encoding='utf-8', newline='\n')
print('wrote', out)
