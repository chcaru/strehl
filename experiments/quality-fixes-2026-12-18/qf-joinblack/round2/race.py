"""Short renders of a made stack on the card, one program after the other in turn: how many stop with "GPU upload buffer was not re-mapped" or "GPU admission maps: a copy did not finish", and whether all that end write the same bytes.
    python -B race.py <times> <folder of a made stack> <program> <program> ..."""
import collections
import hashlib
import os
import pathlib
import subprocess
import sys
import tempfile

times, stack, *programs = sys.argv[1:]
stack = pathlib.Path(stack)
stops, bytes_ = collections.Counter(), collections.defaultdict(set)
names = {p: subprocess.run([p, '--version'], capture_output=True, text=True).stdout.split('(')[1].split(')')[0] for p in programs}
for k in range(int(times)):
    for p in programs:
        with tempfile.TemporaryDirectory() as d:
            env = {a: v for a, v in os.environ.items() if not a.startswith('STREHL_')}
            env |= {'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_GPU_FOLD': 'on', 'LOCALAPPDATA': d, 'STREHL_CACHE_DIR': d + '/cache', 'STREHL_WARPMAP': str(stack / 'map.txt')}
            done = subprocess.run([p, 'stack', str(stack / 'made'), '--merge', 'pyramid', '--srgb', '--out', d + '/photo.tiff', '--linear-master', d + '/master.tiff'], env=env, capture_output=True)
            said = done.stderr.decode('utf-8', 'replace')
            if done.returncode:
                assert 'GPU upload buffer was not re-mapped' in said or 'a copy did not finish' in said, said[-1500:]
                stops[p] += 1
            else:
                assert 'ON, ' in said, 'not on the card'
                bytes_[p].add(hashlib.sha256(b''.join(pathlib.Path(d, n).read_bytes().replace(names[p].encode(), b'') for n in ('photo.tiff', 'master.tiff'))).hexdigest()[:16])
    if (k + 1) % 10 == 0:
        print(k + 1, 'each;', {names[p]: '%d stopped' % stops[p] for p in programs}, flush=True)
for p in programs:
    print(names[p], '%d renders, %d stopped; bytes %s' % (int(times), stops[p], sorted(bytes_[p])))
sys.exit(stops[programs[-1]])
