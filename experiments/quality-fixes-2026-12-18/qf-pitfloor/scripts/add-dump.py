"""Puts the diagnostic dump of lane qf-haze into this tree for one build, or takes it out.     python -B add-dump.py on | off
Never to be committed. It only reads the device: every folded frame's planes and luma variance (STREHL_HAZE_PLANES=off leaves them out), every finish's planes and blend maps."""
import pathlib
import shutil
import subprocess
import sys

T = pathlib.Path(__file__).resolve().parents[4]
SRC, LIB = T / 'crates/strehl-gpu/src', T / 'crates/strehl-gpu/src/lib.rs'
if sys.argv[1] == 'off':
    subprocess.run(['git', '-C', str(T), 'checkout', '--', 'crates/strehl-gpu/src/lib.rs'], check=True)
    (SRC / 'haze-dump.rs').unlink(missing_ok=True)
    sys.exit()
shutil.copyfile(T / 'experiments/quality-fixes-2026-12-18/qf-haze/scripts/haze-dump.rs', SRC / 'haze-dump.rs')
s = LIB.read_bytes().decode()
eol = '\r\n' if '\r\n' in s else '\n'
s = s.replace('\r\n', '\n')
assert 'haze_dump' not in s


def put(old, new, after=None):
    global s
    at = s.index(after) if after else 0
    head, tail = s[:at], s[at:]
    assert tail.count(old) >= 1 and (after or tail.count(old) == 1), (old, tail.count(old))
    s = head + tail.replace(old, new, 1)


put('pub mod group_check;\n', 'pub mod group_check;\n#[path = "haze-dump.rs"]\nmod haze_dump;\n')
fold = '// The glint layer measures the depth energies inside the fold.\n'
assert s.count(fold) == 1
put('        self.record_fold(\n', '''        let haze = haze_dump::on()
            .filter(|_| std::env::var("STREHL_HAZE_PLANES").as_deref() != Ok("off"))
            .map(|d| (d, haze_dump::pass(self.folded_frames as usize)));
        if let Some((d, pass)) = haze {
            let first = std::mem::replace(&mut rec, Recorder { calls: Vec::new() });
            let s0 = self.layout.sizes[0];
            self.submit(first);
            let regions: Vec<(u32, usize)> = dst.iter().map(|&p| (p, s0.pixels())).collect();
            let got = self.read_work(&regions)?;
            let refs: Vec<&[f32]> = got.iter().map(Vec::as_slice).collect();
            let name = format!("p{pass}-f{:03}", self.folded_frames);
            d.crop(&name, &refs, s0.width, s0.height, 0);
            d.note(&format!(
                "frame pass {pass} n {} acc {} beta {:?} p {:?} gate {} ratio {}",
                self.folded_frames,
                self.target,
                scalars.iter().map(|s| s.beta).collect::<Vec<_>>(),
                scalars.iter().map(|s| s.p).collect::<Vec<_>>(),
                scalars[0].gate,
                scalars[0].ratio
            ));
        }
        self.record_fold(
''', fold)
put('        for (region, unit) in l.null.iter().zip(null_units.unwrap_or(&[])) {\n', '''        let l = &self.layout;
        for (region, unit) in l.null.iter().zip(null_units.unwrap_or(&[])) {
''', fold)
put('            self.submit(rec);\n            None\n        };\n', '''            self.submit(rec);
            None
        };
        if let Some((d, pass)) = haze {
            // Level 0 of the variance pyramid is still the frame's own.
            let s0 = self.layout.sizes[0];
            let got = self.read_work(&[(self.layout.var_lv[0], s0.pixels())])?;
            let name = format!("p{pass}-f{:03}", self.folded_frames);
            d.crop(&name, &[&got[0]], s0.width, s0.height, 0);
        }
''', fold)
put('        self.submit(rec);\n        self.read_work(&regions)\n    }\n', '''        self.submit(rec);
        let out = self.read_work(&regions)?;
        if let Some(d) = haze_dump::on()
            && self.layout.sizes[0].width > 4000
        {
            let n = haze_dump::next_finish();
            let s0 = self.layout.sizes[0];
            let refs: Vec<&[f32]> = out.iter().map(Vec::as_slice).collect();
            d.crop(&format!("finish{n}"), &refs, s0.width, s0.height, 0);
            for (k, b) in plan.blends.iter().enumerate() {
                if let Some(b) = b {
                    let s = self.layout.sizes[k];
                    d.crop(&format!("finish{n}-blend{k}"), &[b], s.width, s.height, k);
                }
            }
            d.note(&format!(
                "finish {n} acc {} inv_n {} frames {}",
                self.target, plan.inv_n, self.folded_frames
            ));
        }
        Ok(out)
    }
''', '// A lifted fold: every plane collapsed, the lift undone per colour,\n')
LIB.write_bytes(s.replace('\n', eol).encode())
