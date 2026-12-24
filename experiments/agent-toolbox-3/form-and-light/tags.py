"""Pages and tags of the TIFFs named on the command line."""
import sys

import tifffile

for p in sys.argv[1:]:
    t = tifffile.TiffFile(p)
    print(p, [(q.shape, str(q.dtype), int(q.compression)) for q in t.pages])
    for g in t.pages[0].tags.values():
        print('  ', g.code, g.name, str(g.value)[:100])
