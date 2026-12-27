"""The owner's chosen finish on the trial mix, or on the final one: python -B finish-trial.py <folder of the mix> <out.tif> [answers.json]     answers: {"let": {place: reason}, "take": {place: reason}}
Without answers it prints what `remake` asks, and the sheets to look at."""
from base import *
import json
folder, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); say = json.loads(pathlib.Path(sys.argv[3]).read_text('utf-8')) if len(sys.argv) > 3 else {}
if 'TRIAL' not in out.name and '\nruled = ' not in (folder / 'master.tiff.made.toml').read_text('utf-8'): raise SystemExit('the name must say TRIAL')
try:
    r = bench.remake('green-scarab-a2', on=bench.stack(str(folder / 'master.tiff')), out=out, **say); print('frame', r.record['frame'], 'files', r.files)
except bench.shelf.Refused as e:
    print(type(e).__name__, e); [print(k, ':', v) for k, v in getattr(e, 'asks', {}).items()]; print(getattr(e, 'sheets', ''))
