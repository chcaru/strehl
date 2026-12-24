"""Breakages of both repairs, each compiled and run against the hot-site tests; the file is put back.   python mutate.py CARGO.sh OUT.txt

The nineteen of the review (reviews/qf-hotguard.md section 2), brought to the code after it, the least share
of the groups, the lamp's colour left out, and the four that the review's second round found uncaught, with five
neighbours for six as well."""
import pathlib
import re
import subprocess
import sys

F = pathlib.Path(__file__).resolve().parents[3] / 'crates/strehl-core/src/hot-sites.rs'
raw = F.read_bytes()
src = raw.decode('utf-8').replace('\r\n', '\n')
MED = 'if median(&mut beside) > MAX_LIGHT {'
MID = '.then(|| median(&mut beside) / own)'
OUT = 'if !holds || over < low - STAND_OUT_SIGMA * (sigma * sigma + structure).sqrt() {'
RATIO = 'let ratio = ground.max(of_lamp(CfaPlane::rggb_at(x, y)) / of_lamp(plane));'
M = {
    'nothing broken': (RATIO, RATIO),
    'limit 0.25 -> 0.45': ('const MAX_LIGHT: f32 = 0.25;', 'const MAX_LIGHT: f32 = 0.45;'),
    'limit 0.25 -> 0.05': ('const MAX_LIGHT: f32 = 0.25;', 'const MAX_LIGHT: f32 = 0.05;'),
    'light test off': (MED, 'if false && median(&mut beside) > MAX_LIGHT {'),
    'one witness is enough': ('const MIN_WITNESSES: usize = 2;', 'const MIN_WITNESSES: usize = 1;'),
    'unread places are mapped': ('if beside.len() < MIN_WITNESSES {', 'if beside.is_empty() { kept.push(((y, x), at)); continue; }\n        if beside.len() < MIN_WITNESSES {'),
    'clipped photosites testify': ('if all.iter().any(|v| *v >= clip) {', 'if all.iter().any(|v| *v >= clip + 1e9) {'),
    'no colour ratio': ('*b = (level(&[at])? - around) * ratio;', '*b = (level(&[at])? - around) * (1.0 + 0.0 * ratio);'),
    'mean of four, not the middle two': (MID, '.then(|| beside.iter().sum::<f32>() / 4.0 / own)'),
    'least of four': (MID, '.then(|| beside.iter().copied().fold(f32::MAX, f32::min) / own)'),
    'green sites compare red with blue': ('.filter(|a| !green || (a.1 - at.1) % 2 == 0)', '.filter(|a| !green || (a.1 - at.1) % 2 != 7)'),
    'noise check of the witness off': ('(MAX_LIGHT * own >= 0.7 * sigma).then', '(MAX_LIGHT * own >= -1.0 * sigma).then'),
    'largest share, not the median': (MED, 'if beside.iter().copied().fold(0.0, f32::max) > MAX_LIGHT {'),
    'least share, not the median': (MED, 'if beside.iter().copied().fold(9.0, f32::min) > MAX_LIGHT {'),
    'design 2 off': (OUT, 'if false && (!holds || over < low - STAND_OUT_SIGMA * (sigma * sigma + structure).sqrt()) {'),
    'holds off': (OUT, OUT.replace('!holds ||', '(!holds && false) ||')),
    'the map is taken where there is no ring': ('return v as u16;\n        };', 'return (v - mid).round().max(0.0) as u16;\n        };'),
    'no floor of the lamp\'s colour': ('ground.max(of_lamp(CfaPlane::rggb_at(x, y)) / of_lamp(plane))', 'ground.max(0.0 * of_lamp(CfaPlane::rggb_at(x, y)) / of_lamp(plane))'),
    'no allowance in ruling out': (OUT, OUT.replace('+ structure', '+ 0.0 * structure')),
    'no allowance in quiet': ('let quiet = (self.noise.variance(plane, level) + structure).sqrt();', 'let quiet = (self.noise.variance(plane, level) + 0.0 * structure).sqrt();'),
    'a lower state is left whole': ('let lower = over > STAND_OUT_SIGMA * quiet;', 'let lower = over > 1e9 * quiet;'),
    'quiet samples set to the ring': ('let lower = over > STAND_OUT_SIGMA * quiet;', 'let lower = over > -1e9 * quiet;'),
    'floor: the two colours upside down': (RATIO, 'let ratio = ground.max(of_lamp(plane) / of_lamp(CfaPlane::rggb_at(x, y)));'),
    'floor: only at red and blue sites': (RATIO, 'let ratio = if green { ground } else { ground.max(of_lamp(CfaPlane::rggb_at(x, y)) / of_lamp(plane)) };'),
    'floor: the noise not multiplied': ('sigma += ratio * noise', 'sigma += ground * noise'),
    'six plain neighbours are needed': ('if n < 4 {', 'if n < 6 {'),
    'five plain neighbours are needed': ('if n < 4 {', 'if n < 5 {'),
}
for n, (a, b) in M.items():
    assert src.count(a) == 1, (n, src.count(a))
log = pathlib.Path(sys.argv[2]).with_suffix('.log')
with open(sys.argv[2], 'w', encoding='utf-8', newline='\n') as out:
    try:
        for n, (a, b) in M.items():
            F.write_bytes(src.replace(a, b).encode('utf-8'))
            subprocess.run(['C:/Program Files/Git/bin/bash.exe', sys.argv[1], str(log), 'test', '--locked', '--jobs', '6', '-p', 'strehl-core', '--lib', 'hot_sites', '--', '--test-threads', '6'], capture_output=True)
            t = log.read_text(encoding='utf-8', errors='replace')
            f = sorted(set(re.findall(r'test (\S+) \.\.\. FAILED', t)))
            r = re.search(r'test result.*?ignored', t)
            print('%-40s compiled %s; %s; %s' % (n, 'Compiling strehl-core' in t, r.group(0) if r else 'NO RESULT', ', '.join(x.split('::')[-1] for x in f) or 'NOTHING FAILS'), file=out, flush=True)
    finally:
        F.write_bytes(raw)
