"""The switch on, in kept windows of the green scarab, and the reach test my own way: python -B on.py"""
import sys
sys.argv = [sys.argv[0], r'G:\strehl-work\tb-review-engine-recipe\bin\strehl-0a1d03718.exe', 'on', 'none']
exec(open('G:/strehl-work/tb-review-engine-recipe/win.py').read())
import cv2
REC = {n: KEPT / OF[n] / 'finish.json' for n in ('scarab-3', 'scarab-2')}
R = json.loads(REC['scarab-3'].read_text()); K = R['restoration']['Kernels']
def put(name, change):
    r = json.loads(json.dumps(R)); r = change(r) or r; f = G / 'out' / name; f.write_text(r if isinstance(r, str) else json.dumps(r)); return str(f)
def swap(r): k = r['restoration']['Kernels']; k[0], k[2] = k[2], k[0]
def scale(r):
    for k in r['restoration']['Kernels']: k['taps'] = [5 * t for t in k['taps']]
def torn(r): r['restoration']['Kernels'][1]['taps'].pop()
def big(r): r['restoration']['Kernels'][0] = {'radius': 200, 'taps': [1 / 401 ** 2] * 401 ** 2}
def files(r): r['files'] = 'ab' * 32
def off(r): r['restoration'] = 'NotApplied'
def two(r): r['restoration']['Kernels'].pop()
def old(r): del r['subject']
def nan(r): r['restoration']['Kernels'][0]['taps'][0] = 1e39
F = dict(swapped=put('swapped.json', swap), scaled=put('scaled.json', scale), torn=put('torn.json', torn), other=put('other.json', files), none=put('none.json', off), two=put('two.json', two), older=put('older.json', old), nan=put('nan.json', nan),
         cut=put('cut.json', lambda r: json.dumps(r)[:4000]), empty=put('empty.json', lambda r: ' '), folder=str(G / 'out'), gone='G:/nowhere.json')
own = str(REC['scarab-3']); L = {'STREHL_GLINT_LAYER': 'off'}
base = place('scarab-3').recipe
for on in ('card', 'processor'):
    go(f'own back {on}', 'scarab-3', base | {FROM: own}, on=on)
    go(f'pits own back {on}', 'scarab-3', PITS | {FROM: own}, on=on)
    go(f'layer off {on}', 'scarab-3', base | L, on=on)
    go(f'layer off own back {on}', 'scarab-3', base | L | {FROM: own}, on=on)
    go(f'swapped {on}', 'scarab-3', base | {FROM: F['swapped']}, on=on)
    go(f'scarab-2 one, scarab-3s {on}', 'scarab-2', ONE | {FROM: own}, on=on)
for n in ('scaled', 'torn', 'other', 'none', 'two', 'older', 'nan', 'cut', 'empty', 'folder', 'gone'):
    go(f'file {n}', 'scarab-3', base | {FROM: F[n]})
go('empty word', 'scarab-3', base | {FROM: ''})
