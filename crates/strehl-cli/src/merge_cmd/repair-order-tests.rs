//! The order of the two repairs of a frame's own samples, in the program:
//! four small archives through [`RawPyramidSource`], with a hot-site map in
//! force and the speck test on.

use super::*;
use std::sync::Arc;
use strehl_core::hot_sites::{HotSites, Site};

const W: usize = 128;
const H: usize = 260;
const FLAT: u16 = 522;
const HOT: u16 = 277;
/// A mapped site and a place without one, both struck in member 1.
const ON_SITE: (usize, usize) = (20, 20);
const BESIDE: (usize, usize) = (60, 61);
const STRIKE: u16 = 3000;

/// A minimal DNG (the public tag list): one uncompressed strip of `samples`,
/// black 512, white 15360, the whole buffer active.
fn dng(samples: &[u16]) -> Vec<u8> {
    let s = |v: &[u16]| (3u16, v.iter().flat_map(|x| x.to_le_bytes()).collect());
    let l = |v: &[u32]| (4u16, v.iter().flat_map(|x| x.to_le_bytes()).collect());
    let text = |v: &str| (2u16, [v.as_bytes(), &[0]].concat());
    let ratios = |kind: u16, v: &[u32]| -> (u16, Vec<u8>) {
        (kind, v.iter().flat_map(|x| x.to_le_bytes()).collect())
    };
    const STRIP: usize = 1024;
    let tags: [(u16, (u16, Vec<u8>)); 22] = [
        (254, l(&[0])),
        (256, l(&[W as u32])),
        (257, l(&[H as u32])),
        (258, s(&[16])),
        (259, s(&[1])),
        (262, s(&[32803])),
        (271, text("SONY")),
        (272, text("Synthetic")),
        (273, l(&[STRIP as u32])),
        (274, s(&[1])),
        (277, s(&[1])),
        (278, l(&[H as u32])),
        (279, l(&[(2 * W * H) as u32])),
        (33421, s(&[2, 2])),
        (33422, (1, vec![0, 1, 1, 2])),
        (50706, (1, vec![1, 4, 0, 0])),
        (50708, text("Synthetic")),
        (50714, s(&[512])),
        (50717, s(&[15360])),
        // The colour matrix, one to one, and the neutral.
        (
            50721,
            ratios(10, &[1, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 1]),
        ),
        (50728, ratios(5, &[1, 2, 1, 1, 1, 2])),
        (50778, s(&[21])),
    ];
    let mut head = b"II*\0\x08\0\0\0".to_vec();
    head.extend((tags.len() as u16).to_le_bytes());
    let mut far = Vec::new();
    let far_at = head.len() + 12 * tags.len() + 4;
    for (tag, (kind, bytes)) in tags {
        let size = [1, 1, 2, 4, 8, 0, 0, 0, 0, 8][usize::from(kind) - 1];
        head.extend(tag.to_le_bytes());
        head.extend(kind.to_le_bytes());
        head.extend(((bytes.len() / size) as u32).to_le_bytes());
        if bytes.len() <= 4 {
            head.extend(bytes.iter().chain(&[0; 4]).take(4));
        } else {
            head.extend(((far_at + far.len()) as u32).to_le_bytes());
            far.extend(&bytes);
            far.resize(far.len().next_multiple_of(2), 0);
        }
    }
    head.extend([0; 4]);
    head.extend(far);
    assert!(head.len() <= STRIP);
    head.resize(STRIP, 0);
    head.extend(samples.iter().flat_map(|v| v.to_le_bytes()));
    head
}

/// `STREHL_HOT_SITES` and `STREHL_SITE_HITS`: what the speck test reads is
/// a frame whose hot sites are already out. A strike on a mapped site is
/// judged at the file's sample less the site's excess, and one beside it at
/// the file's sample.
#[test]
fn the_speck_test_reads_frames_whose_hot_sites_are_out() {
    let at = |(x, y): (usize, usize)| y * W + x;
    // One render's decode of a group kept in `dir`: what the speck test saw
    // at the two strikes, the frame it left, and the decoded sample.
    let run = |tag: &str, mapped: bool| {
        let dir = std::env::temp_dir().join(format!("c24-order-{tag}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let files = [1, 2, 3, 4].map(|k| {
            let mut samples = vec![FLAT; W * H];
            samples[at(ON_SITE)] += HOT;
            if k == 1 {
                samples[at(ON_SITE)] += STRIKE;
                samples[at(BESIDE)] += STRIKE;
            }
            let path = dir.join(format!("member-{k}.ARW.straw"));
            let file = std::fs::File::create(&path).unwrap();
            strehl_raw::codec::archive::pack(dng(&samples), file).unwrap();
            path
        });
        let noise = crate::pixel_shift_cmd::tests::synthetic_noise();
        let _map = mapped.then(|| {
            let site = Site {
                x: ON_SITE.0 as u32,
                y: ON_SITE.1 as u32,
                low: 0.85 * f32::from(HOT),
                high: 1.15 * f32::from(HOT),
                seen: 8,
            };
            strehl_raw::hot_sites::install(
                files.iter().cloned().collect(),
                Arc::new(HotSites::new(W, H, vec![site], noise.clone())),
                0,
            )
        });
        let groups = crate::pixel_shift_cmd::tests::passing_stack_of(&files);
        let paths = [files[0].clone()];
        let source = RawPyramidSource {
            paths: &paths,
            #[cfg(feature = "research-lens-warp")]
            lens: None,
            groups: Some(&groups),
            layout: std::sync::OnceLock::new(),
            serial: std::sync::atomic::AtomicBool::new(false),
        };
        let frame = crate::site_hits::with_reject(noise, || source.decode(0)).unwrap();
        assert_eq!((frame.stride, frame.active.x, frame.active.y), (W, 0, 0));
        let hits = crate::site_hits::largest_of(&files[0]);
        let seen = |(x, y): (usize, usize)| {
            let hit = hits.iter().find(|h| (h.x, h.y) == (x as _, y as _));
            hit.unwrap_or_else(|| panic!("{tag}: no hit at {x}, {y}: {hits:?}"))
                .value
        };
        let decoded = strehl_raw::decode(&files[0]).unwrap().data[at(ON_SITE)];
        let out = (seen(ON_SITE), seen(BESIDE), frame.data, decoded);
        let _ = std::fs::remove_dir_all(&dir);
        out
    };

    let in_file = FLAT + HOT + STRIKE;
    let (on_site, beside, after, decoded) = run("map", true);
    assert_eq!(on_site, decoded, "the test did not read the decoded sample");
    let excess = i32::from(in_file) - i32::from(on_site);
    // What the map takes from a sample far over its site: the most the site
    // can show, the top of its range and the noise there.
    let top = 1.15 * f32::from(HOT);
    let sigma = crate::pixel_shift_cmd::tests::synthetic_noise().sigma(
        strehl_core::CfaPlane::rggb_at(ON_SITE.0, ON_SITE.1),
        f32::from(FLAT) - 512.0 + top,
    );
    let most = top + strehl_core::hot_sites::STAND_OUT_SIGMA * sigma;
    assert!((excess as f32 - most).abs() <= 1.0, "{excess} of {most} DN");
    assert_eq!(beside, FLAT + STRIKE);
    for place in [ON_SITE, BESIDE] {
        assert!(
            after[at(place)].abs_diff(FLAT) <= 20,
            "{}",
            after[at(place)]
        );
    }
    // Without the map the same strike is judged at the file's own sample:
    // the test above can fail.
    let (on_site, beside, _, decoded) = run("no-map", false);
    assert_eq!(
        (on_site, beside, decoded),
        (in_file, FLAT + STRIKE, in_file)
    );
}
