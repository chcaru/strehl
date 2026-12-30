"""The body: every named part of an animal, what each hangs on, and which lies on which. `field(S, 'body', {...})` makes one."""
from collections.abc import Mapping

import numpy as np

from . import joints as J

NONE, TWO = 0, -1


def order(parts):
    """The parts from holder to held. A holder that is not there, and a ring of holders, are refused."""
    for name, p in parts.items():
        if p.get('hangs_on') is not None and p['hangs_on'] not in parts:
            raise ValueError(f'{name!r} hangs on {p["hangs_on"]!r}, and no part has that name. There are: {", ".join(parts)}')
    out = []
    for name in parts:
        way, at = [], name
        while at is not None and at not in out:
            if at in way:
                raise ValueError('these parts hang on each other in a ring, so nothing holds them: ' + ', '.join(way[way.index(at):] + [at]))
            way.append(at)
            at = parts[at].get('hangs_on')
        out += reversed(way)
    return out


class Body(Mapping):
    """Named parts, the later on top. `body['left claw']`: its mask, with .name, .joints, .hangs_on and .length. `held(name)`: all that goes along when that part moves. `top(rect)`: which part shows at
    each px, counted from 1, 0 for none. `told`: px that lie in no part and in two parts, of those that `inside` names."""

    _called = 'body'

    def __init__(self, size, parts, get):
        self.size, self._parts, self._get, self._kept = size, parts, get, {}
        order(parts)

    def __getitem__(self, name):
        if name not in self._parts:
            raise KeyError(f'no part {name!r}. There are: {", ".join(self._parts)}')
        if name not in self._kept:
            a = self._get(name)
            a.name, a.joints, a.hangs_on, a.body = name, self._parts[name].get('joints'), self._parts[name].get('hangs_on'), self
            self._kept[name] = a
        return self._kept[name]

    def __iter__(self):
        return iter(self._parts)

    def __len__(self):
        return len(self._parts)

    def held(self, name):
        """The names of all parts that hang on this one, on one that hangs on it, and so on, in the body's own order."""
        self[name]
        out = {name}
        for n in order(self._parts):
            if self._parts[n].get('hangs_on') in out:
                out.add(n)
        return [n for n in self._parts if n in out and n != name]

    def length(self, name):
        p = self._parts[name].get('joints')
        return float(J.lengths(J.chain(p)).sum()) if p and len(p) > 1 else None

    def _count(self, rect):
        from .field import cut
        x, y, w, h = rect
        top, many = np.zeros((h, w), np.int16), np.zeros((h, w), np.uint8)
        for k, name in enumerate(self, 1):
            on = cut(self[name], rect) > .5
            top[on] = k
            many += on
        return top, many

    def top(self, rect=None):
        return self._count(rect or (0, 0, *self.size))[0]

    def told(self, inside=None):
        """{'in no part': px, 'in two or more': px}. `inside` [y, x]: which px belong to the animal; without it only the second can be told, and the first is None."""
        many = self._count((0, 0, *self.size))[1]
        return {'in no part': None if inside is None else int(((np.asarray(inside) > .5) & (many == 0)).sum()), 'in two or more': int((many > 1).sum())}

    def __repr__(self):
        out = [f'a body of {len(self)} parts, the later on top']
        for n, p in self._parts.items():
            long = self.length(n)
            out.append(f'  {n}' + (f', on {p["hangs_on"]}' if p.get('hangs_on') else '') + (f', {long:.0f} px along {len(p["joints"])} joints' if long else ''))
        return '\n'.join(out)
