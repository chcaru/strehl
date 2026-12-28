"""Second look: each cure of the round behind RV_MUT=<name>, and a sweep of designs held against the bound. Undone by git checkout."""
import pathlib
src = open('G:/strehl-work/tb-review-engine-recipe/mutate.py').read().split("sub(Q, 'if recipe.format")[0]; exec(src)
sub(F, '            optical_restore::ensure_designed(&kernels)\n                .with_context(|| file.display().to_string())\n                .with_context(none)?;',
    '            if !rv("bound") {\n                optical_restore::ensure_designed(&kernels)\n                    .with_context(|| file.display().to_string())\n                    .with_context(none)?;\n            }')
for name, a in (('radius', 'if !(4..=MAX_RADIUS).contains(&k.radius) {'), ('sum', 'if (sum - 1.0).abs() > 1e-4 {'), ('sym', 'if (k.taps.iter().zip(k.taps.iter().rev())).any(|(a, b)| (a - b).abs() > 1e-5) {'), ('lift', 'if lift() > 1.25 * MAX_GAIN {')):
    sub(O, a, f'if !restore_from::rv("{name}") && ' + (a[3:-2] if a[3] == '!' else '(' + a[3:-2] + ')') + ' {')
sub(F, '        None => bail!(', '        None if rv("unnamed") => {}\n        None => bail!(')
sub(F, '    let Some(here) = here else {', '    if here.is_none() && rv("window-unnamed") { return Ok(()); }\n    let Some(here) = here else {')
sub(F, '    taken().ok().flatten().map(|taken| taken.sha)', '    if rv("hash") {\n        use sha2::Digest;\n        return named().and_then(|f| std::fs::read(f).ok()).map(|b| sha2::Sha256::digest(b).iter().map(|b| format!("{b:02x}")).collect());\n    }\n    taken().ok().flatten().map(|taken| taken.sha)')
sub(F, '"write in a copy of the file \\"files\\": \\"{here}\\", and name the copy. Not in the file \\\n         itself: a kept window refuses its own record once a hand has changed it"\n    );',
    '"write in a copy of the file \\"files\\": \\"{here}\\", and name the copy. Not in the file \\\n         itself: a kept window refuses its own record once a hand has changed it"\n    );\n    let copy = if rv("advice") { copy.replace("in a copy of the file", "in the file") } else { copy };')
sub(O, 'let whose = match restore_from::taken()? {', 'let whose = match restore_from::taken()?.filter(|_| !restore_from::rv("line")) {')
p = R / O; t = p.read_bytes().decode()
t += '''
#[cfg(test)]
mod rv_sweep {
    use super::*;
    #[test]
    fn rv_sweep_of_designs() {
        let centres = core::centres();
        let mut runs = Vec::new();
        for cutoff in [0.2, 0.3, 0.42, 0.55, 0.68, 0.76, 0.88, 1.2, 2.0] {
            for sigma in [0.3, 0.35, 0.7, 3.0] {
                for alpha in [1.0, 3.0] {
                    for snr in [1.0, 1e4, 1e9] {
                        for floor in [1.0, 0.3, 0.05] {
                            runs.push((cutoff, sigma, alpha, snr, floor));
                        }
                    }
                }
            }
        }
        let rows: Vec<_> = runs.into_par_iter().map(|(cutoff, sigma, alpha, snr, floor)| {
            let model = core::ChannelModel {
                cutoff,
                transfer: centres.iter().map(|f| (1.0 - (1.0 - floor) * (f / 0.5).min(1.0)).max(floor)).collect(),
                log_a: (snr as f64).ln(), alpha, noise: vec![1.0; centres.len()], gather: None,
            };
            let k = core::kernel(&core::gain_grid(&model, 128, sigma, MAX_GAIN), 128, MAX_RADIUS, TOLERANCE, (0.25, 0.40));
            let lift = core::kernel_response(&k, 128).iter().fold(0.0f64, |m, r| m.max(r.abs()));
            let sum: f64 = k.taps.iter().map(|t| f64::from(*t)).sum();
            let r = k.radius;
            let said = ensure_designed(&KernelSet(std::array::from_fn(|_| Taps { radius: k.radius, taps: k.taps.clone() })));
            (lift, (sum - 1.0).abs(), r, said.err().map(|e| format!("{cutoff} {sigma} {alpha} {snr} {floor}: {e:#}")))
        }).collect();
        let most = rows.iter().fold(0.0f64, |m, r| m.max(r.0));
        let off = rows.iter().fold(0.0f64, |m, r| m.max(r.1));
        let bad: Vec<_> = rows.iter().filter_map(|r| r.3.clone()).collect();
        println!("SWEEP {} designs | radius {}..{} | lift at most {most:.3} | over 8: {} | sum off by at most {off:.2e} | refused {}", rows.len(),
            rows.iter().map(|r| r.2).min().unwrap(), rows.iter().map(|r| r.2).max().unwrap(), rows.iter().filter(|r| r.0 > 8.0).count(), bad.len());
        for b in bad.iter().take(12) { println!("REFUSED {}", &b[..b.len().min(160)]); }
    }
}
'''
p.write_bytes(t.encode())
