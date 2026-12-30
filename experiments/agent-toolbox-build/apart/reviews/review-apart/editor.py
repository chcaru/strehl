"""What an editor with layers writes into a layer's record beside its dots, planted in the bench's own file: does panes see it, does against tell it?
The keys are those of the published layout. The same files are given to psd-tools where it is installed."""
from common import *
import struct
from bench import compose, panes, psd, stack
if os.environ.get('PSD_TOOLS'):
    sys.path.append(os.environ['PSD_TOOLS'])

os.environ['BENCH_STORE'] = str(store())
pathlib.Path(os.environ['BENCH_STORE']).mkdir()
S = quiet(stack, 'made')[0]
with quiet(lambda: compose(S, 'plate', page=(120, 110)))[0] as c:
    quiet(c.pane, 'beetle', S, box=(30, 6, 60, 90))
    quiet(c.pane, 'mirror', 'violet mirror', on='beetle', at=(380, 420), source='seen')
real_block, more = psd._block, {}


def block(key, data):
    """After the layer's own name, one block more."""
    out = real_block(key, data)
    return out + more['it'] if key == b'luni' and 'it' in more and 'mirror'.encode('utf-16-be') in data else out


plants = {'nothing': b'', 'fill opacity 30 in 100 (iOpa)': real_block(b'iOpa', bytes([76, 0, 0, 0])),
          'effects, old key (lfx2)': real_block(b'lfx2', b'\0' * 16), 'effects, newer key (lmfx)': real_block(b'lmfx', b'\0' * 16),
          'effects, newer key (lfxs)': real_block(b'lfxs', b'\0' * 16),
          'a vector mask (vmsk)': real_block(b'vmsk', struct.pack('>II', 3, 0) + b'\0' * 28), 'a vector mask, newer key (vsms)': real_block(b'vsms', struct.pack('>II', 3, 0) + b'\0' * 28),
          'a curve that is laid on all below (curv)': real_block(b'curv', b'\0' * 8), 'brightness (brit)': real_block(b'brit', b'\0' * 8),
          'a colour that fills it (SoCo)': real_block(b'SoCo', b'\0' * 8)}
psd._block = block
for what, more['it'] in plants.items():
    f = store().with_suffix('.psd')
    quiet(c.write, f, bits=8)
    p = quiet(panes, f)[0]
    print(f'{what}: .odd {p["mirror"].odd}; against {list(quiet(p.against, c)[0])}')
    try:
        from psd_tools import PSDImage
        q = [q for q in PSDImage.open(f).descendants() if q.name == 'mirror'][0]
        print('    psd-tools: fill opacity', getattr(q, 'fill_opacity', None) or q.tagged_blocks.get_data('BLEND_FILL_OPACITY', None), 'kind', q.kind, 'effects', q.has_effects(), 'vector mask', q.has_vector_mask())
    except ImportError as why:
        print('    ', why)
    except Exception as why:                        # noqa: BLE001
        print('    psd-tools:', type(why).__name__, why)
del more['it']
print('a flat picture that is another one, the layers as they were')
f = store().with_suffix('.psd')
quiet(c.write, f, bits=8)
b = bytearray(f.read_bytes())
b[-5000:] = bytes(255 - v for v in b[-5000:])
f.write_bytes(b)
print('  against', list(quiet(quiet(panes, f)[0].against, c)[0]))
print('a layer that claims to be 40,000 x 40,000 dots, or two thousand million')
for side in (40_000, 2_000_000_000):
    a = np.zeros((2, 2, 4), np.uint8)
    f = store().with_suffix('.psd')
    psd.write(f, a[..., :3], [psd.Layer('a', lambda: (0, 0, a))], dots=10, icc=b'', xmp=b'', spare=io.BytesIO())
    b = f.read_bytes()
    i = b.index(struct.pack('>4iH', 0, 0, 2, 2, 4))
    f.write_bytes(b[:i] + struct.pack('>4i', 0, 0, side, side) + b[i + 16:])
    tried(f'{side}: opened and shown', lambda: repr(quiet(panes, f)[0]))
    tried(f'{side}: its dots', lambda: quiet(panes, f)[0][0].dots.shape)
