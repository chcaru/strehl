"""Second look: the mended program in my kept windows, and what the switch refuses there: python -B win2.py <off|on>"""
import sys
which = sys.argv[1]; NEW = r'G:\strehl-work\tb-review-engine-recipe\bin\strehl-c8fe5f8d3.exe'
src = open('G:/strehl-work/tb-review-engine-recipe/win.py').read()
def under(exe, tag, what):
    sys.argv = ['win.py', exe, tag, what]; exec(src, globals())
if which == 'off':
    MAINX = r'G:\strehl-work\help-run\bin\strehl-main-6fb285dc6.exe'
    for tag, exe in (('main3', MAINX), ('new3', NEW)):
        for what in ('off', 'off2'): under(exe, tag, what)
    a, b, old = (json.loads((G/f'out/{t}.json').read_text()) for t in ('main3', 'new3', 'main'))
    print('cases', len(a), 'the same:', sum(a[k] == b[k] for k in a), 'apart:', [k for k in a if a[k] != b[k]], '| card = processor:', all(b[k][:2] == b[k.replace('card', 'processor')][:2] for k in b if k.endswith('card')), '| as in the first look:', all(a[k] == old[k] for k in old if k in a))
else:
    under(NEW, 'on3', 'none')
    O = G/'out'; own = str(KEPT/OF['scarab-3']/'finish.json'); base = place('scarab-3').recipe; R = json.loads(open(own).read())
    def put(name, r): (O/name).write_text(json.dumps(r)); return str(O/name)
    K = R['restoration']['Kernels']
    skew = json.loads(json.dumps(R)); skew['restoration']['Kernels'][1]['taps'][0] += 1e-3; skew['restoration']['Kernels'][1]['taps'][1] -= 1e-3
    lifted = json.loads(json.dumps(R)); t = [0.] * 81; t[40] = 12.; 
    for i in range(81): t[i] -= 11 / 81
    lifted['restoration']['Kernels'][0] = {'radius': 4, 'taps': t}
    flat = json.loads(json.dumps(R)); flat['restoration']['Kernels'][0] = {'radius': 4, 'taps': [1 / 81] * 81}
    for on in ('card', 'processor'):
        go(f'own back {on}', 'scarab-3', base | {FROM: own}, on=on); go(f'swapped {on}', 'scarab-3', base | {FROM: str(O/'swapped.json')}, on=on)
    for n in ('scaled', 'torn', 'none', 'two', 'older', 'nan', 'cut', 'empty', 'other'): go(f'file {n}', 'scarab-3', base | {FROM: str(O/f'{n}.json')})
    go('file skew', 'scarab-3', base | {FROM: put('skew.json', skew)}); go('file lifted 12', 'scarab-3', base | {FROM: put('lifted.json', lifted)})
    go('file a flat blur', 'scarab-3', base | {FROM: put('flat.json', flat)})
    go('folder', 'scarab-3', base | {FROM: str(O)}); go('gone', 'scarab-3', base | {FROM: 'G:/nowhere.json'}); go('empty word', 'scarab-3', base | {FROM: ''})
    go('two older ones, as they lie', 'scarab-2', ONE | {FROM: own})
    R2 = json.loads((KEPT/OF['scarab-2']/'finish.json').read_text()); word = 'the green scarab'
    a, b = put('a-named.json', R | {'files': word}), put('b-named.json', R2 | {'files': word})
    go('a copy of the file alone', 'scarab-2', ONE | {FROM: a}); go('a copy of the window alone', 'scarab-2', ONE | {FROM: own}, measured=b)
    for on in ('card', 'processor'): go(f'the advice followed {on}', 'scarab-2', ONE | {FROM: a}, measured=b, on=on)
    go('the window as before', 'scarab-2', ONE)
    go('beetle, the scarabs file by a false word', 'beetle', None, measured=str(O/'lent.json'))
    first = json.loads((G/'out/on.json').read_text())
    print('as in the first look:', {k: OUT[k][:2] == first[k2][:2] for k, k2 in (('own back card', 'own back card'), ('own back processor', 'own back processor'), ('swapped card', 'swapped card'), ('the advice followed card', 'scarab-2 one, scarab-3s card'), ('the advice followed processor', 'scarab-2 one, scarab-3s processor'))})
