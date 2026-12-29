"""Round eight: the lane's own test of the short reader so many times, alone or beside busy cores. argv: times, busy cores. BENCH_PROGRAM names a true program; this test uses the lane's stand-in."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import importlib.util, io, os, subprocess, time, unittest
s = importlib.util.spec_from_file_location('t', r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\scripts\test-bench-withstack.py'); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
N, B = int(sys.argv[1]), int(sys.argv[2]); real = T.lay._patiently; slow, tries, saved = [], [], [0]
def seen(step):
    n, t0 = [], time.monotonic()
    def one():
        t = time.monotonic()
        try: return step()
        except OSError: n.append((time.monotonic() - t, time.monotonic() - t0)); raise
    r = real(one)
    if n: slow.append(max(a for a, _ in n)); tries.append(len(n) + 1); saved[0] += n[-1][1] >= 2        # round seven would have given up here
    return r
T.lay._patiently = seen
busy = [subprocess.Popen([sys.executable, '-c', 'while True: pass']) for _ in range(B)]
try:
    t = time.monotonic(); r = unittest.TextTestRunner(stream=io.StringIO()).run(unittest.TestSuite(T.Writes('test_o_who_reads_there_for_a_moment_costs_no_recipe') for _ in range(N)))
finally: [(p.kill(), p.wait()) for p in busy]
print(f'{N} times, {B} busy cores, program named: {bool(T.PROGRAM)}: ran {r.testsRun}, failed {len(r.failures) + len(r.errors)} (each 6 layings), {time.monotonic() - t:.0f} s; renames that were refused first {len(slow)}, slowest single refusal {max(slow):.2f} s, tries up to {max(tries)}, the old rule would have refused {saved[0]}')
for _, w in (r.failures + r.errors)[:3]: print(w[-900:])
