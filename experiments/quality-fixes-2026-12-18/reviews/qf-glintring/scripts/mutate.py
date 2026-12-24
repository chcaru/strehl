"""Seven deliberate breaks, one at a time, in the review's own worktree; each built as the strehl-cli unit-test program.
    python mutate.py            -> G:/strehl-work/qf-review-glintring/bin/test-<name>.exe
The two files are put back after each build and compared with git at the end."""
import pathlib
import re
import shutil
import subprocess
import sys

W = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-glintring')
B = pathlib.Path('G:/strehl-work/qf-review-glintring/bin')
CLI, GPU = W / 'crates/strehl-cli/src/merge_cmd/glint-layer.rs', W / 'crates/strehl-gpu/src/fold.wgsl'
RING = '                            Ring::Layer => gv,\n'
BREAKS = {
    # the ring's reach: the mask grown one plane sample (2 px) further
    'wider': (CLI, '    let grown = max_filter(&core, gw, gh, s.radius);', '    let grown = max_filter(&core, gw, gh, s.radius + 1);'),
    'narrower': (CLI, '    let grown = max_filter(&core, gw, gh, s.radius);', '    let grown = max_filter(&core, gw, gh, s.radius - 1);'),
    # the ring's light 10 % too strong
    'light': (CLI, RING, '                            Ring::Layer => 1.1 * gv,\n'),
    # the mask one plane sample to the right of its glint
    'shifted': (CLI, '    let touched = mask.iter().filter(|m| **m > 0.0).count();',
                '    mask.rotate_right(1);\n    let touched = mask.iter().filter(|m| **m > 0.0).count();'),
    # the host's sum fused into one rounding; the device's weight in another form
    'host': (CLI, '                            *a += *b * *v;', '                            *a = (*b).mul_add(*v, *a);'),
    'device': (GPU, '    let wt = top + (bottom - top) * ty;\n    let planes = p.a.w;', '    let wt = top * (1.0 - ty) + bottom * ty;\n    let planes = p.a.w;'),
    # the switch: `layer` read as today's low-pass ring; and the default read as `layer`
    'word': (CLI, '        Some("layer") => Ring::Layer,\n', '        Some("layer") => Ring::LowPass,\n'),
    'default': (CLI, '        None | Some("lowpass") => Ring::LowPass,\n', '        Some("lowpass") => Ring::LowPass,\n        None => Ring::Layer,\n'),
}


def main():
    for name in sys.argv[1:] or BREAKS:
        path, a, b = BREAKS[name]
        keep = path.read_bytes()
        s = keep.decode('utf-8')
        nl = '\r\n' if '\r\n' in s else '\n'
        a, b = a.replace('\n', nl), b.replace('\n', nl)
        assert s.count(a) == 1, (name, s.count(a))
        try:
            path.write_bytes(s.replace(a, b).encode('utf-8'))
            r = subprocess.run(['C:/Program Files/Git/bin/bash.exe', 'C:/strehl-scratch/impl/qf-review-glintring/cargo.sh', 'mut-' + name, 'test', '--locked',
                                '--no-run', '--jobs', '6', '-p', 'strehl-cli', '--lib'])
            log = open('C:/strehl-scratch/impl/qf-review-glintring/checks/mut-%s.log' % name, encoding='utf-8', errors='replace').read()
            exe = re.findall(r'Executable .*\((.*?\.exe)\)', log)
            print(name, 'exit', r.returncode, 'strehl-cli compiled', 'Compiling strehl-cli' in log, exe[-1:], flush=True)
            if r.returncode:
                continue
            shutil.copyfile(exe[-1], B / ('test-%s.exe' % name))
        finally:
            path.write_bytes(keep)
    print(subprocess.run(['git', '-C', str(W), 'status', '--short'], capture_output=True, text=True).stdout or 'worktree clean')


main()
