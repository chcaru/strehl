"""Review of round 14: planted smears in the owner's most one-directional still stacks, through the report's rule.

  python rb_plants14.py <codec exe> <out.json> <capture folder>=<journal.jsonl.gz> [...]

For each capture (read only): 16 consecutive judged base four-shot planes from the middle of the stack (judged by the
lane's replay journal). Every member of those groups is measured by the lane's own measure (`fb_measure.measure`,
FB_HALF=1); in each group one member (1, 2, 3, 4 in turn) is also planted with a box smear along y of 0.5, 1, 2, 4
and 8 photosites by the lane's own `fb_measure.plant_one` (every colour lattice, the removed noise put back by the
ISO 100 model). The lane's detector (`fb_detect.detector`, rule 2: s < 0.94 and anisotropy < 0.96) then judges each
group with the planted member in place of its real self. Printed: groups with a flagged member, of 16, unplanted and
at each length; that share is what the report's long-band line (half) reads on a 16-plane stack.
What a plant cannot show: real motion is not a box convolution of one member, and a shake moves all four members
by different amounts (round 1's caveat).
"""
import gzip
import json
import os
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = pathlib.Path(__file__).resolve()
LANE = HERE.parents[2] / 'frame-blur' / 'scripts'
LENGTHS = [0.5, 1.0, 2.0, 4.0, 8.0]
MYTMP = 'C:/strehl-scratch/impl/review-blur/tmp'


def init():
    os.environ['FB_HALF'] = '1'
    sys.path.insert(0, str(HERE.parents[1] / 'restore-gear'))
    sys.path.insert(0, str(LANE))
    import fb_measure
    fb_measure.TMP = pathlib.Path(MYTMP)


def measure_one(args):
    codec, path = args
    import fb_measure
    import tempfile
    with tempfile.TemporaryDirectory(dir=MYTMP) as td:
        arw = fb_measure.restore(codec, path, td)
        r = fb_measure.measure(arw)
        arw.unlink()
    return path, r


def plant(args):
    codec, path, seed = args
    import fb_measure
    return fb_measure.plant_one((codec, path, LENGTHS, 'box', seed))


def main():
    codec, outp = sys.argv[1], pathlib.Path(sys.argv[2])
    pathlib.Path(MYTMP).mkdir(parents=True, exist_ok=True)
    init()
    import fb_detect
    result = {}
    for spec in sys.argv[3:]:
        folder, journal = spec.split('=', 1)
        folder = pathlib.Path(folder)
        lines = {}
        for l in gzip.open(journal, 'rt'):
            if l.strip():
                v = json.loads(l)
                if v.get('tier', 'base') == 'base' and v.get('members') == 4 and 'flagged' in (v.get('smear') or {}):
                    lines[v['plane']] = v
        planes = sorted(lines)
        mid = len(planes) // 2
        pick = planes[max(0, mid - 8):max(0, mid - 8) + 16]
        jobs, plants = [], []
        for k, p in enumerate(pick):
            names = lines[p]['names']
            for n in names:
                jobs.append((codec, str(folder / (n + '.straw'))))
            plants.append((codec, str(folder / (names[k % 4] + '.straw')), 4000 + k))
        with ProcessPoolExecutor(max_workers=4, initializer=init) as ex:
            meas = dict(ex.map(measure_one, jobs))
            planted = dict(ex.map(plant, plants))
        counts = {'unplanted': 0}
        counts.update({str(L): 0 for L in LENGTHS})
        smin = {}
        for k, p in enumerate(pick):
            names = lines[p]['names']
            mem = [dict(meas[str(folder / (n + '.straw'))], member=i + 1) for i, n in enumerate(names)]
            d = fb_detect.detector(mem, 'sec')
            counts['unplanted'] += d is not None and any(s < 0.94 and a < 0.96 for s, a in zip(d['s'], d['aniso']))
            j = k % 4
            for r in planted[str(folder / (names[j] + '.straw'))]:
                m2 = [dict(x) for x in mem]
                for key in ('sec', 'clip'):
                    m2[j][key] = r[key]
                d2 = fb_detect.detector(m2, 'sec')
                flag = d2 is not None and any(s < 0.94 and a < 0.96 for s, a in zip(d2['s'], d2['aniso']))
                counts[str(r['length'])] += flag
                smin.setdefault(str(r['length']), []).append(None if d2 is None else round(d2['s'][j], 3))
        result[folder.name] = dict(planes=pick, groups=len(pick), flagged_groups=counts, planted_member_scores=smin)
        print(folder.name, json.dumps(counts), flush=True)
    outp.write_text(json.dumps(result, indent=1))


if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    main()
