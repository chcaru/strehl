
    /// Review lane (fix2-review-2026-12-09), planted input that should make
    /// the 2.5 % rule misjudge: a body exposed well under the base's pin (0.3
    /// of it) with one broad specular sheen (2.5 x the pin, measured by the
    /// 4x rung) over `frac` of the subject. Not the E1 case (there the body
    /// itself clipped); here the base is the body's exposure and only the
    /// sheen pins. Prints the diffuse top under `step` and `base`.
    #[test]
    fn review_planted_broad_sheen() {
        let (qw, qh) = (400usize, 300usize);
        let inside: Vec<bool> = (0..qw * qh)
            .map(|i| {
                let (x, y) = ((i % qw) as f64, (i / qw) as f64);
                ((x - 200.0) / 150.0).powi(2) + ((y - 150.0) / 110.0).powi(2) < 1.0
            })
            .collect();
        let quads = inside.iter().filter(|v| **v).count();
        let ceiling = [1.0f32; 3];
        for frac in [0.01f64, 0.02, 0.03, 0.06, 0.12] {
            // A sheen rectangle centred on the subject covering `frac` of it.
            let side = ((frac * quads as f64).sqrt()) as usize;
            let (x0, y0) = (200 - side / 2, 150 - side / 2);
            let scene = |x: usize, y: usize| -> [f32; 3] {
                if x >= x0 && x < x0 + side && y >= y0 && y < y0 + side {
                    return [2.5, 2.5, 2.5];
                }
                let t = 0.2 + 0.1 * (((x * 31 + y * 17) % 100) as f32 / 100.0);
                [t * 0.8, t, t * 0.6]
            };
            let run = |pins: &Pins| {
                measure_with(
                    qw,
                    qh,
                    &inside,
                    |x, y| {
                        let v = scene(x, y);
                        (v, pins.bits(v))
                    },
                    false,
                    pins.levels(),
                )
                .unwrap()
            };
            let step = run(&Pins::with(ceiling, &[1.0, 4.0, 64.0]));
            let base = run(&Pins::with(ceiling, &[1.0]));
            eprintln!(
                "REVIEW sheen {:.1} % of subject (base pins {:.2} %): step judged at level {} top {:.3}; base top {:.3}; white moves {:+.2} stops",
                100.0 * frac,
                100.0 * step.clipped[0] as f64 / quads as f64,
                step.pin_level,
                step.top,
                base.top,
                (step.top / base.top).log2()
            );
        }
    }
