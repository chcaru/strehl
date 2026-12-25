"""`whole.py looks` on two made pairs, by their real log lines: one that it must call the same, one that it must call different; and each judged part wrong by itself.
    python -B looks-test.py          under a second; no program is run, no picture read"""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
KEY = 'background %s %% of the frame, median luminance 0.0055; threshold 0.0046, feather 1 stop'
OFF = 'not applied: the background region has no block inside it (STREHL_TONE_GROUND=key)'


def log(form, white, limit, key, black='-0.00000', contrast='0.55', knee='not needed'):
    return ''.join(x + '\n' for x in (['second read     : the 24 planes once more'] if form else []) + [
        'tone            : black 0.00000, white 9.00000 (linear), contrast 0.55',                                  # the preview's: not the picture's
        'tone            : black %s, white %s (linear), contrast %s' % (black, white, contrast), 'tone ground key : ' + key,
        'gamut           : knee %s (limit %s, the p99.9 distance below the largest channel over 309405 visible samples; threshold 0.8)' % (knee, limit),
        'glint layer     : 23 frames; %d core samples' % (44 if form else 29)])


def said(unset, form):
    with tempfile.TemporaryDirectory() as d:
        program = pathlib.Path(d) / 'program'
        program.write_bytes(b'a program')
        for name, text in (('unset', unset), ('form', form)):
            at = pathlib.Path(d) / 'renders/green-scarab' / name
            at.mkdir(parents=True)
            (at / 'render.log').write_text(text, 'utf-8')
            (at / 'run.json').write_text(json.dumps({'key': {'program': hashlib.sha256(b'a program').hexdigest()}}), 'utf-8')
        done = subprocess.run([sys.executable, '-B', HERE / 'whole.py', program, 'scarab', 'looks'], env=os.environ | {'WHOLE_TRY': d}, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip().splitlines()[-1]


same = 'the two were given one look'
short = log(False, '0.54671', '0.330', KEY % 35.9)
# The made stack with one short exposure: white 0.2 % apart, the counts and limits differ, as they do between any two pictures.
assert said(short, log(True, '0.54560', '0.327', KEY % 28.4)).startswith(same)
# The one with two bright plates: white and knee the same to the figure, but the ground key fell off.
assert 'DIFFERENT LOOKS (ground key)' in said(log(False, '11.51244', '0.571', KEY % 33.4), log(True, '11.51244', '0.427', OFF))
for part, wrong in {'white point': dict(white='0.55300'), 'black point': dict(black='-0.00020'), 'contrast': dict(contrast='0.60'), 'knee': dict(knee='on', limit='1.199')}.items():
    assert 'DIFFERENT LOOKS (%s)' % part in said(short, log(True, **(dict(white='0.54671', limit='0.330', key=KEY % 35.9) | wrong))), part
SHOULDER, BODY = '0.55, highlight shoulder from 0.80', ', body placed at 0.1800 with compression above it (b %s; white before 0.54671; black on the ground, before 0.00000)'
plain, bent = (log(False, '0.54671', '0.330', KEY % 35.9, contrast=SHOULDER + x) for x in ('', BODY % '1.2000'))
for first, contrast, want in ((plain, SHOULDER, same), (short, SHOULDER, 'highlight shoulder'), (plain, '0.55, highlight shoulder from 0.75', 'highlight shoulder'),
                              (bent, SHOULDER + BODY % '1.2060', same), (plain, SHOULDER + BODY % '1.2000', 'body'), (bent, SHOULDER + BODY % '1.3000', 'body')):
    last = said(first, log(True, '0.54671', '0.330', KEY % 35.9, contrast=contrast))
    assert last.startswith(same) if want == same else 'DIFFERENT LOOKS (%s)' % want in last, (contrast, last)
assert said(short, log(True, '0.55200', '0.330', KEY % 35.9)).startswith(same)                                    # 0.97 %: inside
print('looks: one pair the same, one different, and each part by itself: as they must be')
