import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# spell.py: words that must be refused before a row starts, on the newer merge, which was asked 31 places
import io, contextlib, os, pathlib, json
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-finish\scripts'); sys.dont_write_bytecode = True
import bench; R = sys.modules['bench.remake']; B = 'G:/strehl-work/tb-review-finish/'
S = {n: bench.stack(m) for n, m in (('newer', 'G:/strehl-work/qf-pitcard/whole/scarab-cure3/master.tiff'), ('chosen', 'G:/strehl-work/qf-pitcard/whole/scarab-unset/master.tiff'), ('never', B + 'news/merges/other/master.tiff'))}
W = 'a reason'; T = [
 ('newer', {'outline 4472,6889': W}, {}), ('newer', {'outline 4472,6888,45': W}, {}), ('newer', {' outline 4472,6888': W}, {}), ('newer', {'outline 4472,6888 ': W}, {}),
 ('newer', {'outline 4472,6888\n': W}, {}), ('newer', {'Outline 4472,6888': W}, {}), ('newer', {'outline 04472,6888': W}, {}), ('newer', {'outline \u0664472,6888': W}, {}),
 ('newer', {'outline  4472,6888': W}, {}), ('newer', {'outline': W}, {}), ('newer', {}, {'crumb': W}), ('newer', {}, {'*': W}), ('newer', {'missing 2381,657': W}, {}),
 ('newer', {'source 1182,6040': W}, {}), ('newer', {'crumb 4472,6888': W}, {}), ('newer', {('outline', 4472, 6888): W}, {}), ('newer', {'outline 4472,6888': ' '}, {}),
 ('newer', {'outline 4472,6888': W}, {'outline 4472,6888': W}), ('newer', {'outline 4472,6888': W, 'outline 1,1': W}, {'outline': W}),
 ('chosen', {}, {'outline': W}), ('chosen', {'outline 4472,6888': W}, {}), ('never', {}, {'outline': W}), ('never', {'source 1182,6040': W}, {})]
for m, let, take in T:
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said): bench.remake('green-scarab-a2', on=S[m], out=B + 'out/spell/a.tif', let=let, take=take)
        got = 'WENT THROUGH'
    except R.Asks: got = 'ASKED, ran'
    except Exception as why: got = f'{type(why).__name__}: {str(why)[:90]}'
    print(m, ascii(let), ascii(take), '->', got.replace('\n', ' '), '| rows run', said.getvalue().count(' ...'))
