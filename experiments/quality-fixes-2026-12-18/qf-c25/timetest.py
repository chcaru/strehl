"""The order of time25.py's batch, tried with a made run: no program is started."""
import time25 as T
J = [x.split() for x in ('a c24 first s c1 gpu', 'a c24 second s c1 gpu', 'b rule first s c2 gpu', 'b rule second s c2 gpu', 'c rule second s c3<c2 cpu')]
def go(answers, done=()):      # noqa: E302
    log = []
    def run(*j):      # noqa: E306
        log.append(T.tag_of(j)); a = answers.get(log[-1], ['clean'])      # noqa: E702
        return a.pop(0) if len(a) > 1 else a[0]
    return T.batch(J, set(done), run), log
A = [T.tag_of(j) for j in J]
assert go({}) == (([], ''), A)
assert go({}, A[:2]) == (([], ''), A[2:])
assert go({A[1]: ['disturbed', 'clean']}) == (([], ''), A + [A[1]])
assert go({A[1]: ['disturbed']}) == (([A[1]], ''), A + [A[1]] * 2)
assert go({A[2]: ['incomplete']}) == (([A[3], A[4]], ''), A[:3])
assert go({A[2]: ['not started: x']}) == ((A[2:], 'not started: x'), A[:3])
assert go({A[0]: ['disturbed', 'clean'], A[3]: ['WRONG: x']}) == (([A[0], A[3], A[4]], 'WRONG: x'), A[:4])
print('the order holds;', T.probe())
