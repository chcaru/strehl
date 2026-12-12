"""Review of lane restore-gear: what the design does with a given cutoff and blend transfer (the lane's offline tool,
`restore-gear-probe gear`, strehl-core's own functions; spectra from the stack's own usable tiles).

  python designs.py <tool exe> <probe dir> > designs.txt

1. The shipped default's blend bias: each rich f/8 stack's design with its own used cutoff and (a) the blend
   transfer as the engine measures it, (b) the blend at 1. Green gain at 0.2 / 0.3 / 0.4, target sigma, designed rise.
2. B5 under windows-first (b5-C, the spectra of the ceiling's arms): the lane's D (joint-fit gear value 0.469,
   blend 1.076), the lane's cl (0.399), the recommendation as stated (green's own-fit gear value 0.437, blend 1)
   and its cutoff with D's blend, and the sweep-DERIVED physical cutoff (0.41, 0.43; restoration.md 3.6).
"""
import json
import subprocess
import sys

TOOL, PR = sys.argv[1], sys.argv[2]


def run(probe, cut, blend):
    out = subprocess.run([TOOL, 'gear', '%s/%s.json' % (PR, probe), '--cutoff', str(cut), '--blend', blend],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out.splitlines()[0])


def own(probe):
    out = subprocess.run([TOOL, 'own', '%s/%s.json' % (PR, probe)], capture_output=True, text=True,
                         check=True).stdout
    return json.loads(out.splitlines()[0])


def fmt(r):
    g = r['gain_g']
    return 'gain 0.2/0.3/0.4 %s; sigma %.2f; rise x%.2f%s' % (
        '/'.join('%.2f' % x for x in g) if g else '-', r['sigma'] or 0, r['rise'] or 0,
        '' if r['within'] else ' (over budget, widest target)')


def main():
    print('== 1. own cutoff; blend as measured against blend 1')
    for p in ('prod-A', 'b1-A', 'b5-A', 'b6-A', 'g-A', 'held-A', 'bf-A'):
        o = own(p)
        cut = o['cutoff_g']
        if cut is None:
            continue
        b = '%.4f,%.4f,%.4f' % (o['blend_r02'], o['blend_g'][0], o['blend_b02'])
        print('%-7s cutoff %.3f blend R/G/B %s (flat at its 0.2 value)' % (p, cut, b))
        print('   as measured (0.2 value held flat): %s' % fmt(run(p, cut, b)))
        print('   blend 1:                           %s' % fmt(run(p, cut, '1,1,1')))
        print('   engine design on all tiles:        %s' % fmt(o))
    print('\n== 2. B5 windows-first spectra (b5-C): the ceiling\'s arms and the recommendation')
    arms = [('D, lane gear pins', 0.4693, '1.0795,1.0763,1.0635'), ('cl, lane 15 % low', 0.3989, '1.0795,1.0763,1.0635'),
            ('G, green own-fit gear value, blend 1', 0.437, '1,1,1'),
            ('Gb, green own-fit gear value, D blend', 0.437, '1.0795,1.0763,1.0635'),
            ('physical 0.43 (DERIVED), blend 1', 0.43, '1,1,1'), ('physical 0.41 (DERIVED), blend 1', 0.41, '1,1,1')]
    for name, cut, b in arms:
        print('%-40s %s' % (name, fmt(run('b5-C', cut, b))))


if __name__ == '__main__':
    main()
