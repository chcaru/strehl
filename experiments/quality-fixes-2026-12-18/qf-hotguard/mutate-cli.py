"""Breakages of the way from a frame's white balance to the search; the file is put back.   python mutate-cli.py CARGO.sh RUN.py OUT.txt

RUN.py EXE FILTER runs a compiled test program with scratch folders, never the owner's."""
import pathlib
import re
import subprocess
import sys

F = pathlib.Path(__file__).resolve().parents[3] / 'crates/strehl-cli/src/hot-sites.rs'
raw = F.read_bytes()
src = raw.decode('utf-8').replace('\r\n', '\n')
WHITE = 'stand_outs(&views, noise, lamp_colour(white));'
M = {
    'nothing broken': (WHITE, WHITE),
    'the balance is not handed on': (WHITE, 'stand_outs(&views, noise, lamp_colour(None));'),
    'the gains are taken for the colour': (WHITE, 'stand_outs(&views, noise, white.unwrap_or([1.0; 3]));'),
    'red and blue are swapped': (WHITE, 'stand_outs(&views, noise, lamp_colour(white.map(|[r, g, b]| [b, g, r])));'),
    'a missing balance is not told': ('(list, white.is_some())', '(list, true)'),
}
for n, (a, b) in M.items():
    assert src.count(a) == 1, (n, src.count(a))
log = pathlib.Path(sys.argv[3]).with_suffix('.log')
with open(sys.argv[3], 'w', encoding='utf-8', newline='\n') as out:
    try:
        for n, (a, b) in M.items():
            F.write_bytes(src.replace(a, b).encode('utf-8'))
            subprocess.run(['C:/Program Files/Git/bin/bash.exe', sys.argv[1], str(log), 'test', '--locked', '--jobs', '6', '-p', 'strehl-cli', '--lib', '--no-run'], capture_output=True)
            t = log.read_text(encoding='utf-8', errors='replace')
            exe = re.search(r'Executable.*\((.*)\)', t).group(1)
            t2 = subprocess.run([sys.executable, sys.argv[2], exe, 'hot_sites::'], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
            f = sorted(set(re.findall(r'test (\S+) \.\.\. FAILED', t2)))
            r = re.search(r'test result.*?ignored', t2)
            print('%-40s compiled %s; %s; %s' % (n, 'Compiling strehl-cli' in t, r.group(0) if r else 'NO RESULT', ', '.join(x.split('::')[-1] for x in f) or 'NOTHING FAILS'), file=out, flush=True)
    finally:
        F.write_bytes(raw)
