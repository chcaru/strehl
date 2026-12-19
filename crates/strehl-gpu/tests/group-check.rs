//! The device group check (`strehl_gpu::group_check`, round-2 plan stage
//! Q13) against `strehl_core::pixel_shift` on the CPU, every number bit for
//! bit: fits (offset, residual, structure, gain, standard error) and the
//! whole witness (tile z^2, local displacement per tile, pair shifts per
//! quadrant, mean z^2). Groups at odd strides and sizes, negative shifts,
//! clipping and exposure gains, one whose offsets miss a parity (no
//! witness), and one of 1,200 x 900 photosites. The controls perturb the
//! device's summation order and must be caught. Needs a Vulkan GPU with
//! f64: `cargo test -p strehl-gpu --test group-check -- --ignored`.
use strehl_gpu::group_check::{self as gc, synthetic};

fn cases() -> Vec<synthetic::Case> {
    let mut v: Vec<synthetic::Case> = synthetic::CASES
        .iter()
        .map(|c| synthetic::Case {
            stride: c.stride,
            height: c.height,
            active: c.active,
            shifts: c.shifts,
            gains: c.gains,
            clip: c.clip,
        })
        .collect();
    v.push(synthetic::Case {
        stride: 1231,
        height: 917,
        active: [13, 9, 1200, 900],
        shifts: [(0, 0), (1, 0), (1, 1), (0, 1)],
        gains: [1.0, 0.98, 1.03, 0.995],
        clip: true,
    });
    v
}

#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn the_device_group_check_is_the_cpu_group_check() {
    let noise = synthetic::noise();
    for (k, case) in cases().iter().enumerate() {
        let frames = synthetic::group(case);
        let m = synthetic::views(&frames, case);
        for tile in [16usize, 64] {
            let cpu = gc::cpu_group_check(&m, 2, 2, tile, &noise);
            let dev = gc::group_check(&m, 2, 2, tile, &noise).expect("device group check");
            let (a, b) = (gc::check_bits(&cpu), gc::check_bits(&dev));
            assert_eq!(a.len(), b.len(), "case {k} tile {tile}: shapes");
            let differ = a.iter().zip(&b).filter(|(x, y)| x != y).count();
            assert_eq!(
                differ,
                0,
                "case {k} tile {tile}: {differ} of {} numbers differ",
                a.len()
            );
            // The planted groups register; the third misses a parity.
            assert_eq!(cpu.witness.is_some(), k != 2, "case {k}: {:?}", cpu.fits);
        }
    }
}

/// Lane gate-windows: the witness alone at offsets and gains measured
/// elsewhere (`gc::witness_at`) equals the CPU's at the same offsets and
/// gains, every number bit for bit, with gains moved off the fits'.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn the_device_witness_at_given_offsets_is_the_cpus() {
    let noise = synthetic::noise();
    let mut checked = 0;
    for (k, case) in cases().iter().enumerate() {
        let frames = synthetic::group(case);
        let m = synthetic::views(&frames, case);
        let cpu = gc::cpu_group_check(&m, 2, 2, 16, &noise);
        let Some(_) = cpu.witness else { continue };
        let mut offsets = [(0isize, 0isize); 4];
        let mut gains = [1.0f64; 4];
        for (j, f) in cpu.fits.iter().enumerate() {
            offsets[j + 1] = f.offset;
            gains[j + 1] = f.gain * 0.997;
        }
        for tile in [16usize, 64] {
            let want = strehl_core::pixel_shift::witness_without_ptc(
                &m,
                &offsets,
                &gains,
                |s| noise.variance(s),
                tile,
            );
            let got =
                gc::witness_at(&m, &offsets, &gains, 2, 2, tile, &noise).expect("device witness");
            let bits = |w| {
                gc::check_bits(&gc::DeviceGroupCheck {
                    fits: cpu.fits,
                    witness: Some(w),
                })
            };
            assert_eq!(bits(want), bits(got), "case {k} tile {tile}");
            checked += 1;
        }
    }
    assert!(checked >= 4, "{checked} witnesses compared");
}

/// The failing control: the device summing the normal equations' positions
/// backwards (control 1), each half tile row's pair sums backwards (control
/// 2), or each witness tile column by column (control 3) is the same
/// arithmetic in another order, and the comparison catches each on every
/// group with a witness. (Each tile's columns backwards went unnoticed on two
/// of these groups: their tile sums happened not to depend on that order.)
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn an_order_change_on_the_device_is_caught() {
    let noise = synthetic::noise();
    for (k, case) in cases().iter().enumerate().filter(|(k, _)| *k != 2) {
        let frames = synthetic::group(case);
        let m = synthetic::views(&frames, case);
        let cpu = gc::check_bits(&gc::cpu_group_check(&m, 2, 2, 64, &noise));
        let mirror = gc::group_check_with_control(&m, 2, 2, 64, &noise, 0).expect("device");
        assert_eq!(gc::check_bits(&mirror), cpu, "case {k}: the mirror itself");
        for control in [1u32, 2, 3] {
            let d = gc::group_check_with_control(&m, 2, 2, 64, &noise, control).expect("device");
            let bits = gc::check_bits(&d);
            let differ = bits.iter().zip(&cpu).filter(|(x, y)| x != y).count();
            assert!(differ > 0, "case {k}: control {control} went unnoticed");
            eprintln!(
                "case {k}: control {control} changed {differ} of {} numbers",
                cpu.len()
            );
        }
    }
}

#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn the_group_check_self_test_passes() {
    gc::self_test().expect("the device checks groups as the CPU does");
}

/// Lane qf-gate (Q13): with the gain term, the device's group check is the
/// CPU's, every number bit for bit, on every case, a case with a member 10 %
/// dimmer among them; the order controls are caught in this form too, and
/// the gain term's own self-test passes.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn the_device_gain_term_group_check_is_the_cpus() {
    let noise = synthetic::noise();
    let mut all = cases();
    all.push(synthetic::Case {
        stride: 203,
        height: 151,
        active: [10, 8, 180, 132],
        shifts: [(0, 0), (1, 0), (1, 1), (0, 1)],
        gains: [1.0, 1.0, 0.9, 1.0],
        clip: false,
    });
    for (k, case) in all.iter().enumerate() {
        let frames = synthetic::group(case);
        let m = synthetic::views(&frames, case);
        for tile in [16usize, 64] {
            let cpu = gc::cpu_group_check_gain(&m, 2, 2, tile, &noise, true);
            let dev = gc::group_check_gain_term(&m, 2, 2, tile, &noise, true)
                .expect("device group check");
            let (a, b) = (gc::check_bits(&cpu), gc::check_bits(&dev));
            assert_eq!(a.len(), b.len(), "case {k} tile {tile}: shapes");
            let differ = a.iter().zip(&b).filter(|(x, y)| x != y).count();
            assert_eq!(
                differ,
                0,
                "case {k} tile {tile}: {differ} of {} differ",
                a.len()
            );
            // The form is in use: the fits are not the nine-sum form's.
            let off = gc::check_bits(&gc::cpu_group_check(&m, 2, 2, tile, &noise));
            assert_ne!(
                a, off,
                "case {k} tile {tile}: the gain term changed nothing"
            );
        }
        if k == 2 {
            continue;
        }
        let cpu = gc::check_bits(&gc::cpu_group_check_gain(&m, 2, 2, 64, &noise, true));
        for control in [1u32, 2, 3] {
            let d = gc::group_check_with_control_gain(&m, 2, 2, 64, &noise, control, true)
                .expect("device");
            let differ = gc::check_bits(&d)
                .iter()
                .zip(&cpu)
                .filter(|(x, y)| x != y)
                .count();
            assert!(differ > 0, "case {k}: control {control} went unnoticed");
        }
    }
    gc::self_test_gain().expect("the device checks groups with the gain term as the CPU does");
}

/// Wall time of a device group check at the A7CR's full size (9504 x 6336
/// active photosites), after a warm-up, against the CPU's on one thread and
/// on the whole pool; prints only (--nocapture). Equality is asserted too.
#[test]
#[ignore = "needs a Vulkan GPU with f64; a timing"]
fn full_size_group_check_timing() {
    let case = synthetic::Case {
        stride: 9728,
        height: 6400,
        active: [112, 32, 9504, 6336],
        shifts: [(0, 0), (1, 0), (1, 1), (0, 1)],
        gains: [1.0, 0.98, 1.03, 0.995],
        clip: true,
    };
    let noise = synthetic::noise();
    let frames = synthetic::group(&case);
    let m = synthetic::views(&frames, &case);
    let dev = gc::group_check(&m, 2, 2, 64, &noise).expect("warm-up");
    for _ in 0..3 {
        let t = std::time::Instant::now();
        let again = gc::group_check(&m, 2, 2, 64, &noise).expect("device");
        eprintln!("device: {:.1} ms", t.elapsed().as_secs_f64() * 1e3);
        assert_eq!(gc::check_bits(&again), gc::check_bits(&dev));
    }
    let t = std::time::Instant::now();
    let one = rayon::ThreadPoolBuilder::new()
        .num_threads(1)
        .build()
        .unwrap()
        .install(|| gc::cpu_group_check(&m, 2, 2, 64, &noise));
    eprintln!("CPU, one thread: {:.1} ms", t.elapsed().as_secs_f64() * 1e3);
    let t = std::time::Instant::now();
    let all = gc::cpu_group_check(&m, 2, 2, 64, &noise);
    eprintln!("CPU, whole pool: {:.1} ms", t.elapsed().as_secs_f64() * 1e3);
    assert_eq!(gc::check_bits(&one), gc::check_bits(&dev));
    assert_eq!(gc::check_bits(&all), gc::check_bits(&dev));
}
