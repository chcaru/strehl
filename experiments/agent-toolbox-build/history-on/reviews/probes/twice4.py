"""twice4.py <test program> <runs> <at once>: runs two_hands_at_once_lose_nothing so often and keeps every word of a failure."""
import collections, concurrent.futures as cf, os, re, subprocess, sys, time
exe, runs, wide = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); bad, t0, longest = [], time.time(), 0.0
def one(i):
    t = time.time(); p = subprocess.run([exe, 'two_hands_at_once_lose_nothing', '--nocapture'], capture_output=True, text=True, encoding='utf-8', errors='replace'); return p.returncode, p.stdout + p.stderr, time.time() - t
with cf.ThreadPoolExecutor(wide) as pool:
    for code, text, took in pool.map(one, range(runs)):
        longest = max(longest, took)
        assert '1 passed' in text or 'FAILED' in text, text[:500]
        if code: bad.append((took, text))
print(f'{os.path.basename(exe)}: {runs} runs, {wide} at once: {len(bad)} failed; the longest took {longest:.0f} s, all {time.time() - t0:.0f} s')
for w, n in collections.Counter(re.sub(r'\d{4,}', '#', '\n'.join(l for l in t.splitlines() if 'panicked' in l or 'value' in l or 'left' in l or 'right' in l or 'thread' in l)) for _, t in bad).most_common(6): print(n, 'x', w[:900])
print('they took', [round(t) for t, _ in bad][:30])
