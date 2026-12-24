"""Full-size exports by the command line: timings 4, 7 and 8, each with its peak memory.
  python exports.py --check     each arm once: its bytes, its settings, its memory's readings; no time is taken or shown
The timing itself is started by timings.py alone.
One sample: START: the program is started. It reads the master, develops, encodes and writes the file. STOP: it has ended. The file goes to
the scratch disk, is hashed and deleted. Peak memory: the program's private bytes and working set every 10 ms from its start, and Windows'
own peak of private bytes, which never falls; the larger is reported."""
import sys
import common
from common import *
from gate import Peak
C26 = TODAY.with_name('strehl-cli.exe'); NEWCLI = S / 'new-cli.exe'; OUT = pathlib.Path('G:/strehl-work/qf-keyarea/out/timing')
# photograph: master, what it keys on, and the recipe without regions
PHOTO = {'dfly': 'dark key of its own edits', 'jav': 'ground key, seeded at the start as Develop does'}
FORMAT = {'tiff': ['.tif', '--color-space', 'srgb'], 'hdr': ['.avif', '--export-presets', str(S / 'rec/export-presets.json'), '--preset', 'HDR']}
def command(photo, fmt, relief, arm, out, small=False):
    """today: candidate 26. off: this build. Both without an areas file, on the same files. keep, lasso256, stroke: this build with one.
    Each arm has its recipe in a folder of its own, with Relief's file beside it, and every arm has the same words."""
    name = '%s-%s' % (photo, 'none' if arm in ('today', 'off') else arm); at = OUT / ('recipe-%s-r%s' % (name, relief)); at.mkdir(parents=True, exist_ok=True); rec = at / 'x.strehl-edits.json'
    shutil.copyfile(S / 'rec/new' / (name + '.strehl-edits.json'), rec)
    if arm not in ('today', 'off'): shutil.copyfile(S / 'rec/new' / (name + '.strehl-key-areas.json'), at / 'x.strehl-key-areas.json')
    if relief: (at / 'x.strehl-relief.json').write_text(json.dumps(dict(format=1, relief=relief)))
    c = [str(C26 if arm == 'today' else NEWCLI), 'develop', 'G:/strehl-work/qf-keyarea/in/%s.tiff' % photo, '--recipe', str(rec), '--side-files', '--out', str(out), *FORMAT[fmt][1:]]
    return c + (['--seed-ground-key'] if photo == 'jav' else []) + (['--long-edge', '1024'] if small else [])
def one(photo, fmt, relief, arm, small=False):
    OUT.mkdir(parents=True, exist_ok=True); out = OUT / ('%s-%s-r%s-%s%s' % (photo, fmt, relief, arm, FORMAT[fmt][0])); out.unlink(missing_ok=True)
    cmd = command(photo, fmt, relief, arm, out, small)
    t = time.perf_counter(); p = subprocess.Popen(cmd, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, creationflags=0x08000000 | common.PRIORITY)      # START
    with Peak(p.pid) as m: words = p.communicate()[0]; t = time.perf_counter() - t                                                                                      # STOP
    if p.returncode: raise RuntimeError(words[-600:])
    r = dict(arm='%s %s Relief %s, %s' % (photo, fmt.upper(), relief, arm), step='', seconds=t, private=max(m.private, m.system), working=m.working, before=0, picture=sha(out)[:12], bytes=out.stat().st_size, counted=True, readings=m.n)
    out.unlink(); return r
def plan(timing):
    """(photograph, format, Relief, arm) in their order, arms taken back and forth."""
    def rounds(n, cells): return [c for i in range(n) for c in (cells if i % 2 == 0 else cells[::-1])]
    if timing == 4: return rounds(6, [(p, 'tiff', 1, x) for p in PHOTO for x in ('today', 'off')])
    if timing == 7: return rounds(4, [(p, 'tiff', r, x) for p in PHOTO for r in (0, 1) for x in ('today', 'off', 'keep')]) + rounds(3, [(p, 'hdr', 1, x) for p in PHOTO for x in ('today', 'off', 'keep')])
    if timing == 8: return rounds(4, [('dfly', 'tiff', 1, x) for x in ('off', 'keep', 'lasso256', 'stroke')]) + rounds(3, [('dfly', 'hdr', 1, x) for x in ('keep', 'lasso256', 'stroke')])
def check():
    cells = sorted({c for k in (4, 7, 8) for c in plan(k)}); got, good = {}, True
    for c in cells:
        r = one(*c, small=c[1] == 'hdr'); got[c] = r['picture']; ok = r['readings'] > 5 and r['private'] > 6e8; good = good and ok      # the decoded master alone is more
        say(r['arm'], 'at 1024 px' if c[1] == 'hdr' else 'full size', r['picture'], r['bytes'], 'bytes | memory read from start to end:', ok)
    for p, f, r in sorted({c[:3] for c in cells}):
        have = {a: h for (q, g, s, a), h in got.items() if (q, g, s) == (p, f, r)}
        same = have['today'] == have['off']; apart = len(set(have.values())) == len(have) - 1; good = good and same and apart
        say(p, f, 'Relief', r, '| today and off are the same file:', same, '| every area gives another one:', apart, sorted(have))
    n = {x: len(json.load(open(S / f'rec/new/dfly-{x}.strehl-edits.json'))['regions'][0]['shape']['points']) for x in ('lasso256', 'stroke')}
    say('points:', n); return good and n == dict(lasso256=256, stroke=1024)
if __name__ == '__main__':
    if sys.argv[1:] != ['--check']: raise SystemExit(__doc__)
    with held('exports check', 14.0): fine = check()
    say('exports.py: every arm does what it says:', fine); raise SystemExit(0 if fine else 1)
