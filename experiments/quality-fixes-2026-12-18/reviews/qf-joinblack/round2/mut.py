import re
p='G:/strehl-work/qf-review-joinblack/src2/crates/strehl-core/src/pyramid-one-exposure.rs'; s=open(p,newline='').read()
a='pub(super) const TIMES: f32 = 6.0;'; assert a in s
s=s.replace(a,'pub(super) static TIMES: std::sync::LazyLock<f32> = std::sync::LazyLock::new(|| std::env::var("PROBE_TIMES").map_or(6.0, |v| v.parse().unwrap()));').replace('        TIMES\n','        *TIMES\n').replace('        TIMES\r\n','        *TIMES\r\n')
open(p,'w',newline='').write(s)
p='G:/strehl-work/qf-review-joinblack/src2/crates/strehl-core/src/pyramid.rs'; s=open(p,newline='').read(); assert '(sq[i] - ONE_EXPOSURE_TIMES *' in s
s=s.replace('(sq[i] - ONE_EXPOSURE_TIMES *','(sq[i] - *ONE_EXPOSURE_TIMES *'); open(p,'w',newline='').write(s)
# the probes: the patch over 40 % of the frame
p='G:/strehl-work/qf-review-joinblack/r2/probe-one-exposure.rs'; s=open(p).read()
s=s.replace('const W: usize = 96;','const W: usize = 192;').replace('const H: usize = 80;','const H: usize = 96;').replace('/// Errors inside the patch','/// The flat patch lies at x from 100 to 176, 40 % of the frame: over half of it, and the rule goes out (last two tests).\nconst P0: usize = 100;\nconst P1: usize = 176;\n\n/// Errors inside the patch')
s=s.replace('for x in E..W - E','for x in P0 + E..P1 - E')
s=s.replace('let rim = |x: usize| x < 4;','let rim = |x: usize| !(P0..P1).contains(&x);').replace('if x < 4 { 100.0 }','if !(P0..P1).contains(&x) { 100.0 }').replace('x >= 4 && (blurred','(P0..P1).contains(&x) && (blurred')
s=s.replace('// A dark rim keeps the long exposure, so that a plane\'s own noise is found.','// Most of the frame keeps the long exposure, so that a plane\'s own noise is found.')
s=s.replace('for ground in [96, 60, 50, 46, 40, 36]','for ground in [192, 120, 100, 92, 80, 72]').replace('(96 - ground) as f32 / 96.0','(192 - ground) as f32 / 192.0').replace('[40usize, 60]','[80usize, 120]')
open(p,'w').write(s)
open('G:/strehl-work/qf-review-joinblack/src2/crates/strehl-core/src/probe-one-exposure.rs','w').write(s)
