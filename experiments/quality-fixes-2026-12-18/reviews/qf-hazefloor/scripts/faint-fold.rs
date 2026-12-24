//! A made stack through the product's CPU fold: default, rule, rule with the floor.
//! `cargo run --release -p strehl-core --example faint-fold -- <list>`; copied into crates/strehl-core/examples of a checkout of 8efd12715.
//! Each line of the list: <raw f32 file, frames of light> <width> <height> <frames> <bands>. Writes <file>.default, .rule, .floor (f32),
//! and .floor1, 2, 3, 6: the floor's lower number in %, the upper one twice that.
use strehl_core::evidence_slots::ContrastFloor;
use strehl_core::pyramid::{
    BandMerge, FrameWorkspace, MergeConfig, RelativeEvidence, Workspace, level_sizes,
};

fn main() {
    let list = std::fs::read_to_string(std::env::args().nth(1).unwrap()).unwrap();
    for line in list.lines().filter(|l| !l.is_empty()) {
        let a: Vec<&str> = line.split_whitespace().collect();
        let n: Vec<usize> = a[1..5].iter().map(|v| v.parse().unwrap()).collect();
        let (w, h, bands) = (n[0], n[1], n[3]);
        let raw = std::fs::read(a[0]).unwrap();
        let v: Vec<f32> = raw
            .chunks_exact(4)
            .map(|b| f32::from_le_bytes([b[0], b[1], b[2], b[3]]))
            .collect();
        assert_eq!(v.len(), w * h * n[2]);
        // The gains of a frame of the dark beetle (its dump's notes).
        let beta = [1.07, 0.0525, 0.0106, 0.00255, 0.00058, 0.000144, 0.0000358];
        for (name, rule) in [
            ("default", None),
            ("rule", Some(RelativeEvidence::reviewed())),
            ("floor", Some(RelativeEvidence::with_floor())),
            ("floor1", other(0.01, 0.02)),
            ("floor2", other(0.02, 0.04)),
            ("floor3", other(0.03, 0.06)),
            ("floor6", other(0.06, 0.12)),
        ] {
            let cfg = MergeConfig { bands, relative_evidence: rule, ..Default::default() };
            // Two half-stacks as in a render, one greatest evidence, joined.
            let mut half = [0, 1].map(|_| BandMerge::new(w, h, 1, cfg));
            let mut ws = FrameWorkspace::new(&level_sizes(w, h, bands), 1);
            for (f, light) in v.chunks_exact(w * h).enumerate() {
                let var: Vec<f32> = light.iter().map(|l| 0.202 * l.max(0.0) + 0.9).collect();
                ws.next_frame();
                half[f % 2].add_frame_with_gain(&[light], light, &var, Some(&beta[..bands]), &mut ws);
            }
            let [mut a, mut b] = half;
            if rule.is_some() {
                a.share_relative_evidence(&mut b);
            }
            a.absorb(&b);
            let out = a.finish(&mut Workspace::new(&level_sizes(w, h, bands)));
            let bytes: Vec<u8> = out[0].iter().flat_map(|x| x.to_le_bytes()).collect();
            std::fs::write(format!("{}.{name}", a_name(line)), bytes).unwrap();
        }
    }
}

fn a_name(line: &str) -> &str {
    line.split_whitespace().next().unwrap()
}

fn other(least: f64, full: f64) -> Option<RelativeEvidence> {
    Some(RelativeEvidence {
        contrast: Some(ContrastFloor::new(least, full)),
        ..RelativeEvidence::reviewed()
    })
}
