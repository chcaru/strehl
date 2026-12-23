"""Breakages of both designs, each against the lane's own tests (the review's worktree only; the files are put back)."""
import pathlib, re, subprocess, time
S = pathlib.Path('C:/strehl-scratch/impl/qf-review-hotguard')
W = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-hotguard/crates/strehl-core/src')
src = (S / 'orig-hot-sites.rs').read_text(encoding='utf-8')
(W / 'hot-sites-tests.rs').write_bytes((S / 'orig-tests.rs').read_bytes())
M = {
 'limit 0.25 -> 0.45': ('const MAX_LIGHT: f32 = 0.25;', 'const MAX_LIGHT: f32 = 0.45;'),
 'limit 0.25 -> 0.05': ('const MAX_LIGHT: f32 = 0.25;', 'const MAX_LIGHT: f32 = 0.05;'),
 'light test off': ('if median(&mut beside) > MAX_LIGHT {', 'if false && median(&mut beside) > MAX_LIGHT {'),
 'one witness is enough': ('const MIN_WITNESSES: usize = 2;', 'const MIN_WITNESSES: usize = 1;'),
 'unread places are mapped': ('if beside.len() < MIN_WITNESSES {', 'if beside.is_empty() { kept.push(((y, x), at)); continue; }\n        if beside.len() < MIN_WITNESSES {'),
 'clipped photosites testify': ('if all.iter().any(|v| *v >= clip) {', 'if all.iter().any(|v| *v >= clip + 1e9) {'),
 'no colour ratio': ('let ratio = floored(ring, (0, 0)) / floored(around, at);', 'let ratio = 1.0 + 0.0 * floored(ring, (0, 0)) / floored(around, at);'),
 'mean of four, not the middle two': ('.then(|| median(&mut beside) / own)', '.then(|| beside.iter().sum::<f32>() / 4.0 / own)'),
 'least of four': ('.then(|| median(&mut beside) / own)', '.then(|| beside.iter().copied().fold(f32::MAX, f32::min) / own)'),
 'green sites compare red with blue': ('.filter(|a| !green || (a.1 - at.1) % 2 == 0)', '.filter(|a| !green || (a.1 - at.1) % 2 != 7)'),
 'noise check of the witness off': ('(MAX_LIGHT * own >= 0.7 * sigma).then', '(MAX_LIGHT * own >= -1.0 * sigma).then'),
 'largest share, not the median': ('if median(&mut beside) > MAX_LIGHT {', 'if beside.iter().copied().fold(0.0, f32::max) > MAX_LIGHT {'),
 'design 2 off': ('if !holds || over < low - STAND_OUT_SIGMA * (sigma * sigma + structure).sqrt() {', 'if false && (!holds || over < low - STAND_OUT_SIGMA * (sigma * sigma + structure).sqrt()) {'),
 'holds off': ('let holds = v - f.black >= low - STAND_OUT_SIGMA * self.noise.sigma(plane, high);', 'let holds = v - f.black >= low - STAND_OUT_SIGMA * self.noise.sigma(plane, high) || true;'),
 'holds ignored without a ring': ('return if holds { (v - mid)', 'return if holds || true { (v - mid)'),
 'no allowance in ruling out': ('(sigma * sigma + structure).sqrt() {', '(sigma * sigma + 0.0 * structure).sqrt() {'),
 'no allowance in quiet': ('let quiet = (self.noise.variance(plane, level) + structure).sqrt();', 'let quiet = (self.noise.variance(plane, level) + 0.0 * structure).sqrt();'),
 'a lower state is left whole': ('let lower = over > STAND_OUT_SIGMA * quiet;', 'let lower = over > 1e9 * quiet;'),
 'quiet samples set to the ring': ('let lower = over > STAND_OUT_SIGMA * quiet;', 'let lower = over > -1e9 * quiet;'),
}
out = open(S / 'mutate.txt', 'w')
for n, (a, b) in M.items():
    assert src.count(a) == 1, (n, src.count(a))
    (W / 'hot-sites.rs').write_text(src.replace(a, b), encoding='utf-8', newline='')
    subprocess.run(['C:/Program Files/Git/bin/bash.exe', str(S / 'cargo.sh'), str(S / 'mut.log'), 'test', '--locked', '--jobs', '6', '-p', 'strehl-core', '--lib', 'site', '--', '--test-threads', '6'], capture_output=True)
    t = (S / 'mut.log').read_text(encoding='utf-8', errors='replace')
    f = sorted(set(re.findall(r'test (\S+) \.\.\. FAILED', t)))
    r = re.search(r'test result.*', t)
    line = '%-40s compiled %s; %s; %s' % (n, 'Compiling strehl-core' in t, r.group(0)[:60] if r else 'NO RESULT ' + t[-200:], ', '.join(x.split('::')[-1] for x in f) or 'NOTHING FAILS')
    print(line, flush=True); out.write(line + '\n'); out.flush()
(W / 'hot-sites.rs').write_bytes((S / 'orig-hot-sites.rs').read_bytes())
print('restored')
