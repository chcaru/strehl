"""pairs.py <release|fast> <winner fold> <window folder> [rounds] : from "the text is changed" to "the picture is there".
The same change made twice, back to back: as a patch handed in, and in the engine's source, built and run. Three
changes, each made <rounds> times with another number: D which planes are read (strehl-cli), A the vote in the
shader (strehl-gpu), B and C the vote on the processor (strehl-core). Waiting for the shared lock is not counted.
The builds come first, one after the other; then the two folds of each pair, back to back.
`fast` builds without LTO, incrementally, in many pieces: the quickest native build I know of. Needs STD (make.sh)."""
import json, os, pathlib, re, shutil, subprocess, sys, time
import psutil
import measure
kind, winner, window = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]); rounds = int((sys.argv[4:] or ['3'])[0])
here = pathlib.Path(__file__).parent; tree = here.parents[2]; G = measure.G; P = G / 'patches' / 'pairs'
target = G / ('target' if kind == 'release' else 'target-fast'); exe = target / 'release' / 'strehl.exe'
open(G / 'temp' / f'pairs-{kind}.once', 'x').close()      # one at a time: each changes the tree and puts it back
env = os.environ | dict(CARGO_TARGET_DIR=str(target), CARGO_INCREMENTAL='0')
if kind == 'fast': env |= dict(CARGO_INCREMENTAL='1', CARGO_PROFILE_RELEASE_LTO='off', CARGO_PROFILE_RELEASE_CODEGEN_UNITS='256')
SHADER, CORE, CLI = (tree / 'crates' / p for p in ('strehl-gpu/src/fold.wgsl', 'strehl-core/src/pyramid.rs', 'strehl-cli/src/merge_cmd/window.rs'))
own = {f: f.read_bytes() for f in (SHADER, CORE, CLI)}
SPEC = '--as-filled'


def timed(cmd, **kw):
    psutil.cpu_percent(None); t = time.perf_counter()
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf8', errors='replace', **kw)
    return p, round(time.perf_counter() - t, 2), psutil.cpu_percent(None)


def build(change, text):
    change.write_bytes(text.replace('\r\n', '\n').encode())
    p, s, load = timed(['cargo', 'build', '--release', '--locked', '--jobs', '6', '-p', 'strehl-cli', '--bin', 'strehl'], env=env, cwd=tree)
    assert p.returncode == 0, p.stderr[-1500:]
    return s, load, re.findall(r'Compiling (strehl\S*)', p.stderr)


def note(**row):
    row = dict(kind=kind, at=time.strftime('%Y-%m-%d %H:%M:%S')) | row; print(json.dumps(row), flush=True)
    with open(here / 'numbers' / 'pairs.jsonl', 'a', newline='\n') as f: f.write(json.dumps(row) + '\n')


def make(reach, form):
    out = P / f'near{reach}.{form}'
    std = os.environ['STD']; root = subprocess.run(['rustc', '+1.98.0', '--print', 'sysroot'], capture_output=True, text=True).stdout.strip()
    lld = root + '/lib/rustlib/x86_64-pc-windows-msvc/bin/rust-lld.exe'
    wasm = ['--target', 'wasm32-unknown-unknown', '--sysroot', std, '-C', 'linker=' + lld, '-C', 'target-feature=+simd128'] if form == 'wasm' else []
    p, s, load = timed(['rustc', '+1.98.0', '--edition', '2024', '-C', 'opt-level=3', '-C', 'panic=abort', '-C', 'codegen-units=1', '-C', 'strip=symbols',
                        '--crate-type', 'cdylib', *wasm, '-o', str(out), str(P / str(reach) / 'near.rs')])
    assert p.returncode == 0, p.stderr
    return out, s, load


def pair(route, r, patch, make_s, native, options=()):
    """Keep the built program and go on; the folds of all pairs run at the end, each pair back to back."""
    kept = G / 'bin' / f'pairs-{kind}-{route}{r}.exe'; shutil.copy(exe, kept)
    PAIRS.append((route, r, patch, make_s, native, list(options), kept.name))
    note(route=route, round=r, made=make_s, build=native[0], build_load=native[1], compiled=native[2])


def folds():
    for i in range(0, len(PAIRS), 6):
        ticket = measure.acquire('pairs')
        try:
            for route, r, patch, make_s, native, options, program in PAIRS[i:i + 6]:
                a = measure.fold(NOW, window, [SPEC, '--patch', str(patch), *options], G / 'out' / 'pairs-patch')
                b = measure.fold(program, window, [SPEC, *options], G / 'out' / 'pairs-native')
                note(route=route, round=r, patch=dict(make=make_s, run=a['wall'], all=round(make_s + a['wall'], 2), load=a['load'], fold=a, bytes=patch.stat().st_size),
                     native=dict(build=native[0], build_load=native[1], compiled=native[2], run=b['wall'], all=round(native[0] + b['wall'], 2), load=b['load'], fold=b),
                     same=a.get('light') == b.get('light') and not a['exit'] and not b['exit'])
        finally:
            measure.release(ticket)


NOW, PAIRS = 'strehl-sock2.exe', []
for r in range(1, rounds + 1):
    subprocess.run([sys.executable, str(here / 'make-near.py'), winner, str(P / str(r + 3)), str(r + 3)], check=True)
try:
    if kind == 'fast':
        s = build(CLI, own[CLI].decode()); note(route='first build', native=dict(build=s[0], build_load=s[1]))
    text = own[CLI].decode().replace('\r\n', '\n'); mark = '    let mut kept = Kept::open(&args.kept, &head, args.leave_out)?;\n'; assert text.count(mark) == 1
    for r in range(1, rounds + 1):
        patch = P / f'planes{r}.lua'
        patch.write_text(f'function take(p) return p.number >= 30 and p.number <= {100 + r} or p.number % 3 == 0 end\n')
        n = build(CLI, text.replace(mark, mark + f'    kept.frames.retain(|f| (30..={100 + r}).contains(&f.index) || f.index % 3 == 0);\n'))
        pair('D', r, patch, 0.0, n)
    CLI.write_bytes(own[CLI])
    text = own[SHADER].decode().replace('\r\n', '\n'); at = text.index('fn level(@builtin'); at = text.rindex('@compute', 0, at); end = text.index('\n}\n', at) + 3
    for r in range(1, rounds + 1):
        patch = P / str(r + 3) / 'near.wgsl'
        n = build(SHADER, text[:at] + patch.read_text() + text[end:])
        pair('A', r, patch, 0.0, n)
    SHADER.write_bytes(own[SHADER])
    text = own[CORE].decode().replace('\r\n', '\n'); mark = '                    // A vote handed in, if there is one: once a level.\n'; assert text.count(mark) == 1
    for r in range(1, rounds + 1):
        lib, module = make(r + 3, 'dll'), make(r + 3, 'wasm')
        # In the program its own `vote` symbol would meet another's: the library's export goes.
        (P / str(r + 3) / 'near-own.rs').write_text((P / str(r + 3) / 'near.rs').read_text().replace('#[unsafe(no_mangle)]\n', ''))
        n = build(CORE, text.replace(mark, '''                    {
                        #[allow(dead_code, missing_docs, clippy::all)]
                        mod near {
                            include!("%s");
                        }
                        use rayon::prelude::*;
                        let plane = crate::sockets::plane();
                        let width = sz.width as u32;
                        w.par_chunks_mut(8192).enumerate().for_each(|(c, w)| {
                            let first = (c * 8192) as u32;
                            let at = near::At { plane, level: k as u32, width, first, rest: [0.0; 5] };
                            let no = std::ptr::null();
                            // SAFETY: `w` is a whole slice; the others are not read.
                            unsafe { near::vote(&at, w.len() as u32, no, no, w.as_mut_ptr()) }
                        });
                    }
''' % (P / str(r + 3) / 'near-own.rs').as_posix() + mark))
        pair('C', r, lib[0], lib[1], n, ['--on', 'processor']); pair('B', r, module[0], module[1], n, ['--on', 'processor'])
finally:
    for f, b in own.items():
        if f.read_bytes() != b: f.write_bytes(b)
folds()
