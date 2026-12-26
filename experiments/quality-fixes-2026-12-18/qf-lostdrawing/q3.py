"""Question 3 at one place: who wins at each size, by how much, and is there a tie at the weights' ceiling.
    python -B q3.py <subject> x y [half of the square] [the sharp plane] [half of the piece]
For each size of detail, over the square: the light it adds in the merge and in the sharp plane, the planes that give it, the logarithm of
the weight before its ceiling of 80 (power times ln of evidence), and how many planes stand at the ceiling."""
from common import *
from bench.replay import _smooth, _ln, reduce, gaussian, differences, expand, GATE, SNR, F

CEILING = 80.


def bare(p, m):
    """ln of each plane's weight before the engine holds it between -60 and 80, by size: [plane, i, j], lying."""
    out = [np.empty((m.n, *s), F) for s in m.shapes[:m.bands]]

    def work(q):
        data = p._read(q)
        beta = m._beta(q)
        light, noise, evidence, given = gaussian(0.5 * (data[1] + data[2]), m.bands), gaussian(data[-1], m.bands), None, []
        for k, lv in enumerate(differences(light)[:m.bands]):
            energy = _smooth(lv * lv)
            power = beta[k] * np.maximum(noise[k], 0)
            unit = np.maximum(power, F(1))
            z = energy / unit
            evidence = z if k == 0 else 2 * reduce(evidence) + z
            floor = F(GATE) * power
            r = np.maximum(unit * evidence / F((2 << k) - 1) - floor, 0) / np.maximum(floor, 1) / F(SNR)
            given.append(np.where(r > 0, m.powers[k] * _ln(np.maximum(r, 1e-30)), -np.inf))
        return given

    def take(q, given):
        for k, a in enumerate(given):
            out[k][q] = a
    R._in_order(work, m.n, take)
    return out


def samples(p, m, k, x, y, h):
    """The samples of size k over the square, lying: rows and columns."""
    X, Y = p._rect[:2]
    lx, ly = p._size[0] - 1 - y - X, x - Y
    lo = lambda v, n: min(max(int(round((v - h) / (2 << k))), 0), n - 1)
    hi = lambda v, n: min(max(int(round((v + h) / (2 << k))), 0), n - 1) + 1
    H, W = m.shapes[k]
    return np.s_[lo(ly, H):hi(ly, H), lo(lx, W):hi(lx, W)]


GREENS = 4, 1, 2, 11


def by_level(p, m, levels, x, y, h):
    """The light that each size adds over the square, DN."""
    c, out = samples(p, m, 0, x, y, h), []
    for k, a in enumerate(levels):
        for j in range(k, 0, -1):
            a = expand(a, m.shapes[j - 1])
        out.append(float(a[c].mean()))
    return out


def table(p, m, ln, x, y, h, sharp):
    """Rows of the table: size, light merged, light of the sharp plane, chosen, [(plane, part)], tied planes, top's ln, the sharp plane's ln."""
    q = p.numbers.index(sharp)
    own = by_level(p, m, differences(gaussian(0.25 * sum(p._read(q)[s] for s in GREENS), m.bands)), x, y, h)
    mine = by_level(p, m, [lv[GREENS[0]] for lv in m.levels], x, y, h)          # the merge's first green plane is the mean of the four
    rows = []
    for k in range(m.bands + 1):
        c = samples(p, m, k, x, y, h)
        w = m.weights[k][(slice(None), *c)].astype(float)
        den, b = w.sum(0), np.ones(w.shape[1:]) if m.chosen[k] is None else m.chosen[k][c]
        part = np.where(den > 0, b * w / np.where(den > 0, den, 1) + (1 - b) / m.n, 1 / m.n).reshape(m.n, -1).mean(1)
        l = ln[min(k, m.bands - 1)]
        cc = samples(p, m, min(k, m.bands - 1), x, y, h)
        l = l[(slice(None), *cc)].reshape(m.n, -1)
        tied = (l >= CEILING).sum(0)
        order = np.argsort(-part)
        rows.append((2 << k, mine[k], own[k], float(b.mean()), [(p.numbers[i], float(part[i])) for i in order[:6]],
                     float(tied.mean()), float(l.max(0).mean()), float(l[q].mean()), float(part[[i for i, n in enumerate(p.numbers) if abs(n - sharp) <= 8]].sum()), float((part * np.array(p.numbers)).sum())))
    return rows


def show(rows):
    print('  size   merged   sharp  chosen  within 8  tied  ln top  ln sharp   planes and their part')
    for s, a, b, c, tops, tied, top, own, near, mid in rows:
        print('  %4d %8.1f %7.1f   %.2f     %.2f    %5.1f  %6.1f  %6.1f    %s' % (s, a, b, c, near, tied, top, own, ' '.join('%d:%.2f' % t for t in tops)))
    print('  sum  %8.1f %7.1f' % (sum(r[1] for r in rows), sum(r[2] for r in rows)))


if __name__ == '__main__':
    name, x, y, *more = sys.argv[1:]
    x, y = int(x), int(y)
    h, sharp, half = (list(map(int, more)) + [16, 102, 900][len(more):])
    p = Piece(opened(name), x, y, half)
    for recipe in ({}, HAZE):
        m = R.Merge(p, recipe)
        print(name, x, y, 'square of', 2 * h, 'sharp plane', sharp, recipe or 'today')
        show(table(p, m, bare(p, m), x, y, h, sharp))
        del m
