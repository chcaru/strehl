"""qf-specks: the finished pictures, and where a sensor site lands in them."""
import pathlib
import re
import struct
import sys
import imagecodecs
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import sp

I = 'C:/strehl-scratch/impl/'
P = 'D:/edited/macro/insects/'
CFG = {
    'weevil': dict(master=I + 'restack/glitter-weevil/master.tiff', log=I + 'restack/glitter-weevil/render.log', map=I + 'qf-restack/work/gw/stack-1795460665629-8651-9a29f3e201abfb2b.warpmap.txt',
                   hdr=P + 'glitter-weevil-result-HDR (4).avif', web=P + 'glitter-weevil-result-Web (5).avif'),
    'scarab': dict(master=I + 'restack/green-scarab/master.tiff', log=I + 'restack/green-scarab/render.log', map=I + 'qf-restack/work/gs/stack-1796268703331-23913-61270763f2a1c311.warpmap.txt',
                   hdr=P + 'green-scarab-result-HDR (2).avif', web=P + 'green-scarab-result-Web (2).avif'),
    'night11': dict(master=I + 'qf-review-step34/runs/s17-s4/master.tiff', log=I + 'qf-review-step34/runs/s17-s4/render.log', map=I + 'qf-review-step34/work/s17-s4/stack-1797591159745-115392-907f1f85f9cc370d.warpmap.txt',
                    hdr=I + 'qf-specks/out/night11-hdr.avif', web=I + 'qf-specks/out/night11-web.avif'),
    'survey': dict(master=I + 'qf-closeupp0/runs/svpf/master.tiff', log=I + 'qf-closeupp0/runs/svpf/render.log', map='C:/strehl-scratch/impl/qf-closeupp0/work/svpf/svp-0f11fd32a7f0b972.warpmap.txt',
                   hdr=I + 'qf-specks/out/survey-hdr.avif', web=I + 'qf-specks/out/survey-web.avif'),
}


def nits(p):
    """An HDR (PQ) AVIF as Rec.2020 light in nits, float32."""
    a = imagecodecs.avif_decode(open(p, 'rb').read())[..., :3]
    e = np.arange(1024) / 1023.0
    x = np.maximum(e, 0) ** (1 / 78.84375)
    t = 10000 * (np.maximum(x - 0.8359375, 0) / (18.8515625 - 18.6875 * x)) ** (1 / 0.1593017578125)
    return t.astype(np.float32)[a]


LUMA = np.array([0.2627, 0.6780, 0.0593], np.float32)


class Place:
    def __init__(self, name):
        c = CFG[name]
        t = open(c['log'], encoding='utf-8', errors='replace').read()
        self.cover = float(re.findall(r'field of view scaled to ([0-9.]+)', t)[-1])
        self.m = {}
        for line in open(c['map'], encoding='utf-8'):
            q = re.match(r'^(\d+) placed ([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16})', line)
            if q:
                v = [struct.unpack('>d', bytes.fromhex(q.group(i)))[0] for i in range(2, 6)]
                self.m[int(q.group(1))] = (complex(v[0], v[1]), complex(v[2], v[3]))

    def to_sensor(self, k, X, Y):
        a, b = self.m[k]
        z = a * self.cover * (((X + .5) - sp.W / 2) / 2 + 1j * ((Y + .5) - sp.H / 2) / 2) + b
        return 2 * z.real + sp.W / 2 - .5, 2 * z.imag + sp.H / 2 - .5

    def to_master(self, k, member, x, y):
        """Sensor site of a member (its scene point on member 0's lattice is q + s) to master px."""
        a, b = self.m[k]
        sy, sx = sp.SEQ[member]
        z = ((x + sx + .5 - sp.W / 2) / 2 + 1j * (y + sy + .5 - sp.H / 2) / 2 - b) / a / self.cover
        return 2 * z.real + sp.W / 2 - .5, 2 * z.imag + sp.H / 2 - .5
