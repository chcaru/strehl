"""ONE whole render of a real stack, today or with the cure, on the card. ONLY STARTED BY THE ROOT'S WAITER.

  python -B job2.py run <subject>-<arm> <GB free> -- python -u -B whole.py <subject> <unset|cure>
  python -B whole.py <subject> <unset|cure> --dry        everything up to the start of the program; no shot is touched

The two arms of a subject have one program, one placement map and one set of switches; `cure` adds the lines of CURE. The switches of a
subject are those of its chosen master, and `unset` must make that master again. `scarab cure3` is the cure with the glint layer's limit at 3. Stacks are named by label: no folder is printed."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import hashlib, json, os, pathlib, shutil, subprocess, time, tomllib
P = pathlib.Path('G:/strehl-work/qf-pitcard'); G = P / 'whole'
PROGRAM, SHA = P / 'bin/strehl-last.exe', '3b821beb8b277fcd3a9b39c283c661e69cedda40f4890314349090e5342aaa94'
TREE = pathlib.Path('C:/strehl-scratch/impl/wt/qf-pitcard')
C27 = pathlib.Path('G:/strehl-work/qf-c27/masters')
# What the desktop sets for a four-shot stack, as every chosen master had it; the pace is this PC's and changes no byte.
DESKTOP = dict(STREHL_UI_PROGRESS='1', STREHL_TEMPORAL_ENERGY='off', STREHL_DEPTH_MAP='on', STREHL_ALIGN_TILES='infocus',
               STREHL_HIGHLIGHT_SHIFT='fallback', STREHL_TONE_GROUND='key', STREHL_GROUND_REGION='robust', STREHL_PIXEL_SHIFT='remosaic',
               STREHL_PIXEL_SHIFT_ASSEMBLY='refused', STREHL_RESTORE_GLINTS='carry')
# `on` folds on the card or ends; `auto`, which the masters had, would go to the processor without a word that stops it.
PACE = dict(STREHL_GPU_FOLD='on', STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='512', STREHL_PYRAMID_WORKERS='2')
CHOSEN = dict(STREHL_GLINT_LAYER_RING='layer', STREHL_PYRAMID_COARSE_EVIDENCE='relative-contrast', STREHL_SITE_HITS='reject')
HAZE, PITS = dict(STREHL_PYRAMID_COARSE_EVIDENCE='relative-contrast'), dict(STREHL_PYRAMID_PITS='two-reads')
# subject: label in stacks.json, switches of its chosen master, that master, the cure
SUBJECT = {'dragonfly': ('dragonfly', {}, C27 / 'dragonfly/unset', HAZE | PITS),
           'beetle': ('beetle', CHOSEN, C27 / 'black-jewel-beetle/ring-floor-hits', PITS | dict(STREHL_PYRAMID_COARSE_EVIDENCE_FINEST='1')),
           'scarab': ('green-scarab', CHOSEN, C27 / 'green-scarab/ring-floor-hits', PITS)}


def sha(f):
    h = hashlib.sha256()
    with open(f, 'rb') as s:
        while b := s.read(1 << 24): h.update(b)
    return h.hexdigest()


subject, arm = sys.argv[1:3]; dry = '--dry' in sys.argv; assert arm in ('unset', 'cure') or (subject, arm) == ('scarab', 'cure3')
label, chosen, before, cure = SUBJECT[subject]
stack, placed = json.loads(pathlib.Path('G:/strehl-work/tb3-window/stacks.json').read_text('utf-8'))[label]
old = json.loads((before / 'run.json').read_text('utf-8'))
switches = chosen | (cure if arm != 'unset' else {}) | (dict(STREHL_GLINT_LAYER_CONSERVE='3') if arm == 'cure3' else {})
if old['set'] != chosen: sys.exit(f'NOT STARTED: the chosen master has other switches: {old["set"]}')
if (got := sha(PROGRAM)) != SHA: sys.exit(f'NOT STARTED: another program, {got}')
known = tomllib.loads((TREE / 'crates/strehl-cli/src/switches.toml').read_text('utf-8')); inside = PROGRAM.read_bytes()
for k, v in (DESKTOP | PACE | switches).items():
    if k.encode() not in inside: sys.exit(f'NOT STARTED: the program does not know {k}')
    if k in known and known[k].get('values') and v not in known[k]['values']: sys.exit(f'NOT STARTED: {k} has no word {v}')
if strange := [k for k in switches if k not in known]: sys.exit(f'NOT STARTED: no such switch: {strange}')
if not (stack and os.path.isfile(placed)): sys.exit('NOT STARTED: the stack or its placement map is not named')
same_map = sha(placed) == old['map_sha256']
out, work = G / f'{subject}-{arm}', G / 'work' / f'{subject}-{arm}'
if (out / 'master.tiff').exists(): sys.exit(f'NOT STARTED: {out} holds a master')
room = shutil.disk_usage(G).free / 2 ** 30
if room < 10: sys.exit(f'NOT STARTED: {room:.0f} GB free on G:')
for d in (out, work, G / 'tmp', G / 'local'): d.mkdir(parents=True, exist_ok=True)
(out / 'writable').write_bytes(b'a'); (out / 'writable').unlink()
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env |= DESKTOP | PACE | switches | dict(LOCALAPPDATA=str(G / 'local'), TEMP=str(G / 'tmp'), TMP=str(G / 'tmp'), STREHL_CACHE_DIR=str(work / 'cache'),
                                        STREHL_WARPMAP=str(work / 'warpmap.txt'), STREHL_HIGHLIGHT_REPORT=str(work / 'highlights.jsonl'))
version = subprocess.run([PROGRAM, '--version'], env=env, capture_output=True, text=True)
print(f'{subject} {arm}: stack `{label}` is named; switches {switches or "none beyond the desktop"}; its map is '
      f'{"the chosen master" + chr(39) + "s" if same_map else "NOT the chosen master" + chr(39) + "s but the kept window" + chr(39) + "s"}')
print(f'  {version.stdout.strip()} {got[:12]} exit {version.returncode}; pace {" ".join(k[7:] + "=" + v for k, v in PACE.items())}; out {out} takes a file; {room:.0f} GB free on G:')
if dry: print('  DRY: nothing was started'); sys.exit(version.returncode)
shutil.rmtree(work, ignore_errors=True); work.mkdir(parents=True); shutil.copyfile(placed, work / 'warpmap.txt')
began = time.time()
with open(out / 'render.log', 'w', encoding='utf-8') as log:
    done = subprocess.run([PROGRAM, 'stack', stack, '--merge', 'pyramid', '--srgb', '--out', out / 'result.tiff', '--linear-master', out / 'master.tiff'],
                          env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
said = (out / 'render.log').read_text('utf-8', 'replace').splitlines()
for x in said:
    if x.startswith(('gpu fold', 'second read', 'coarse evidence', 'tone ')) or 'came out as in the first read' in x: print('  ' + x.replace(str(stack), '<stack>')[:300])
read = [x for x in said if 'planes once more, on the card' in x or 'came out as in the first read' in x]
master = sha(out / 'master.tiff') if (out / 'master.tiff').exists() else None
seen = dict(subject=subject, arm=arm, set=switches, exit=done.returncode, master_sha256=master, chosen_master_sha256=old['master_sha256'], equals_chosen=master == old['master_sha256'],
            the_chosen_map=same_map, second_read_lines=len(read), exe_sha256=got, seconds_not_a_timing=round(time.time() - began))
(out / 'run.json').write_text(json.dumps(seen, indent=1), 'utf-8'); print(json.dumps(seen))
shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if done.returncode == 0 and master and len(read) == (0 if arm == 'unset' else 2) else 1)
