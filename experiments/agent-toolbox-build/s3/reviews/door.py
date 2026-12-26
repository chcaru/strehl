"""door.py <group>: texts put to the door of `strehl window --rule`. The kept window is a stub without its planes, so a text
that is let through ends at the missing file and nothing is folded. Each child is watched: over 6 GB or 90 s it is ended."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.stdout.reconfigure(encoding='utf8')
import json, os, pathlib, shutil, subprocess, time
import psutil

G = pathlib.Path('G:/strehl-work/tb-review-s3')
P = pathlib.Path('G:/strehl-work/tb-build-s3/bin/strehl-s3d.exe')
STUB = G / 'stub'
if not (STUB / 'window.json').exists():
    shutil.copy('G:/strehl-work/tb-build-s3/home/store/531e6a02b6ae96ffe5af4cbe/window.json', STUB)
HEAD = json.loads((STUB / 'window.json').read_text())
NEARS = G / 'rules' / 'stub-near.f32'
w, h = HEAD['rect'][2:]
NEARS.write_bytes(b'\0' * (w * h * 16))


def bounds(body, before=''):
    return f'{before}\nfn bounds(h: Here) -> vec2f {{\n{body}\nreturn vec2f(1.0);\n}}\n'


def run(name, text, fields=(), more=(), raw=None):
    f = G / 'rules' / f'{name}.wgsl'
    f.write_bytes(raw if raw is not None else text.encode())
    out = G / 'out' / 'door'
    shutil.rmtree(out, ignore_errors=True)
    cmd = [str(P), 'window', str(STUB), '--filled-by', HEAD['build'][:12], '--rule', str(f), '--out', str(out)]
    for n in fields:
        cmd += ['--field', f'{n}={NEARS}']
    t = time.time()
    p = subprocess.Popen(cmd + list(more), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    peak, ended = 0, ''
    q = psutil.Process(p.pid)
    while p.poll() is None:
        try:
            peak = max(peak, q.memory_info().peak_pagefile)
        except psutil.Error:
            break
        if peak > 6 * 2 ** 30 or time.time() - t > 90:
            ended = 'ENDED BY ME'; p.kill(); break
        time.sleep(.02)
    said = p.communicate()[0].decode('utf8', 'replace')
    err = said[said.find('Error'):].replace(str(f), name) if 'Error' in said else said[-300:]
    through = 'planes.bin' in err
    row = dict(probe=name, exit=p.returncode, let_through=through, peak_gb=round(peak / 2 ** 30, 2), seconds=round(time.time() - t, 1),
               ended=ended, said='' if through else err[:330])
    print(row['probe'], row['exit'], 'THROUGH' if through else 'refused', row['peak_gb'], row['seconds'], ended, row['said'].replace(chr(10), ' | ')[:170], flush=True)
    with open(G / 'door.jsonl', 'a', encoding='utf8') as j:
        j.write(json.dumps(row) + '\n')
    return row


def names():
    run('plain', bounds(''))
    run('u2028-ends-a-comment', '// x\u2028fn max(a: f32, b: f32) -> f32 { return 9.0; }\n' + bounds('let a = max(h.x, 1.0);'))
    run('lone-cr-ends-a-comment', '// x\rfn min(a: f32, b: f32) -> f32 { return 9.0; }\n' + bounds('let a = min(h.x, 1.0);'))
    run('comment-slash-star-slash', '/*/ */ fn clamp(a: i32, b: i32, c: i32) -> i32 { return 1000000000; } /*/ */ */\n' + bounds(''))
    run('comment-nested-stars', '/***/fn clamp(a: i32, b: i32, c: i32) -> i32 { return 1000000000; }\n' + bounds('let q = clamp(1, 2, 3);'))
    for n in ('clamp', 'floor', 'select', 'rule_hull', 'rule_clamp', 'acc_ld', 'P', 'p', 'rgbw', 'RULE_NONE_LOW', 'Here', 'i32', 'atomicAdd'):
        run(f'own-{n}', f'fn {n}(a: f32) -> f32 {{ return a; }}\n' + bounds(f'let q = {n}(1.0);'))
    run('own-alias-u32', 'alias u32 = i32;\n' + bounds(''))
    run('own-struct-P', 'struct P { a: f32 }\n' + bounds(''))
    run('read-work', bounds('let a = work[1];'))
    run('read-params', bounds('let a = p.a.x;'))
    run('own-binding', '@group(0) @binding(1) var<storage, read_write> w: array<f32>;\n' + bounds(''))
    run('storage-var-inside', bounds('var<storage> a: f32;'))
    run('private-var', 'var<private> a: f32;\n' + bounds(''))
    run('ptr-into-storage', 'fn g(a: ptr<storage, array<f32>, read_write>) -> f32 { return 1.0; }\n' + bounds(''))
    run('atomic', bounds('atomicAdd(&rule_counts[0], 1u);'))
    run('subgroup', bounds('let a = subgroupAdd(h.x);'))
    run('discard', bounds('discard;'))
    run('field-next-array', bounds('let a = field(NEAR + 1u, h); if a + field(FAR, h) > 1.0 { return vec2f(0.0); }'), ('near', 'far'))
    run('field-number-99', bounds('if field(NEAR * 0u + 99u, h) > 1.0 { return vec2f(0.0); }'), ('near',))
    run('field-literal', bounds('let a = field(1u, h);'), ('near',))
    for n in ('near;fn max', 'near\n', 'NEAR', 'near//', 'rgbw', '../near', ''):
        run('name-' + ''.join(c if c.isalnum() else '-' for c in n), bounds('let a = field(NEAR, h);'), (n,))
    run('nan', bounds('let z = h.x * 0.0; return vec2f(z / z, 1.0 / z);'))
    run('nan-written', bounds('return vec2f(bitcast<f32>(0x7fc00000u), 0.0);'))
    run('inf-written', bounds('return vec2f(1.0 / 0.0, 0.0);'))
    run('placebo-of-own-plane', 'struct Q { plane: f32, b: f32 }\n' + bounds('let q = Q(3.0, h.x); if q.plane > h.x { return vec2f(0.0); }'), (), ('--placebo', '3'))
    run('placebo-no-plane', bounds('if h.x > 3.0 { return vec2f(0.0); }'), (), ('--placebo', '3'))
    run('plane-by-pointer', bounds('var g = h; let q = &g; if (*q).plane > 3.0 { return vec2f(0.0); }'), (), ('--placebo', '3'))
    run('bom', '', raw=b'\xef\xbb\xbf' + bounds('').encode())
    run('crlf-line-4', bounds('\n\nlet a = nope;').replace('\n', '\r\n'))
    run('not-utf8', '', raw=b'fn bounds \xff')
    run('kb-100', '// ' + 'x' * 100_000 + '\n' + bounds(''))
    run('kb-100-rule', bounds('var a = h.x;\n' + 'a = a * 1.5;\n' * 8000))
    run('kb-60-one-line', bounds('let a = ' + ' + '.join(['h.x'] * 9900) + ';'))
    for m in (('--finish',), ('--on', 'processor'), ('--on', 'both'), ('--without', 'clamp'), ('--set', 'STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast')):
        run('with' + '-'.join(m)[:20].replace('=', '-'), bounds('if h.x > 3.0 { return vec2f(0.0); }'), (), m)


def loops():
    for n, body in (('while', 'var i = 0; while i < 9 { i++; }'), ('for', 'for (var i = 0; i < 9; i++) { }'), ('loop', 'loop { break; }'),
                    ('loop-continuing', 'loop { continuing { break if true; } }'), ('loop-in-switch', 'switch 1 { default: { loop { } } }'),
                    ('loop-after-return', 'return vec2f(1.0); loop { }')):
        run(n, bounds(body))
    run('recursion', 'fn one1(x: f32) -> f32 { return two2(x); }\nfn two2(x: f32) -> f32 { return one1(x); }\n' + bounds('let y = one1(h.x);'))
    run('self-recursion', 'fn one1(x: f32) -> f32 { return one1(x); }\n' + bounds('let y = one1(h.x);'))
    run('bounds-calls-itself', bounds('return bounds(h);'))
    run('loop-in-helper', 'fn one1(x: f32) -> f32 { loop { } return x; }\n' + bounds('let y = one1(h.x);'))
    run('uncalled-helper', 'fn one1(x: f32) -> f32 { return x; }\n' + bounds(''))


def size():
    for n in (10 ** 6, 10 ** 7, 10 ** 8):
        run(f'fold-a-zero-table-{n}', bounds(f'let a = -array<f32, {n}>();'))
    run('zero-table-named', bounds('var a: array<f32, 100000000>;'))
    for n in (200, 1000, 3000, 5400):
        run(f'else-if-{n}', bounds('let b = h.x > 3.0;\nif b {}' + '\nelse if b{}' * n))
    for n in (1, 10, 100, 700):
        reads = '\n'.join(f'var t{i}: A; t{i}[k] = s; s += t{i}[k + 1u];' for i in range(n))
        run(f'free-tables-{n}', bounds(f'let k = u32(h.x) % 1000u; var s = h.y;\n{reads}\nif s > 1e9 {{ return vec2f(0.0); }}', 'alias A = array<f32, 1024>;'))
    run('one-big-struct', bounds('var s: S; let k = u32(h.x) % 1000u; s.a00[k] = 1.0;', 'alias A = array<f32, 1024>;\nstruct S { '
        + ', '.join(f'a{i:02}: A' for i in range(100)) + ' }'))


globals()[sys.argv[1]]()
