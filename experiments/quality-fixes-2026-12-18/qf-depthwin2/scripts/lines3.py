"""qf-depthwin2: one row of development numbers per arm, from judge/<arm>.txt and judge/<arm>-c.txt.

    python -I lines3.py <arm> [...]
"""
import re
import sys

J = 'C:/strehl-scratch/impl/qf-depthwin2/judge/'


def g(pat, s, k=1, d='-'):
    m = re.search(pat, s, re.S)
    return m.group(k) if m else d


def main():
    print('%-26s %5s %5s %6s %8s %8s %8s %5s %6s %6s %6s %6s %5s' % (
        'arm', 'glare', 'L2p5', 'L2bneg', '3b mag', '5 blue', '5 mag', 'L6', 'L6msk', 'n p90', 'in p90', 'S1 p90', 'holes'))
    for a in sys.argv[1:]:
        try:
            s = open(J + a + '.txt').read()
            c = open(J + a + '-c.txt').read()
        except OSError:
            print('%-26s (no judge yet)' % a)
            continue
        glare = g(r'-- 10 glare set.*?over today ([\d.]+)', s)
        l2 = g(r'-- 2 fused glints.*?peak ratio p5 ([\d.]+)', s)
        l2b = g(r'negative channel: n \d+; peak ratio p5 [\d.]+ p50 [\d.]+; under 0.8 ([\d.]+)', c)
        mag3b = g(r'-- 3b strict magenta\n.*?components of 4 px or more (\d+) \(largest (\d+)\)', s)
        mag3b += '(' + g(r'-- 3b strict magenta\n.*?components of 4 px or more \d+ \(largest (\d+)\)', s) + ')'
        sec5 = s.split('-- 5 deep blue near glints', 1)[-1]
        mag5 = g(r'magenta:.*?components of 4 px or more (\d+) \(largest (\d+)\)', sec5)
        mag5 += '(' + g(r'magenta:.*?components of 4 px or more \d+ \(largest (\d+)\)', sec5) + ')'
        blue5 = g(r'deep blue:.*?components of 4 px or more (\d+) \(largest (\d+)\)', sec5)
        blue5 += '(' + g(r'deep blue:.*?components of 4 px or more \d+ \(largest (\d+)\)', sec5) + ')'
        l6 = g(r'tiles under 0.85 in either band: (\d+)', s)
        l6m = g(r'masked: .*?under 0.85 (\d+)', c)
        n90 = g(r'noise: smoothest lit tenth \d+ tiles, band-1 ratio median [\d.]+ p90 ([\d.]+)', s)
        acts = c.split('mask-acts (inmask)', 1)[-1]
        in90 = g(r'inside the mask: smooth tiles \d+; band-1 ratio median [\d.]+ p90 ([\d.]+); over 2: (\d+)', acts)
        in90 += '/' + g(r'inside the mask: smooth tiles \d+; band-1 ratio median [\d.]+ p90 [\d.]+; over 2: (\d+)', acts)
        s1 = g(r'-- S1 seam on mask-acts.*?ratio p50 [\d.]+ p90 ([\d.]+)', c)
        holes = g(r'holes .*?components of 4 px or more: (\d+)', s)
        print('%-26s %5s %5s %6s %8s %8s %8s %5s %6s %6s %6s %6s %5s' % (
            a, glare, l2, l2b, mag3b, blue5, mag5, l6, l6m, n90, in90, s1, holes))


if __name__ == '__main__':
    main()
