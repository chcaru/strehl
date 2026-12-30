"""Does a file with layers tell where something lies on this PC? The part that takes paths out, asked alone; and a whole file, searched."""
from common import *
import re
import shutil
from bench import compose, panes, small, stack
P = sys.modules['bench.panes']

print('the part alone')
for line in (r'Owed: read C:\Users\Jo Doe\Pictures\Zq verborgen 7\x.tiff again.', 'Owed: see D:/Zq verborgen 7/x.tiff.', r'Owed: \\server\share\Zq verborgen\a.',
             'Owed: file:///D:/Zq-verborgen/a.tiff.', 'Owed: the stack Zq-verborgen-7.', r'Owed: "D:\Zq, verborgen\a.tiff".'):
    print('  ', repr(line), '->', repr(P._no_path(line)))

print('a render whose record names a file in a switch, as a pane of merges=')
os.environ['BENCH_STORE'] = str(store())
pathlib.Path(os.environ['BENCH_STORE']).mkdir()
home = store() / 'Zq verborgen 7'
small.made(home)
for name in ('layer-off', 'layer-on'):
    f = home / name / 'run.json'
    d = json.loads(f.read_text('utf-8'))
    d['set']['STREHL_WARPMAP'] = str(home / 'maps' / 'x.warpmap.json')
    f.write_text(json.dumps(d), 'utf-8')
S = quiet(stack, str(home))[0]
print('  photograph:', S.name, [bench_label for bench_label in map(lambda p: p.parent.name, S.renders)])
S.master = 'layer-on'
c = quiet(lambda: compose(S, 'a page', S.steps(merges=['layer-off'])))[0]
f = store().with_suffix('.psd')
_, said = quiet(c.write, f)
p = quiet(panes, f)[0]
for q in p:
    print('  ', q.name, '|', q.what)
raw = f.read_bytes().decode('latin-1')
print('  the folder of the shots stands in the file:', len(re.findall('Zq verborgen 7', raw)), 'times; the store:', os.path.basename(os.environ['BENCH_STORE']) in raw)

print('a photograph of one render in a folder with its own name, merges= of an older one')
with pages.at(copy(pages.done('one', WORK / 'ref'))) as _:
    S = quiet(pages.opened)[0]
    print('  label of its master:', sys.modules['bench.photograph'].label(S.master, S))
