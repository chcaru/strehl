"""The guard of a layer, asked in other ways: python round-4-guard.py <strehl-history> <fresh folder>. Made pictures only."""
import json, os, subprocess, sys
from pathlib import Path
import numpy as np, tifffile
WT = next((p for p in Path(__file__).resolve().parents if (p / 'scripts/bench').is_dir()), None) or Path('C:/strehl-scratch/impl/wt/tb-review-p2b')
sys.path.insert(0, str(WT / 'scripts'))
from bench import history as bh                                                             # noqa: E402
OUT = Path(sys.argv[2]).resolve()
PLAIN = {'version': 1, 'global': {k: 0.0 for k in bh.SLIDERS}, 'regions': [],
         'hdr': {'reference_white_nits': 203.0, 'peak_nits': 1000.0, 'quality': 90, 'speed': 6}}


def lay(run, store=None, edits=None):
    run.mkdir(parents=True, exist_ok=True)
    tifffile.imwrite(run / 'made.tiff', np.zeros((200, 300, 3), 'u2') + 9000, photometric='rgb')
    (run / 'made.strehl-edits.json').write_text(json.dumps(PLAIN), 'utf-8')
    bh._write_layer(run / 'px', np.zeros((40, 40, 3), 'f4') + .5, np.ones((40, 40), 'f4'), (20, 30), (300, 200), 0, 'before')
    env = {k: v for k, v in os.environ.items() if k != 'BENCH_STORE'} | {'STREHL_EDIT_HISTORY': 'on'} | ({'BENCH_STORE': str(store)} if store else {})
    edits = edits or str(run / 'made.strehl-edits.json')
    ask = lambda q: json.loads(subprocess.run([sys.argv[1]], text=True, encoding='utf-8', env=env, capture_output=True, input=json.dumps(q)).stdout)
    now = ask({'call': 'begin', 'edits': edits})
    end = {'seen': now['last'], 'seen_check': now['check'], 'from': now['last'], 'from_check': now['check']}
    got = ask({'call': 'layer', 'edits': edits, 'by': {'kind': 'agent', 'name': 'agent r'}, 'file': str(run / 'px'), 'marks': ['drawn'], **end})
    return got.get('refused', 'LAID')[:120]


def word(folder, text='{"format": 1, "settings_number": 2}'):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'strehl-keeps.json').write_text(text, 'utf-8')


print('no word                                  ', lay(OUT / 'a/run'))
print('BENCH_STORE is a folder ABOVE the library', lay(OUT / 'b/run', store=OUT))
word(OUT / 'c')
print('the word in the root, two folders up     ', lay(OUT / 'c/run/session-output'))
print('the same, the path in capitals           ', lay(OUT / 'c/run2', edits=str(OUT / 'c/run2/made.strehl-edits.json').upper()))
word(OUT / 'd'); word(OUT / 'd/old', '{"settings_number": 1}')
print('a nearer folder says 1                   ', lay(OUT / 'd/old/run'))
for text in ('{"settings_number": "2"}', '{"settings_number": 2.0}', '{"settings_number": -2}', '[2]', ''):
    word(OUT / 'e', text)
    print(f'the word is {text!r:29}', lay(OUT / 'e/run'))
