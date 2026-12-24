"""The calculus as an agent types it: one noun, five verbs, three doors.

The noun is the field: a value at every place. The verbs:
  compute  arithmetic at one place            light * share, where(m, a, b), exp2(x)
  gather   many values into one               mean(values, by=weights, over=set), most, least
  move     read elsewhere                     at(field, dx, dy, reach=...)
  measure  look once, write a number down     measure(field, share=0.5, where=mask)
  solve    the field that costs least         fill(field, mask)   (written with gathers)
A set is what `over` names: PLANES, near(size), or a plain list of fields (a made axis).
Sizes are shares of the picture's long edge, so a look says the same thing at every zoom.

The doors for light from outside the program: `Picture.light` and `Stack.light` (captured),
`drawn(field)` (made here), `asked(name, stand_in)` (a hole for a capture that does not exist yet).

A look is a plain Python function from a picture to a field. Running it here only writes the steps
down; the session (`session/`) works the values out, for the places that are asked for.
"""
import json, math, subprocess, time
import numpy as np

WORDS = ['captured', 'chosen', 'mixed', 'tone', 'moved', 'added', 'asked', 'drawn']
f32 = lambda v: float(np.float32(v))


class Graph:
    """The steps of one run. The same step written twice is one step."""
    def __init__(self, zoom=0, long_edge=9504):
        self.ops, self.seen, self.meaning, self.grid = [], {}, [], []
        self.sources, self.handles, self.names, self.planes = [], [], [], None
        self.zoom, self.long_edge, self.log = zoom, long_edge, []

    def step(self, *op, says=None):
        if op not in self.seen:
            self.seen[op] = len(self.ops)
            self.ops.append(op)
            self.meaning.append(says or meaning(self, op))
            below = [self.grid[i] for i in op[1:4] if isinstance(i, int)] if op[0] not in ('c', 'handle', 'source', 'plane', 'most', 'least') else \
                [self.grid[op[1]]] if op[0] in ('most', 'least') else [self.sources[op[1]][2]] if op[0] == 'source' else []
            here = max([v for v in below if v is not None], default=None)
            self.grid.append(0 if op[0] in ('x', 'y', 'plane', 'z') else here if op[0] not in ('shrink', 'grow') else here + (1 if op[0] == 'shrink' else -1))
        elif says:
            self.meaning[self.seen[op]] = says
        return self.seen[op]


def meaning(g, op):
    """(kind, word) of a step. Kind: 'number', 'light', or 'stops' (light by its logarithm)."""
    n, m = op[0], g.meaning
    if n in ('c', 'handle', 'x', 'y', 'z'): return ('number', None)
    if n in ('source', 'plane'): return ('light', 'captured')
    a = [m[i] for i in op[1:4] if isinstance(i, int)] if n not in ('most', 'least', 'at') else [m[op[1]]]
    if n == 'at': return (a[0][0], worst(a[0][1], 'moved')) if a[0][0] != 'number' else a[0]
    if len(a) == 1:
        k, w = a[0]
        if n == 'log2': return ('stops', w) if k == 'light' else ('number', None)
        if n == 'exp2': return ('light', w) if k == 'stops' else ('number', None)
        if n in ('sqrt', 'exp', 'not', 'floor'): return ('light', worst(w, 'tone')) if k == 'light' else ('number', None)
        if n in ('shrink', 'grow', 'soften'): return (k, w and worst(w, 'mixed'))
        return (k, w)
    if n == 'sel': a = a[1:]
    kinds, word = [k for k, _ in a], worst(*[w for _, w in a])
    if n in ('gt', 'ge', 'and'): return ('number', None)
    if all(k == 'number' for k in kinds): return ('number', None)
    if n in ('mul', 'div', 'pow'):
        if kinds == ['light', 'light'] or (n == 'div' and kinds[1] == 'light') or 'stops' in kinds:
            return ('number', None) if n != 'mul' or 'stops' not in kinds else ('stops', worst(word, 'tone'))
        return ('light', worst(word, 'tone'))
    if n in ('add', 'sub'):
        if 'light' in kinds: return ('light', worst(word, 'mixed' if kinds == ['light', 'light'] else 'added'))
        if n == 'sub' and kinds == ['stops', 'stops']: return ('number', None)
        return ('stops', worst(word, 'tone' if 'number' in kinds else 'mixed'))
    if n in ('min', 'max', 'sel'):
        k = 'light' if 'light' in kinds else 'stops'
        return (k, worst(word, 'tone') if 'number' in kinds else word)
    raise ValueError(n)


def worst(*words):
    words = [w for w in words if w]
    return max(words, key=WORDS.index) if words else None


class Field:
    """One value (or three, for light) at every place."""
    __array_priority__ = 100

    def __init__(self, g, ids): self.g, self.ids = g, tuple(ids)
    def __iter__(self): return (Field(self.g, [i]) for i in self.ids)
    def __getitem__(self, k): return Field(self.g, [self.ids[k]])

    def _with(self, other, name, back=False):
        o = other if isinstance(other, Field) else Field(self.g, [self.g.step('c', f32(other))])
        a, b = (o, self) if back else (self, o)
        n = max(len(a.ids), len(b.ids))
        pick = lambda f, k: f.ids[k if len(f.ids) > 1 else 0]
        return Field(self.g, [self.g.step(name, pick(a, k), pick(b, k)) for k in range(n)])

    def _each(self, name, *more): return Field(self.g, [self.g.step(name, i, *more) for i in self.ids])
    def __add__(s, o): return s._with(o, 'add')
    def __radd__(s, o): return s._with(o, 'add', True)
    def __sub__(s, o): return s._with(o, 'sub')
    def __rsub__(s, o): return s._with(o, 'sub', True)
    def __mul__(s, o): return s._with(o, 'mul')
    def __rmul__(s, o): return s._with(o, 'mul', True)
    def __truediv__(s, o): return s._with(o, 'div')
    def __rtruediv__(s, o): return s._with(o, 'div', True)
    def __pow__(s, o): return s._with(o, 'pow')
    def __gt__(s, o): return s._with(o, 'gt')
    def __ge__(s, o): return s._with(o, 'ge')
    def __lt__(s, o): return s._with(o, 'gt', True)
    def __le__(s, o): return s._with(o, 'ge', True)
    def __and__(s, o): return s._with(o, 'and')
    def __neg__(s): return s._each('neg')
    def __abs__(s): return s._each('abs')

    def word(self):
        """The honesty word that follows from the steps."""
        kinds = [self.g.meaning[i] for i in self.ids]
        return worst(*[w or 'drawn' for _, w in kinds])


# ---- compute ---------------------------------------------------------------------------------
exp2 = lambda f: f._each('exp2')
log2 = lambda f: f._each('log2')
sqrt = lambda f: f._each('sqrt')
exp = lambda f: f._each('exp')
floor = lambda f: f._each('floor')
no = lambda f: f._each('not')
high = lambda a, b: a._with(b, 'max') if isinstance(a, Field) else b._with(a, 'max', True)
low = lambda a, b: a._with(b, 'min') if isinstance(a, Field) else b._with(a, 'min', True)
clip = lambda f, a, b: low(high(f, a), b)
greatest = lambda f: high(high(f[0], f[1]), f[2])
smallest = lambda f: low(low(f[0], f[1]), f[2])
luma = lambda v: 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
norm = lambda v: high(luma(v), 0.0722 * greatest(v))
stops = lambda v: log2(high(norm(v), 1e-9))
def ramp(f, a, b):
    """0 below a, 1 above b, smooth between."""
    t = clip((f - a) * (1.0 / (b - a)), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)
def where(m, a, b):
    g = m.g
    a, b = [x if isinstance(x, Field) else Field(g, [g.step('c', f32(x))]) for x in (a, b)]
    n = max(len(m.ids), len(a.ids), len(b.ids))
    return Field(g, [g.step('sel', m.ids[k % len(m.ids)], a.ids[k % len(a.ids)], b.ids[k % len(b.ids)]) for k in range(n)])
def mix(a, b, m): return a + (b - a) * m


# ---- gather ----------------------------------------------------------------------------------
PLANES = 'planes'
class near:
    """The places within about `size`, a share of the picture's long edge."""
    def __init__(self, size): self.size = size
shrink = lambda f: f._each('shrink')
grow = lambda f: f._each('grow')
soften = lambda f: f._each('soften')

def places(f, size):
    """A share of the picture's long edge, in places of this field's own grid."""
    return size * f.g.long_edge / 2 ** (f.g.zoom + (f.g.grid[f.ids[0]] or 0))
def _sum(f, over):
    if isinstance(over, str): return f._each('over_sum')
    # n halvings and n doublings spread a point over about 1.6 x 2^n places.
    n = math.log2(max(places(f, over.size) / 1.6, 1e-6))
    if n <= -1: return f
    def at(n):
        o = f
        for _ in range(n): o = shrink(o)
        for _ in range(n): o = grow(o)
        return o
    if n <= 0: return mix(f, at(1), 2.0 ** n * 0.5)
    k, t = int(n), n - int(n)
    a = at(k)
    return mix(a, at(k + 1), t) if t > 1e-6 else a

def says(f, v, word):
    """The word of a mean follows from its set, not from the arithmetic inside it."""
    g = f.g
    for i, j in zip(f.ids, v.ids * len(f.ids)):
        k, w = g.meaning[j]
        g.meaning[i] = (k, w and worst(w, word))
    return f

def mean(v, by=None, over=None):
    """The mean of `v` over a set, weighted by `by`. This one verb folds a stack, blurs, cuts by
    edges, joins exposures, mixes layers and fills holes; what changes is the set and the weight."""
    if isinstance(over, (list, tuple)):      # a made axis: v and by are functions of its entries
        num = den = None
        for e in over:
            w = by(e)
            num = v(e) * w if num is None else num + v(e) * w
            den = w if den is None else den + w
        return says(num / den, v(over[0]), 'chosen')
    word = 'chosen' if isinstance(over, str) else 'mixed'
    if by is None:
        if isinstance(over, str): by = Field(v.g, [v.g.step('z')]) * 0.0 + 1.0
        else: return says(_sum(v, over), v, word)
    return says(_sum(v * by, over) / high(_sum(by, over), 1e-30), v, word)

def most(v, over):
    if isinstance(over, str): return v._each('over_max')
    return v._each('most', max(1, round(places(v, over.size) / 2)))
def least(v, over):
    if isinstance(over, str): return -most(-v, PLANES)
    return v._each('least', max(1, round(places(v, over.size) / 2)))

def sizes(f, n=None, down_to=None):
    """The field taken apart by size: fields of detail, finest first, and what is left. Give the
    number of sizes, or `down_to`: the share of the long edge at which to stop."""
    if n is None: n = max(1, round(math.log2(places(f, down_to) / 1.6)))
    out = []
    for _ in range(n):
        s = shrink(f)
        out.append(f - grow(s))
        f = s
    return out + [f]
def join(parts):
    f = parts[-1]
    for d in reversed(parts[:-1]): f = grow(f) + d
    return f
def joined(v, by, over, n):
    """The mean over a set taken size by size: what folds a stack, and what joins exposures. `by` is a
    vote for each size, finest first, or one vote that is softened as the sizes grow."""
    def ladder(b):
        if isinstance(b, (list, tuple)): return list(b)
        out = [b]
        for _ in range(n): out.append(shrink(out[-1]))
        return out
    if isinstance(over, str): return join([mean(p, b, over) for p, b in zip(sizes(v, n), ladder(by))])
    V, B = [sizes(v(e), n) for e in over], [ladder(by(e)) for e in over]
    k = range(len(over))
    return join([mean(lambda e: V[e][i], lambda e: B[e][i], list(k)) for i in range(n + 1)])


# ---- move, solve -----------------------------------------------------------------------------
def at(f, dx, dy, reach):
    """The field read dx, dy places away, each at most `reach` (places of the full picture)."""
    g, s = f.g, 1.0 / 2 ** f.g.zoom
    d = [x if isinstance(x, Field) else Field(g, [g.step('c', f32(x))]) for x in (dx, dy)]
    r = max(1, math.ceil(reach * s))
    return Field(g, [g.step('at', i, (d[0] * s).ids[0], (d[1] * s).ids[0], r) for i in f.ids])

def fill(f, m, n=None):
    """The smoothest field that equals f where m is 1: solved coarse to fine."""
    n = n or max(1, int(math.log2(f.g.long_edge / 2 ** f.g.zoom)) - 2)
    fs, ms = [f * m], [m]
    for _ in range(n):
        fs.append(shrink(fs[-1])); ms.append(shrink(ms[-1]))
    o = fs[-1] / high(ms[-1], 1e-6)
    for a, m in zip(reversed(fs[:-1]), reversed(ms[:-1])):
        t = clip(m * 4.0, 0.0, 1.0)
        o = mix(grow(o), a / high(m, 1e-6), t)
    return o


def drawn(f):
    """Light made here. Everything that uses it carries the word."""
    for i in f.ids: f.g.meaning[i] = ('light', 'drawn')
    return f


# ---- the session -----------------------------------------------------------------------------
class Session:
    def __init__(self, exe, threads=16):
        import os
        self.p = subprocess.Popen([str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env={**os.environ, 'LOOK_THREADS': str(threads)})
        self.pictures, self.last, self.pins = {}, None, {}
        self.fields, self.holes = set(), set()

    def ask(self, **q):
        self.p.stdin.write((json.dumps(q) + '\n').encode()); self.p.stdin.flush()
        head = json.loads(self.p.stdout.readline())
        body = b''
        while len(body) < head['bytes']: body += self.p.stdout.read(head['bytes'] - len(body))
        if 'error' in head: raise RuntimeError(head['error'])
        return head, np.frombuffer(body, np.float32)

    def open(self, name, path, levels=6, keep=False):
        self.pictures[name] = self.ask(cmd='open', name=name, path=str(path), levels=levels, keep=keep)[0]
        return self.pictures[name]

    def run(self, look, name=None, planes=None, rect=None, zoom=0, device=False, exact=False, fresh=False, **handles):
        """Runs `look` on a rectangle [x0, y0, x1, y1] of places at this zoom (0 is full size, each
        step halves). Gives an array, height x width x values."""
        t0 = time.perf_counter()
        size = self.pictures[name] if name else self.stack_size
        g = Graph(zoom, max(size['w'], size['h']))
        world = World(self, g, name, planes, handles)
        out = look(world)
        out = out if isinstance(out, Field) else Field(g, [i for f in out for i in f.ids])
        t1 = time.perf_counter()
        head, v = self.ask(cmd='run', ops=g.ops, outs=out.ids, handles=[h for h in g.handles], sources=g.sources, planes=planes,
                           rect=rect, zoom=zoom, device=device, exact=exact, fresh=fresh)
        v = v.reshape(head['outs'], head['h'], head['w'])
        self.last = {**head, 'word': out.word(), 'write_ms': (t1 - t0) * 1e3, 'whole_ms': (time.perf_counter() - t0) * 1e3}
        return np.moveaxis(v, 0, 2)

    def close(self):
        self.p.stdin.close(); self.p.wait()


class World:
    """What a look is given: the picture, the stack, the handles, and `measure`."""
    def __init__(self, s, g, name, planes, handles): self.s, self.g, self.name, self.planes, self.set = s, g, name, planes, handles

    down = 0        # how many halvings below the look's own grid this world reads

    @property
    def light(self): return self.channels(self.name, 3, self.down)
    def channels(self, name, n, down=0):
        ids = []
        for c in range(n):
            e = [name, c, down]
            if e not in self.g.sources: self.g.sources.append(e)
            ids.append(self.g.step('source', self.g.sources.index(e)))
        return Field(self.g, ids)
    def field(self, name, zoom):
        """A small field that lies `zoom` halvings below the picture, brought to this grid."""
        lies = zoom - self.g.zoom
        if lies < 0: raise ValueError(f'{name} is finer than this view')
        f = self.channels(name, 1, lies)
        for i in f.ids: self.g.meaning[i] = ('number', None)
        for _ in range(lies - self.down): f = grow(f)
        for _ in range(self.down - lies): f = shrink(f)
        return f
    def asked(self, name, zoom, stand_in):
        """A hole: a field this look wants and the session may not have. Until something supplies it
        the stand-in is used, and the look says so."""
        if f'{self.name}.{name}' in self.s.fields: return self.field(f'{self.name}.{name}', zoom)
        self.s.holes.add((self.name, name))
        return stand_in(self)
    def far(self, size, what):
        """Works `what` out on a picture just fine enough for things of this size, and grows the
        answer. It keeps a region cheap: what is wide reads the small picture."""
        u = World(self.s, self.g, self.name, self.planes, self.set)
        u.down = self.down + max(0, int(math.log2(max(size * self.g.long_edge / 2 ** (self.g.zoom + self.down) / 1.6, 1))) - 2)
        u.down = max(self.down, min(u.down, 7 - self.g.zoom))
        out = what(u)
        many = isinstance(out, (list, tuple))
        fs = []
        for f in (out if many else [out]):
            for _ in range(u.down - self.down): f = grow(f)
            fs.append(f)
        return fs if many else fs[0]
    def plane(self, *channels): return Field(self.g, [self.g.step('plane', c) for c in channels])
    @property
    def z(self): return Field(self.g, [self.g.step('z')])
    @property
    def x(self): return Field(self.g, [self.g.step('x')])
    @property
    def y(self): return Field(self.g, [self.g.step('y')])
    @property
    def baseline(self): return self.s.pictures[self.name]['baseline']

    def handle(self, name, value):
        """A number the human can turn. Turning it builds nothing new."""
        self.g.names.append(name); self.g.handles.append(float(self.set.get(name, value)))
        return Field(self.g, [self.g.step('handle', len(self.g.handles) - 1)])

    def measure(self, key, what, share=None, where=None, zoom=3):
        """Looks once over the whole picture and writes a number down: the mean, or the value that
        `share` of the places lie under. The number is kept, so nothing else in the look moves it."""
        k = (self.name, self.planes, key)
        if k not in self.s.pins:
            sub = lambda w: [what(w)] + ([where(w)] if where else [])
            size, got = self.s.stack_size if self.planes else self.s.pictures[self.name], []
            W, H = size['w'], size['h']
            # At full size a lattice of tiles stands for the picture; smaller sizes are read whole.
            side = 512
            tiles = [None] if zoom or W * H < 4e6 else [[x, y, x + side, y + side] for y in np.linspace(0, H - side, 7, dtype=int).tolist() for x in np.linspace(0, W - side, 9, dtype=int).tolist()]
            for r in tiles:
                v = self.s.run(sub, self.name, self.planes, rect=r, zoom=0 if self.planes else zoom, **self.set)
                got.append(v[..., 0][v[..., 1] > 0.5] if where else v[..., 0].ravel())
            a = np.concatenate(got)
            self.s.pins[k] = float(np.quantile(a, share) if share is not None else a.mean())
        return self.s.pins[k]
