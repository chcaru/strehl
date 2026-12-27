import re, pathlib, json, tifffile
def gather():
    """names of folders in anything that lies beside the masters and windows; never printed"""
    out = {}
    W = pathlib.Path('G:/strehl-work')
    files = [*W.glob('qf-pitcard/whole/*/run.json'), *W.glob('qf-pitcard/whole/*/render.log'), *W.glob('qf-pitcard/whole/*/*.json'), *W.glob('tb3-window/store3/**/*.json'), *W.glob('qf-pitcard/**/stacks.json'), *W.glob('qf-pitcard/whole/*.py')]
    texts = {}
    for f in files:
        with open(f, encoding='utf-8', errors='replace') as h: texts[f] = h.read(3_000_000)
    for m in W.glob('qf-pitcard/whole/*/master.tiff'):
        with tifffile.TiffFile(m) as t:
            texts[m] = str(t.pages[0].tags['ImageDescription'].value)
    for f, t in texts.items():
        for p in re.findall(r'[A-Za-z]:(?:\\\\|\\|/)[^"\'\n<>|*?]+', t):
            for n in re.split(r'[\\/]+', p)[1:]:
                out.setdefault(n.strip(), set()).add(f.parent.name + '/' + f.name)
    return out
shape = lambda n: re.sub('[A-Za-z]', 'a', re.sub(r'\d', '9', n))
if __name__ == '__main__':
    g = gather(); print(len(g))
    for n, w in sorted(g.items(), key=lambda t: len(t[1]))[:60]:
        print(shape(n)[:50], len(w), sorted(w)[:2])
