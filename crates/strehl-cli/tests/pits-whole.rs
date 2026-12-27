//! `STREHL_PYRAMID_PITS=two-reads` through the whole program, on a made stack of
//! four shots a plane that `strehl stack` reads from files: dark floors with
//! grain, each beside a glint whose blur sweeps over it.
//!
//! The whole render reads its shots twice; `strehl window` reads twice what one
//! render kept of them. Both must make the same light. The record is
//! `experiments/quality-fixes-2026-12-18/qf-pitfit-whole.md`.
//!
//! The same stacks carry `strehl window --finish`: a kept window, finished, must be
//! the whole render's linear master at its place
//! (`experiments/agent-toolbox-build/s1/window-finish.md`).

use std::path::{Path, PathBuf};
use std::process::Command;

use rayon::prelude::*;
use serde_json::{Value, json};
use strehl_core::align::{Resampler, Similarity};
use strehl_core::plane::PlaneGeometry;
use strehl_core::warpmap::{FrameWarp, Provenance, StackIdentity, WarpMap};

const PLANES: usize = 24;
const BLACK: f32 = 512.0;
/// The shots of a group, each moved by one photosite, as the camera moves them.
const MOVED: [(usize, usize); 4] = [(0, 0), (1, 0), (1, 1), (0, 1)];
/// Photosites round the picture that the file holds and the picture does not show,
/// as the camera has them: the moved shots of a group need them.
const MARGIN: usize = 8;
/// Floors, glints and the hair repeat after this many master px.
const TILE: usize = 512;

/// About a normal number, for a seed and a place.
fn draw(s: usize, i: usize) -> f32 {
    let mut sum = 0.0;
    let mut v = (s as u64 + 1).wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ (i as u64);
    for _ in 0..4 {
        v = (v ^ (v >> 31)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        v = (v ^ (v >> 29)).wrapping_mul(0x94D0_49BB_1331_11EB);
        sum += (v >> 40) as f32 / (1u64 << 24) as f32 - 0.5;
    }
    sum * 1.732
}

fn across(a: &[f32], w: usize, taps: &[f32]) -> Vec<f32> {
    let r = taps.len() as isize / 2;
    a.par_chunks(w)
        .flat_map_iter(|row| {
            let at = move |i: isize| row[i.clamp(0, w as isize - 1) as usize];
            let sum = move |x| (-r..=r).zip(taps).map(move |(i, t)| t * at(x + i)).sum();
            (0..w as isize).map(sum)
        })
        .collect()
}

/// Rows for columns, of a picture `w` wide.
fn turned(a: &[f32], w: usize) -> Vec<f32> {
    let h = a.len() / w;
    (0..a.len()).map(|i| a[(i % h) * w + i / h]).collect()
}

/// A Gaussian blur; the picture goes on as it is at its edge.
fn blur(a: &[f32], w: usize, spread: f32) -> Vec<f32> {
    let r = (3.0 * spread).ceil() as i32;
    let taps = (-r..=r).map(|i| (-0.5 * (i as f32 / spread).powi(2)).exp());
    let taps: Vec<f32> = taps.collect();
    let all: f32 = taps.iter().sum();
    let taps: Vec<f32> = taps.iter().map(|t| t / all).collect();
    let once = turned(&across(a, w, &taps), w);
    let h = a.len() / w;
    turned(&across(&once, h, &taps), h)
}

/// The light of plane `j` without noise, `w` wide and `h` high in master px, with
/// the bright plates ([`Shots::plates`]) and the lit line ([`Shots::line`]) if asked
/// for.
fn scene(j: usize, w: usize, h: usize, shots: Shots) -> Vec<f32> {
    let plates = shots.plates;
    const SHARP: usize = 9;
    const GLINT: usize = 8;
    let grain: Vec<f32> = (0..w * h).map(|i| draw(7, i)).collect();
    let grain = blur(&grain, w, 2.0);
    let flat: Vec<f32> = (0..w * h)
        .map(|i| match i % w % TILE {
            0..200 if plates && i / w % TILE >= 400 => 60_000.0,
            200..300 if plates && i / w % TILE >= 400 => 150_000.0,
            0..300 => 90.0 + 220.0 * grain[i],
            376 | 377 => 3000.0,
            300..480 => 1500.0 + 1000.0 * grain[i],
            _ => 0.0,
        })
        .collect();
    let mut a = blur(&flat, w, (1.2 * j.abs_diff(SHARP) as f32).max(0.3));
    if shots.line {
        const LINE_SHARP: usize = 18;
        let line: Vec<f32> = (0..w * h)
            .map(|i| match (i % w % TILE, i / w % TILE) {
                (134..138, 130..270) => 6000.0,
                _ => 0.0,
            })
            .collect();
        let line = blur(&line, w, (1.2 * j.abs_diff(LINE_SHARP) as f32).max(0.3));
        a.iter_mut().zip(line).for_each(|(a, line)| *a += line);
    }
    let r = 1.5 + 6.0 * j.abs_diff(GLINT) as f32;
    a.par_iter_mut().enumerate().for_each(|(i, a)| {
        let (dx, dy) = ((i % w % TILE) as f32 - 120.0, (i / w % TILE) as f32 - 192.0);
        // A disc of the glint's light with a soft edge.
        let d = 0.5 * (dx * dx + dy * dy).sqrt();
        let edge = ((r - d) / 10.0 + 0.5).clamp(0.0, 1.0);
        *a += 1e6 / (r * r).max(30.0) * edge * edge * (3.0 - 2.0 * edge);
    });
    a
}

/// A minimal DNG of one strip (the public tag list), of the camera whose noise
/// the engine knows, at the gain it knows it for. `w` by `h` with the margin.
fn dng(samples: &[u16], w: usize, h: usize) -> Vec<u8> {
    let s = |v: &[u16]| (3u16, v.iter().flat_map(|x| x.to_le_bytes()).collect());
    let l = |v: &[u32]| (4u16, v.iter().flat_map(|x| x.to_le_bytes()).collect());
    let ratios = |kind: u16, v: &[u32]| -> (u16, Vec<u8>) {
        (kind, v.iter().flat_map(|x| x.to_le_bytes()).collect())
    };
    let text = |v: &str| (2u16, [v.as_bytes(), &[0]].concat());
    const STRIP: usize = 1024;
    const EXIF: usize = 960;
    let m = MARGIN as u32;
    let one = [1, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 1];
    let tags: [(u16, (u16, Vec<u8>)); 24] = [
        (254, l(&[0])),
        (256, l(&[w as u32])),
        (257, l(&[h as u32])),
        (258, s(&[16])),
        (259, s(&[1])),
        (262, s(&[32803])),
        (271, text("SONY")),
        (272, text("ILCE-7CR")),
        (273, l(&[STRIP as u32])),
        (274, s(&[1])),
        (277, s(&[1])),
        (278, l(&[h as u32])),
        (279, l(&[(2 * w * h) as u32])),
        (33421, s(&[2, 2])),
        (33422, (1, vec![0, 1, 1, 2])),
        (34665, l(&[EXIF as u32])),
        (50706, (1, vec![1, 4, 0, 0])),
        (50708, text("ILCE-7CR")),
        (50714, s(&[BLACK as u16])),
        (50717, s(&[15360])),
        // The colour matrix, one to one, and the neutral.
        (50721, ratios(10, &one)),
        (50728, ratios(5, &[1, 1, 1, 1, 1, 1])),
        (50778, s(&[21])),
        (50829, l(&[m, m, h as u32 - m, w as u32 - m])),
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
    assert!(head.len() <= EXIF);
    head.resize(EXIF, 0);
    // The one entry of the second list: ISO 100.
    head.extend([1, 0]);
    head.extend(34855u16.to_le_bytes());
    head.extend(3u16.to_le_bytes());
    head.extend(1u32.to_le_bytes());
    head.extend(100u32.to_le_bytes());
    head.resize(STRIP, 0);
    head.extend(samples.iter().flat_map(|v| v.to_le_bytes()));
    head
}

/// The shutter of a plane's group as the camera's code, two and a half seconds,
/// and of the short ones that a capture may hold beside it: a third of a second
/// and a thirtieth.
const BASE: u64 = (25 << 16) | 10;
const UNPLACED: usize = 20;
const SHORT: [u64; 2] = [(1 << 16) | 3, (1 << 16) | 30];

/// What a made stack is made of.
#[derive(Clone, Copy)]
struct Shots {
    /// With the [`SHORT`] exposures, and one plane not placed.
    short: bool,
    /// With a plate beside another: the first a third of a second and a thirtieth
    /// both show, so that one can be measured against the other; on the second the
    /// third of a second clips. No glint of the stack needs the thirtieth.
    plates: bool,
    /// The thirtieth alone beside the long exposure, and clipped light at the top
    /// of the camera's fourteen bits, as its files have it. With the plates: their
    /// edges lie sharp beside dark ground.
    far: bool,
    /// With a thin lit line beside each glint, in focus ten planes behind it.
    line: bool,
}

impl Shots {
    const PLAIN: Self = Self {
        short: false,
        plates: false,
        far: false,
        line: false,
    };
    const FAR: Self = Self {
        far: true,
        plates: true,
        ..Self::SHORT
    };
    const SHORT: Self = Self {
        short: true,
        ..Self::PLAIN
    };
    const LINE: Self = Self {
        line: true,
        ..Self::SHORT
    };
    const BRIGHT: Self = Self {
        plates: true,
        ..Self::SHORT
    };
}

/// A capture folder with [`PLANES`] groups of four shots, `w` by `h` photosites,
/// their journal and receipts, with the [`SHORT`] ones if asked for; and their
/// placement: each plane a little larger than the one before, as a change of
/// focus makes it.
/// With the short exposures one plane is not placed ([`UNPLACED`]): no fold takes it.
fn capture(root: &Path, w: usize, h: usize, shots: Shots) -> (PathBuf, PathBuf) {
    let short = shots.short;
    let dir = root.join("made");
    std::fs::create_dir_all(&dir).unwrap();
    let (mut events, mut receipts) = (String::new(), String::new());
    let mut firsts = Vec::new();
    let (all_w, all_h) = (w + 2 * MARGIN, h + 2 * MARGIN);
    let light_w = all_w + 2;
    let top = if shots.far { 16383.0 } else { 15360.0 };
    let seconds = |code: u64| (code >> 16) as f32 / (code & 0xffff) as f32;
    let mut shot = 0;
    for j in 0..PLANES {
        let light = scene(j, light_w, all_h + 2, shots);
        let beside = &SHORT[usize::from(shots.far)..];
        for shutter in [BASE].iter().chain(beside.iter().filter(|_| short)) {
            let gain = seconds(*shutter) / seconds(BASE);
            let mut files = Vec::new();
            for (k, (dx, dy)) in MOVED.into_iter().enumerate() {
                shot += 1;
                let samples: Vec<u16> = (0..all_w * all_h)
                    .into_par_iter()
                    .map(|i| {
                        let v = gain * light[(i / all_w + dy) * light_w + i % all_w + dx];
                        // The camera's own noise at that gain.
                        let v = v + (1.78 + 0.404 * v).sqrt() * draw(100 + shot, i);
                        (v + BLACK).round().clamp(0.0, top) as u16
                    })
                    .collect();
                let name = format!("shot-{shot:04}.ARW");
                let path = dir.join(format!("{name}.straw"));
                let file = std::fs::File::create(&path).unwrap();
                strehl_raw::codec::archive::pack(dng(&samples, all_w, all_h), file).unwrap();
                if *shutter == BASE && k == 0 {
                    firsts.push(path);
                }
                let sha = format!("{shot:064x}");
                let kept =
                    json!({"logical_name": name, "sha256": sha, "durable": true, "ok": true});
                receipts += &format!("{kept}\n");
                files.push(json!({"name": name, "plane": j + 1, "sha256": sha,
                    "group_id": format!("g{j}-{shutter}"), "member_index": k + 1, "members": 4}));
            }
            let tier = if *shutter == BASE {
                "base"
            } else {
                "highlight"
            };
            let data = json!({"target": 1000 + 10 * j, "tier": tier,
                "exposure": {"iso": 100, "shutter": shutter}, "response": {"files": files}});
            events += &format!("{}\n", json!({"event": "capture_buffered", "data": data}));
        }
    }
    std::fs::write(dir.join("events.jsonl"), events).unwrap();
    std::fs::write(dir.join("transfer-receipts.jsonl"), receipts).unwrap();
    let map = WarpMap::new(
        Provenance {
            stack: StackIdentity::from_paths("made", &firsts).unwrap(),
            strategy: "made".into(),
            heldout_px: None,
            cycle_floor_px: None,
            reference: 0,
            note: "made placements, not a solution".into(),
        },
        PlaneGeometry {
            width: w / 2,
            height: h / 2,
        },
        Resampler::CatmullRom,
        (0..PLANES)
            .map(|j| {
                let mut t = Similarity::IDENTITY;
                t.a.re = 1.0 + 1e-5 * j as f64;
                t.b.re = 0.02 * j as f64;
                if short && j == UNPLACED {
                    return FrameWarp::Refused("made so".into());
                }
                FrameWarp::Placed(t)
            })
            .collect(),
    );
    let at = root.join("map.txt");
    map.save(&at).unwrap();
    (dir, at)
}

/// The program, under these switches alone.
fn program(root: &Path, switches: &[(&str, &str)], args: &[&str]) -> Command {
    let program = std::env::var_os("PITS_WHOLE_PROGRAM");
    let program = program.unwrap_or_else(|| env!("CARGO_BIN_EXE_strehl").into());
    let mut run = Command::new(program);
    for (name, _) in std::env::vars_os() {
        if name.to_string_lossy().starts_with("STREHL_") {
            run.env_remove(name);
        }
    }
    for name in ["LOCALAPPDATA", "STREHL_CACHE_DIR"] {
        run.env(name, root.join("cache"));
    }
    run.envs(switches.iter().copied()).args(args);
    run
}

/// What the program said, and whether it went well.
fn run(root: &Path, switches: &[(&str, &str)], args: &[&str]) -> (bool, String) {
    let done = program(root, switches, args).output().unwrap();
    let said = String::from_utf8_lossy(&done.stderr).into_owned();
    (done.status.success(), said)
}

const HAZE: (&str, &str) = ("STREHL_PYRAMID_COARSE_EVIDENCE", "relative-contrast");
const PITS: (&str, &str) = ("STREHL_PYRAMID_PITS", "two-reads");
/// The switches of the two pictures the form is for, and the processor's fold.
const RECIPE: [(&str, &str); 5] = [
    ("STREHL_PIXEL_SHIFT", "remosaic"),
    ("STREHL_GPU_FOLD", "off"),
    ("STREHL_GLINT_LAYER_RING", "layer"),
    ("STREHL_SITE_HITS", "reject"),
    HAZE,
];

struct Stack {
    root: PathBuf,
    dir: PathBuf,
    map: PathBuf,
}

impl Stack {
    fn made(name: &str, w: usize, h: usize, shots: Shots) -> Self {
        let root = std::env::temp_dir().join(format!("strehl-pits-{name}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&root);
        let (dir, map) = capture(&root, w, h, shots);
        Self { root, dir, map }
    }

    /// A whole render that keeps the window `place`: the window's folder, and what
    /// the program said.
    fn render(&self, name: &str, place: &str, more: &[(&str, &str)]) -> (PathBuf, String) {
        let out = self.root.join(name);
        std::fs::create_dir_all(&out).unwrap();
        let mut switches = RECIPE.to_vec();
        let map = self.map.to_string_lossy().into_owned();
        switches.push(("STREHL_WARPMAP", &map));
        switches.extend(more);
        let path = |p: &Path| p.to_string_lossy().into_owned();
        let (photo, master) = (
            path(&out.join("photo.tiff")),
            path(&out.join("master.tiff")),
        );
        let store = path(&out.join("store"));
        let report = path(&out.join("highlights.jsonl"));
        switches.push(("STREHL_HIGHLIGHT_REPORT", &report));
        let args = [
            "stack",
            &path(&self.dir),
            "--merge",
            "pyramid",
            "--srgb",
            "--out",
            &photo,
            "--linear-master",
            &master,
            "--keep-window",
            place,
            "--window-store",
            &store,
        ];
        let (well, said) = run(&self.root, &switches, &args);
        assert!(well, "{name}: {said}");
        std::fs::write(out.join("said.txt"), &said).unwrap();
        let kept = std::fs::read_dir(out.join("store")).unwrap().next();
        (kept.expect("no window").unwrap().path(), said)
    }

    /// A window's light, folded again under `sets`.
    fn fold(&self, name: &str, kept: &Path, sets: &[(&str, &str)]) -> (Vec<f32>, Value) {
        let out = self.root.join(name);
        let (kept, out) = (kept.to_string_lossy(), out.to_string_lossy().into_owned());
        let sets: Vec<String> = sets.iter().map(|(n, v)| format!("{n}={v}")).collect();
        let mut args = vec!["window", &kept, "--on", "processor", "--out", &out];
        for set in &sets {
            args.extend(["--set", set]);
        }
        let (well, said) = run(&self.root, &[], &args);
        assert!(well, "{name}: {said}");
        let told = std::fs::read(Path::new(&out).join("fold.json")).unwrap();
        let light = floats(&Path::new(&out).join("light-processor.f32"));
        (light, serde_json::from_slice(&told).unwrap())
    }
}

impl Drop for Stack {
    fn drop(&mut self) {
        if !std::thread::panicking() && std::env::var_os("PITS_WHOLE_KEEP").is_none() {
            let _ = std::fs::remove_dir_all(&self.root);
        }
    }
}

fn floats(path: &Path) -> Vec<f32> {
    let bytes = std::fs::read(path).unwrap();
    let four = bytes.as_chunks::<4>().0;
    four.iter().map(|c| f32::from_le_bytes(*c)).collect()
}

/// How many values differ in any bit, and the farthest two are apart.
fn apart<'a>(a: impl Iterator<Item = &'a f32>, b: impl Iterator<Item = &'a f32>) -> (usize, f32) {
    a.zip(b).fold((0, 0.0), |(n, most), (a, b)| {
        let differ = a.to_bits() != b.to_bits();
        (n + usize::from(differ), most.max((a - b).abs()))
    })
}

/// A window as large as the picture holds everything the whole render had: the
/// same light, to the bit, with the form and without it.
#[test]
fn a_whole_render_makes_the_light_of_a_window_as_large_as_the_picture() {
    let said = whole_is_window("whole", Shots::PLAIN).1;
    assert!(!said.contains("highlights      :"), "{said}");
}

/// The same with two short exposures beside every plane's, which mend its
/// clipped glints: the second read mends them alike.
#[test]
fn the_second_read_takes_the_short_exposures_as_the_first_did() {
    let said = whole_is_window("short", Shots::SHORT).1;
    assert!(said.contains("highlights      :"), "{said}");
}

/// The same with a plate that clips a third of a second too: planes take light from
/// the thirtieth, by the engine's own report of each plane.
#[test]
fn the_second_read_takes_light_from_the_third_exposure() {
    let (report, said) = whole_is_window("bright", Shots::BRIGHT);
    assert!(said.contains("highlights      :"), "{said}");
    let took = third(&report);
    println!("photosites from the third exposure, by plane: {took:?}");
    assert!(
        took.iter()
            .any(|(plane, n)| *plane == THIRD + 1 && *n > 1000)
    );
}

/// A plane (from 0) of the bright stack that takes light from the third exposure.
const THIRD: usize = 4;

/// By plane, how many of its photosites took the third exposure's light.
fn third(report: &str) -> std::collections::BTreeMap<usize, u64> {
    let lines = report.lines().map(|l| serde_json::from_str(l).unwrap());
    let one = |l: Value| {
        let n = l["ladder"]["replaced"].as_u64()?;
        (n > 0).then_some((l["plane"].as_u64()? as usize, n))
    };
    lines.filter_map(one).collect()
}

/// The name of the first shot of 1/30 s of plane `j` (from 0).
fn thirtieth(j: usize) -> String {
    format!("shot-{:04}.ARW.straw", j * 12 + 9)
}

/// A render of the bright stack, from which the shot `name` goes as soon as the
/// program says a line that begins with `when`; or before it starts.
fn render_without(
    stack: &Stack,
    more: &[(&str, &str)],
    name: &str,
    when: Option<&str>,
) -> (bool, String) {
    use std::io::{BufRead, BufReader};
    let map = stack.map.to_string_lossy().into_owned();
    let mut switches = RECIPE.to_vec();
    // Few planes in work, so that the engine no longer holds the shot from before.
    switches.extend([
        ("STREHL_WARPMAP", map.as_str()),
        ("STREHL_DECODE_THREADS", "4"),
        ("STREHL_PYRAMID_WORKERS", "2"),
    ]);
    switches.extend(more);
    let go = || {
        (0..200).any(|_| {
            let gone = std::fs::remove_file(stack.dir.join(name)).is_ok();
            if !gone {
                std::thread::sleep(std::time::Duration::from_millis(10));
            }
            gone
        })
    };
    let mut gone = when.is_none() && go();
    let (dir, out) = (stack.dir.to_string_lossy(), stack.root.join("out.tiff"));
    let to = out.to_string_lossy();
    let line = [
        "stack", &*dir, "--merge", "pyramid", "--srgb", "--out", &*to,
    ];
    let mut run = program(&stack.root, &switches, &line)
        .stdout(std::process::Stdio::null())
        .stderr(std::process::Stdio::piped())
        .spawn()
        .unwrap();
    let mut said = String::new();
    for line in BufReader::new(run.stderr.take().unwrap()).lines() {
        let line = line.unwrap();
        if !gone && when.is_some_and(|when| line.starts_with(when)) {
            gone = go();
            assert!(gone);
        }
        said += &(line + "\n");
    }
    assert!(gone, "{said}");
    let well = run.wait().unwrap().success();
    assert_eq!(well, out.exists(), "{said}");
    (well, said)
}

/// A short exposure that goes while the stack is between its two reads stops the
/// render, and it says which. The third exposure of a plane that needs it.
#[test]
fn a_short_exposure_that_goes_between_the_reads_is_named() {
    let stack = Stack::made("gone", SMALL.0, SMALL.1, Shots::BRIGHT);
    let name = thirtieth(THIRD);
    let (well, said) = render_without(&stack, &[PITS], &name, Some("folded          :"));
    let words = format!("a short exposure of plane {THIRD} is missing now ({name})");
    assert!(!well && said.contains(&words), "{said}");
}

/// One that goes before its plane is read, or before the program starts, is left out
/// as ever, and the log says so and names it. Without the form: this is every stack's.
#[test]
fn a_short_exposure_that_is_gone_before_its_plane_is_read_is_named() {
    let stack = Stack::made("early", SMALL.0, SMALL.1, Shots::BRIGHT);
    // A late plane (from 0), so that it is not read yet; the log counts from 1.
    let (late, first) = (18, 6);
    let name = thirtieth(late);
    let (well, said) = render_without(&stack, &[], &name, Some("highlights      :"));
    let words = format!("plane {}: a shorter exposure is left out", late + 1);
    let line = said.lines().find(|l| l.contains(&words)).expect(&said);
    assert!(well && line.ends_with(&format!("{name} missing")), "{line}");
    assert_eq!(said.matches("is left out, and any").count(), 1, "{said}");
    std::fs::remove_file(stack.root.join("out.tiff")).unwrap();
    // The first one is gone at the start of this render already.
    let other = thirtieth(first);
    let (well, said) = render_without(&stack, &[], &other, None);
    // By the name in the capture's record: which kind of file it was nobody can see now.
    let recorded = |name: &str| name.trim_end_matches(".straw").to_string();
    let words = format!(
        "2 recorded short exposures are left out, for shots of theirs are missing: plane {} \
         ({}), plane {} ({})",
        first + 1,
        recorded(&other),
        late + 1,
        recorded(&name)
    );
    assert!(well && said.contains(&words), "{said}");
}

/// The small pictures' size.
const SMALL: (usize, usize) = (640, 512);

/// Of the render with the form: the engine's report of its short exposures, and what
/// it said.
fn whole_is_window(name: &str, shots: Shots) -> (String, String) {
    let ((w, h), short) = (SMALL, shots.short);
    let stack = Stack::made(name, w, h, shots);
    let place = format!("0,0,{w},{h}");
    let (kept, form) = stack.render("form", &place, &[PITS]);
    let said = &form;
    assert!(said.contains("second read"), "{said}");
    assert!(!said.contains(" left out, "), "{said}");
    assert!(said.contains("half-stacks     :"), "{said}");
    assert!(said.contains(", 0 folded as one shot;"), "{said}");
    // Once more, once, though the lateral colour may have folded a preview; and
    // every plane that the first read folded came out the same.
    let read = PLANES - usize::from(short);
    for (words, times) in [
        (format!("{read} planes once more"), 1),
        (
            format!("all {read} planes came out as in the first read"),
            1,
        ),
    ] {
        assert_eq!(said.matches(&words).count(), times, "{words}: {said}");
    }
    let mask = std::fs::metadata(stack.root.join("form/master.pits-mask.tiff")).unwrap();
    assert!(mask.len() > (2 * (w / 2) * (h / 2)) as u64);
    let whole = floats(&kept.join("whole.f32"));
    assert_eq!(whole.len(), 12 * (w / 2) * (h / 2));
    let (light, told) = stack.fold("fold-form", &kept, &[HAZE, PITS]);
    // What the last clamp still writes is told beside the master as beside a fold.
    let beside = std::fs::read(stack.root.join("form/master.pits.json")).unwrap();
    let beside: Value = serde_json::from_slice(&beside).unwrap();
    for name in ["written_by_clamp", "written_by_clamp_today"] {
        assert_eq!(beside[name], told["processor"]["pits"][name], "{name}");
        println!("{name} {:.3}", beside[name].as_f64().unwrap());
    }
    let acts = told["processor"]["pits"]["acts"].as_f64().unwrap();
    let (differ, most) = apart(light.iter(), whole.iter());
    println!(
        "form: {differ} values differ, by {most} DN; it acts on {:.2} %",
        100.0 * acts
    );
    assert_eq!(differ, 0, "{most} DN");
    assert!(acts >= 0.001, "{acts}");
    // The range rule stood on the camera's own noise at most places. At the others
    // it stood on what a group rebuilt from shots that moved, or a short exposure
    // fused in, costs over it: both routes took the same, or the light would differ.
    let plain = told["processor"]["pits"]["noise_as_the_model"].as_f64();
    println!("the model's own noise at {plain:?} of the darkest and brightest");
    assert!((0.5..0.99).contains(&plain.unwrap()), "{plain:?}");

    // It can fail: today's merge of the same planes is another picture.
    let (today, _) = stack.fold("fold-today", &kept, &[HAZE]);
    let (_, most) = apart(today.iter(), whole.iter());
    println!("today against the form: {most} DN at most");
    assert!(most > 1.0, "{most} DN");

    // Without the switch the render is today's, and the planes are the same.
    let (plain, said) = stack.render("today", &place, &[]);
    assert!(!said.contains("second read"), "{said}");
    let (differ, _) = apart(today.iter(), floats(&plain.join("whole.f32")).iter());
    assert_eq!(differ, 0);
    let planes = |kept: &Path| std::fs::read(kept.join("planes.bin")).unwrap();
    assert!(planes(&kept) == planes(&plain));
    let report = std::fs::read_to_string(stack.root.join("form/highlights.jsonl"));
    (report.unwrap_or_default(), form)
}

/// A window inside a larger picture, as real ones are: at the place asked for its
/// light is the whole render's but for what the cut edge spoils. Hundreds of
/// megabytes: run by hand, `PITS_WHOLE_PROGRAM` naming a release build.
#[test]
#[ignore = "by hand: 1.6 GB of made shots"]
fn a_window_inside_the_picture_makes_the_same_light_at_its_place() {
    let (w, h) = (2816, 2560);
    let stack = Stack::made("inside", w, h, Shots::PLAIN);
    // A floor with its glint, far from every edge.
    let place = [1536usize, 1160, 320, 320];
    let text = place.map(|n| n.to_string()).join(",");
    for (name, more, sets) in [
        ("today", &[][..], &[HAZE][..]),
        ("form", &[PITS][..], &[HAZE, PITS][..]),
    ] {
        let (kept, _) = stack.render(name, &text, more);
        let head = std::fs::read(kept.join("window.json")).unwrap();
        let head: Value = serde_json::from_slice(&head).unwrap();
        let rect: Vec<usize> = (0..4)
            .map(|i| head["rect"][i].as_u64().unwrap() as usize)
            .collect();
        assert!(rect[0] > 0 && rect[1] > 0 && rect[2] < w / 2 && rect[3] < h / 2);
        let whole = floats(&kept.join("whole.f32"));
        let (light, told) = stack.fold(&format!("fold-{name}"), &kept, sets);
        let n = rect[2] * rect[3];
        let inside = |i: &usize| {
            let (x, y) = (rect[0] + i % n % rect[2], rect[1] + i % n / rect[2]);
            let within =
                |at: usize, from: usize, len: usize| (from / 2..(from + len) / 2).contains(&at);
            within(x, place[0], place[2]) && within(y, place[1], place[3])
        };
        let at = |v: &[f32]| -> Vec<f32> { (0..12 * n).filter(inside).map(|i| v[i]).collect() };
        let (differ, most) = apart(at(&light).iter(), at(&whole).iter());
        println!(
            "{name}: at the place {differ} values differ, by {most} DN at most; {rect:?}; {}",
            told["processor"]["pits"]
        );
        assert!(most <= 1.0, "{name}: {most} DN");
    }
}

/// What the second read was not looked at with stops the program before a shot is
/// read; the card's fold that cannot have it, asked for or left to the program, is not
/// passed over.
#[test]
fn a_render_it_cannot_follow_is_not_begun() {
    let stack = Stack::made("refused", SMALL.0, SMALL.1, Shots::PLAIN);
    let map = stack.map.to_string_lossy().into_owned();
    let dir = stack.dir.to_string_lossy().into_owned();
    let to = |name: &str| stack.root.join(name).to_string_lossy().into_owned();
    let (out, more) = (to("out.tiff"), to("map.tiff"));
    let cases: [(&[(&str, &str)], &[&str], &str); 6] = [
        (
            &[("STREHL_GPU_FOLD", "auto"), ("STREHL_GPU_PREP", "off")],
            &[],
            "STREHL_GPU_FOLD=off",
        ),
        (
            &[("STREHL_GPU_FOLD", "on"), ("STREHL_DEVICE_FINISH", "off")],
            &[],
            "STREHL_GPU_FOLD=off",
        ),
        (&[(HAZE.0, "off")], &[], "relative-contrast"),
        (&[], &["--confidence-map", &more], "--confidence-map"),
        (&[("STREHL_PLACEMENT_CHECK", "on")], &[], "PLACEMENT_CHECK"),
        (&[("STREHL_GUIDE_TONE", "on")], &[], "STREHL_GUIDE_TONE"),
    ];
    for (switches, args, says) in cases {
        let mut all = RECIPE.to_vec();
        all.extend([PITS, ("STREHL_WARPMAP", map.as_str())]);
        all.extend(switches);
        let line = ["stack", &dir, "--merge", "pyramid", "--srgb", "--out", &out];
        let (well, said) = run(&stack.root, &all, &[&line[..], args].concat());
        assert!(!well && said.contains(says), "{says}: {said}");
        assert!(said.contains("STREHL_PYRAMID_PITS=two-reads"), "{said}");
        assert!(!said.contains("the merge ---"), "{said}");
        assert!(!Path::new(&out).exists());
    }
}

/// A rule for one window moves the last clamp of a merge, and the second read has a
/// clamp of its own: the two were never tried together. Refused before a plane is read.
#[test]
fn a_rule_is_refused_beside_the_second_read() {
    let stack = Stack::made("ruled", SMALL.0, SMALL.1, Shots::PLAIN);
    let (kept, _) = stack.render("kept", &format!("0,0,{},{}", SMALL.0, SMALL.1), &[]);
    let path = |p: PathBuf| p.to_string_lossy().into_owned();
    let (rule, out) = (stack.root.join("every.wgsl"), stack.root.join("by-rule"));
    std::fs::write(&rule, "fn bounds(h: Here) -> vec2f { return vec2f(1.0); }").unwrap();
    let (kept, rule, to) = (path(kept), path(rule), path(out.clone()));
    let line = [
        "window", &kept, "--on", "card", "--rule", &rule, "--out", &to,
    ];
    let both = ["--set", "STREHL_PYRAMID_PITS=two-reads"];
    let (well, said) = run(&stack.root, &[], &[&line[..], &both].concat());
    let why = "--rule is not possible here: the second read of STREHL_PYRAMID_PITS=two-reads";
    assert!(!well && said.contains(why), "{said}");
    assert!(!said.contains("BY A RULE") && !out.join("fold.json").exists());
}

/// Plane `GLINT` of a made stack joined over a tile and more, by `strehl shots
/// --joined` with `STREHL_HIGHLIGHT_EDGE` at `edge`: the plane, the same without
/// its shorter exposures, what each sample lies near (`near-*.u8`), and the
/// engine's counts beside a clipped sample (how many, under, over).
fn joined(stack: &Stack, edge: &str) -> ([Vec<f32>; 2], Vec<u8>, [u64; 3]) {
    let out = stack.root.join(format!("joined-{edge}"));
    let path = |p: &Path| p.to_string_lossy().into_owned();
    let (dir, map, to) = (path(&stack.dir), path(&stack.map), path(&out));
    let switches = [
        ("STREHL_PIXEL_SHIFT", "remosaic"),
        ("STREHL_HIGHLIGHT_EDGE", edge),
    ];
    let args = [
        "shots",
        &dir,
        "--at",
        "0,0,512,640,1",
        "--map",
        &map,
        "--planes",
        "8",
        "--joined",
        "--out",
        &to,
    ];
    let (well, said) = run(&stack.root, &switches, &args);
    assert!(well, "{edge}: {said}");
    let told: Value =
        serde_json::from_slice(&std::fs::read(out.join("shots.json")).unwrap()).unwrap();
    let told = &told["joined"]["told"][0];
    let count = ["near", "under", "over"].map(|k| told[k].as_u64().unwrap());
    let light = ["joined-8.f32", "base-8.f32"].map(|n| floats(&out.join(n)));
    (light, std::fs::read(out.join("near-8.u8")).unwrap(), count)
}

/// `STREHL_HIGHLIGHT_EDGE=long`, and `colour`, on the made glints beside their dark floors. Today
/// samples beside a clipped one lie under and over all that the shots hold there;
/// kept to the long exposure none does. Every glint keeps its peak, and what lies
/// away from a bright sample its bits.
#[test]
fn a_dark_site_beside_a_glint_keeps_the_long_exposure() {
    let stack = Stack::made("edge", SMALL.0, SMALL.1, Shots::FAR);
    let ([today, alone], near, [n, under, over]) = joined(&stack, "off");
    let mut made = Vec::new();
    for edge in ["long", "colour"] {
        let ([mended, again], _, [m, less, more]) = joined(&stack, edge);
        println!("near {n}: under {under}, over {over}; {edge} {less}, {more}");
        assert!(under + over > n / 200, "the made plane shows no fault");
        assert_eq!((m, less, more), (n, 0, 0));
        // The peak is the shorter exposure's, as it was; without that it is not.
        let most = |v: &[f32]| v.iter().copied().fold(0.0, f32::max);
        assert!(most(&mended) >= 0.99 * most(&today));
        assert!(most(&alone) < 0.5 * most(&today));
        let far = |v: &[f32]| -> Vec<u32> {
            let far = v.iter().zip(&near).filter(|(_, near)| **near == 0);
            far.map(|(v, _)| v.to_bits()).collect()
        };
        assert!(far(&today) == far(&mended), "it acts away from the glints");
        assert!(today != mended);
        assert!(alone == again, "it acts without a shorter exposure");
        made.push(mended);
    }
    // By its own clip a colour keeps more of the long exposure.
    assert!(made[0] != made[1]);
}

/// A stack without shorter exposures joins to the same bits either way.
#[test]
fn the_edge_switch_does_nothing_without_a_shorter_exposure() {
    let stack = Stack::made("edge-plain", SMALL.0, SMALL.1, Shots::PLAIN);
    let ([today, alone], ..) = joined(&stack, "off");
    for edge in ["long", "colour"] {
        let ([mended, _], ..) = joined(&stack, edge);
        assert!(today == mended && today == alone);
    }
    assert!(today.iter().any(|v| *v > 0.0));
}

// ---- a window carried to the finished picture ------------------------------

/// `strehl window --finish` over a kept window: what it said, its record, and its
/// linear master, `[height][width][3]` in a row.
fn finished(
    stack: &Stack,
    name: &str,
    kept: &Path,
    args: &[&str],
) -> Result<(Vec<f32>, Value), String> {
    let out = stack.root.join(name);
    let (from, to) = (kept.to_string_lossy(), out.to_string_lossy().into_owned());
    let line = [
        "window",
        &from,
        "--on",
        "processor",
        "--finish",
        "--out",
        &to,
    ];
    let (well, said) = run(&stack.root, &[], &[&line[..], args].concat());
    if !well {
        return Err(said);
    }
    let told: Value =
        serde_json::from_slice(&std::fs::read(out.join("fold.json")).unwrap()).unwrap();
    let mut told = match &told["finished"] {
        Value::Null => told["processor"]["finished"].clone(),
        given => given.clone(),
    };
    told["said"] = json!(said);
    let file = out.join(told["file"].as_str().unwrap());
    Ok((master(&file), told))
}

/// The samples of a linear master: one TIFF of 32-bit numbers, its strips in order.
fn master(path: &Path) -> Vec<f32> {
    strehl_edit::load_tiff(path).unwrap().pixels
}

/// A made stack with glints and shorter exposures, too small for the restoration to
/// measure it: the glint layer, the colour's smoothing, white balance and matrix.
/// Finished from the light the whole render merged, the window is its master to the
/// bit; and no longer with one switch of the layer changed, or another subject's level.
#[test]
fn a_finished_window_is_the_whole_renders_master() {
    let (w, h) = SMALL;
    let stack = Stack::made("finish", w, h, Shots::SHORT);
    let (kept, said) = stack.render("whole", &format!("0,0,{w},{h}"), &[]);
    assert!(said.contains("its finish.json is written"), "{said}");
    let whole = master(&stack.root.join("whole/master.tiff"));
    let light = kept.join("whole.f32").to_string_lossy().into_owned();
    let as_whole = ["--as-filled", "--light", &light];
    let (mine, told) = finished(&stack, "same", &kept, &as_whole).unwrap();
    assert_eq!(mine.len(), 3 * w * h);
    let (differ, most) = apart(mine.iter(), whole.iter());
    println!("as the whole: {differ} differ, {most}; {told}");
    assert_eq!(differ, 0, "{most}");
    assert_eq!(told["layer"], true);
    // The fold's own light is the whole's here too, for the window is the picture.
    let (folded, anew) = finished(&stack, "folded", &kept, &["--as-filled"]).unwrap();
    assert_eq!(apart(folded.iter(), whole.iter()).0, 0);
    // What stands beyond a cut edge is missing further in where the merge is folded anew.
    assert_eq!(told["true_from_border"], 256);
    assert_eq!(anew["true_from_border"], 896);
    assert_eq!([&told["left_out"], &anew["left_out"]], [256, 256]);

    // It can fail.
    let other = |name: &str, args: &[&str]| {
        let (it, _) = finished(&stack, name, &kept, &[&as_whole[..], args].concat()).unwrap();
        let (differ, most) = apart(it.iter(), whole.iter());
        println!(
            "{name}: {differ} differ, by {:.1} of 65535 at most",
            65535.0 * most
        );
        differ
    };
    assert!(other("radius", &["--set", "STREHL_GLINT_LAYER_RADIUS=8"]) > 0);
    let record = std::fs::read_to_string(kept.join("finish.json")).unwrap();
    let mut changed: Value = serde_json::from_str(&record).unwrap();
    changed["subject"] = json!(40.0 * changed["subject"].as_f64().unwrap());
    let file = stack.root.join("changed.json");
    std::fs::write(&file, changed.to_string()).unwrap();
    assert!(other("subject", &["--measured", &file.to_string_lossy()]) > 0);

    // A record that lacks a number is refused by its name; one that says `null` is not.
    let sound: Value = serde_json::from_str(&record).unwrap();
    let path = file.to_string_lossy().into_owned();
    for name in ["beyond", "gains", "matrix", "subject", "ceiling"] {
        let mut lacks = sound.clone();
        lacks.as_object_mut().unwrap().remove(name).unwrap();
        std::fs::write(&file, lacks.to_string()).unwrap();
        let handed = [&as_whole[..], &["--measured", &path]].concat();
        let said = finished(&stack, &format!("lacks-{name}"), &kept, &handed).expect_err(name);
        assert!(said.contains(&format!("missing field `{name}`")), "{said}");
        lacks[name] = Value::Null;
        std::fs::write(&file, lacks.to_string()).unwrap();
        // `null` says that there was none. Then what needs it says so by itself: the
        // master's writer the matrix, a switch of the layer the subject's level.
        let ends = finished(&stack, &format!("null-{name}"), &kept, &handed);
        let says = match name {
            "matrix" => "requires a camera color matrix",
            "subject" => "had no glint layer",
            _ => "",
        };
        assert_eq!(ends.is_err(), !says.is_empty(), "{name}");
        assert!(ends.err().unwrap_or_default().contains(says), "{name}");
    }

    // Refused in words: a record changed on disk, one that is gone, a short array, a
    // switch of the measurement, and one of the layer without the finish.
    let short = stack.root.join("short.f32");
    std::fs::write(&short, [0u8; 64]).unwrap();
    let refused = |args: &[&str], says: &str| {
        let said = finished(&stack, "refused", &kept, args).unwrap_err();
        assert!(said.contains(says), "{says}: {said}");
    };
    refused(&["--light", &short.to_string_lossy()], "64 bytes");
    refused(&["--set", "STREHL_DETAIL=crisp"], "--finish --alone");
    refused(&["--alone", "--light", &light], "half-stacks");
    std::fs::write(
        kept.join("finish.json"),
        record.replacen("stops", "stopz", 1),
    )
    .unwrap();
    refused(&[], "not as the render wrote it");
    std::fs::remove_file(kept.join("finish.json")).unwrap();
    refused(&[], "holds no finish.json");
    let (from, to) = (kept.to_string_lossy(), stack.root.join("no"));
    let line = ["window", &from, "--out", &to.to_string_lossy(), "--set"];
    let ring = "STREHL_GLINT_LAYER_RING=layer";
    let (well, said) = run(&stack.root, &[], &[&line[..], &[ring]].concat());
    assert!(!well && said.contains("add --finish"), "{said}");
}

/// The join's other forms act before a window is kept, and the one-exposure rule in its
/// fold: a finish says neither again, and is the master of a render that had them.
#[test]
fn a_finish_follows_the_join_and_the_one_exposure_rule() {
    let (w, h) = SMALL;
    let stack = Stack::made("finish-join", w, h, Shots::FAR);
    let rule = ("STREHL_PYRAMID_ONE_EXPOSURE", "on");
    let mut masters = Vec::new();
    for edge in ["off", "long", "colour"] {
        let switches = [("STREHL_HIGHLIGHT_EDGE", edge), rule];
        let (kept, _) = stack.render(edge, &format!("0,0,{w},{h}"), &switches);
        let whole = master(&stack.root.join(edge).join("master.tiff"));
        let light = kept.join("whole.f32").to_string_lossy().into_owned();
        let name = |what: &str| format!("{edge}-{what}");
        for args in [&["--as-filled"][..], &["--as-filled", "--light", &light]] {
            let (mine, _) = finished(&stack, &name("same"), &kept, args).unwrap();
            assert_eq!(apart(mine.iter(), whole.iter()).0, 0, "{edge}");
        }
        // It can fail: folded without the rule it is another picture.
        let off = ["--as-filled", "--set", "STREHL_PYRAMID_ONE_EXPOSURE=off"];
        let (today, _) = finished(&stack, &name("today"), &kept, &off).unwrap();
        assert!(apart(today.iter(), whole.iter()).0 > 0, "{edge}");
        masters.push(whole);
    }
    assert!(masters[0] != masters[1] && masters[1] != masters[2]);
}

/// A render that fills a window writes the same files as one that does not.
#[test]
fn keeping_a_window_changes_no_byte_of_the_render() {
    let (w, h) = SMALL;
    let stack = Stack::made("finish-off", w, h, Shots::SHORT);
    stack.render("with", &format!("0,0,{w},{h}"), &[]);
    let map = stack.map.to_string_lossy().into_owned();
    let out = stack.root.join("without");
    std::fs::create_dir_all(&out).unwrap();
    let path = |p: &Path| p.to_string_lossy().into_owned();
    let (dir, photo, linear) = (
        path(&stack.dir),
        path(&out.join("photo.tiff")),
        path(&out.join("master.tiff")),
    );
    let mut switches = RECIPE.to_vec();
    switches.push(("STREHL_WARPMAP", &map));
    let line = [
        "stack", &dir, "--merge", "pyramid", "--srgb", "--out", &photo,
    ];
    let line = [&line[..], &["--linear-master", &linear]].concat();
    let (well, said) = run(&stack.root, &switches, &line);
    assert!(well && !said.contains("finish.json"), "{said}");
    for name in ["photo.tiff", "master.tiff"] {
        let read = |of: &str| std::fs::read(stack.root.join(of).join(name)).unwrap();
        assert!(read("with") == read("without"), "{name}");
    }
}

// ---- a restoration handed from one render to another -----------------------

const FROM: &str = "STREHL_RESTORE_FROM";

/// What a render leaves beside its master.
fn beside(stack: &Stack, name: &str) -> PathBuf {
    stack.root.join(name).join("master.tiff.finish.json")
}

fn json_of(path: &Path) -> Value {
    serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap()
}

/// A render's two pictures, as they lie on disk.
fn pictures(stack: &Stack, name: &str) -> [Vec<u8>; 2] {
    ["photo.tiff", "master.tiff"].map(|f| std::fs::read(stack.root.join(name).join(f)).unwrap())
}

/// A record with three made kernels in it: each gives back `lift` of what a small
/// blur takes away, and sums to one.
fn made_kernels(record: &Value, lift: [f64; 3]) -> Value {
    let mut record = record.clone();
    let kernel = |lift: f64| {
        // The least radius that a design has.
        let mut taps = vec![-lift / 81.0; 81];
        taps[40] += 1.0 + lift;
        json!({"radius": 4, "taps": taps})
    };
    record["restoration"] = json!({"Kernels": lift.map(kernel)});
    record
}

fn sha_of(file: &Path) -> String {
    use sha2::Digest;
    let hash = sha2::Sha256::digest(std::fs::read(file).unwrap());
    hash.iter().map(|b| format!("{b:02x}")).collect()
}

/// The restoration that the record beside the picture names.
fn taken_in(stack: &Stack, name: &str) -> String {
    let made = stack.root.join(name).join("master.tiff.made.toml");
    let made = std::fs::read_to_string(made).unwrap();
    let line = made.lines().find(|l| l.starts_with("restoration_sha256"));
    line.unwrap().split('"').nth(1).unwrap().to_owned()
}

/// A render takes the restoration that a file holds, says whose it is, and writes it
/// down beside its master; that file gives the same picture again; and a window of a
/// render without one, finished with the file, is the render that took it. The made
/// stack is too small to measure one, so the kernels are made too.
#[test]
fn a_restoration_is_taken_from_a_file_and_written_down() {
    let (w, h) = SMALL;
    let stack = Stack::made("restore-from", w, h, Shots::SHORT);
    let place = format!("0,0,{w},{h}");
    let (plain, _) = stack.render("plain", &place, &[]);
    assert!(
        !beside(&stack, "plain").exists(),
        "it was written unrestored"
    );
    let of_plain = json_of(&plain.join("finish.json"));
    assert_eq!(of_plain["restoration"], "NotApplied");
    let file = stack.root.join("given.json");
    let path = file.to_string_lossy().into_owned();
    let given = made_kernels(&of_plain, [0.3, 0.2, 0.4]);
    std::fs::write(&file, given.to_string()).unwrap();

    let (with, said) = stack.render("with", &place, &[(FROM, &path)]);
    assert!(said.contains("taken from a file"), "{said}");
    // What an older program cannot say: which file it took, once it has.
    let took = |said: &str, file: &str| {
        let line = said.lines().find(|l| l.contains("ON, with the kernels of"));
        assert!(line.is_some_and(|l| l.contains(file)), "{file}: {said}");
    };
    took(&said, &path);
    let [plain_out, with_out] = ["plain", "with"].map(|n| pictures(&stack, n));
    assert!(plain_out[0] != with_out[0] && plain_out[1] != with_out[1]);
    // The merge is not touched: the light that the window keeps is the same.
    let light = |kept: &Path| std::fs::read(kept.join("whole.f32")).unwrap();
    assert!(light(&plain) == light(&with));
    let left = json_of(&beside(&stack, "with"));
    // Through the file and back, every number is the one that was given.
    let numbers = |v: &Value| -> Vec<u32> {
        let sets = v["restoration"]["Kernels"].as_array().unwrap().iter();
        sets.flat_map(|k| k["taps"].as_array().unwrap())
            .map(|t| (t.as_f64().unwrap() as f32).to_bits())
            .collect()
    };
    assert_eq!(numbers(&left), numbers(&given));
    assert_eq!(left["files"], of_plain["files"]);
    assert_eq!(left["files"].as_str().unwrap().len(), 64);
    let from = left["from"].as_str().unwrap();
    assert!(
        from.contains("with the restoration of another (the render that filled this window"),
        "{from}"
    );

    let again = beside(&stack, "with").to_string_lossy().into_owned();
    stack.render("again", &place, &[(FROM, &again)]);
    assert!(pictures(&stack, "again") == with_out);

    // In a window, over the light of the render without it. And the window of the
    // render that took one has it in its own record: the file may go.
    let whole = master(&stack.root.join("with/master.tiff"));
    let over = plain.join("whole.f32").to_string_lossy().into_owned();
    let set = format!("{FROM}={path}");
    let args = ["--as-filled", "--light", &over, "--set", &set];
    let (mine, told) = finished(&stack, "window", &plain, &args).unwrap();
    assert_eq!(apart(mine.iter(), whole.iter()).0, 0);
    let says = told["measured"].as_str().unwrap();
    assert!(says.contains("the restoration, from a file"), "{told}");
    let (without, _) = finished(&stack, "bare", &plain, &args[..3]).unwrap();
    assert!(apart(without.iter(), whole.iter()).0 > 0, "it can fail");
    let mut other = given.clone();
    other["files"] = json!("0".repeat(64));
    std::fs::write(&file, other.to_string()).unwrap();
    let said = finished(&stack, "other", &plain, &args).unwrap_err();
    assert!(said.contains("measured on another stack"), "{said}");
    let alone = ["--as-filled", "--alone", "--set", &set];
    std::fs::write(&file, given.to_string()).unwrap();
    let said = finished(&stack, "alone", &plain, &alone).unwrap_err();
    assert!(said.contains("--alone measures one"), "{said}");
    std::fs::remove_file(&file).unwrap();
    let (own, _) = finished(&stack, "own", &with, &["--as-filled"]).unwrap();
    assert_eq!(apart(own.iter(), whole.iter()).0, 0);
    // Without the finish the switch would do nothing.
    let (kept, out) = (plain.to_string_lossy(), stack.root.join("no"));
    let line = [
        "window",
        &kept,
        "--out",
        &out.to_string_lossy(),
        "--set",
        &set,
    ];
    let (well, said) = run(&stack.root, &[], &line);
    assert!(!well && said.contains("add --finish"), "{said}");

    // A master written unrestored where a restored one lay: the old file goes too.
    std::fs::remove_dir_all(stack.root.join("with/store")).unwrap();
    std::fs::remove_file(stack.root.join("with/master.tiff")).unwrap();
    stack.render("with", &place, &[]);
    assert!(pictures(&stack, "with") == plain_out);
    assert!(!beside(&stack, "with").exists(), "it is of another master");
}

/// The file that is handed in may be the one that the render writes anew at its end.
#[test]
fn what_was_taken_is_noted_and_not_what_was_left() {
    let (w, h) = SMALL;
    let stack = Stack::made("restore-noted", w, h, Shots::PLAIN);
    let place = format!("0,0,{w},{h}");
    let (plain, _) = stack.render("plain", &place, &[]);
    let file = stack.root.join("given.json");
    let given = made_kernels(&json_of(&plain.join("finish.json")), [0.3; 3]);
    std::fs::write(&file, given.to_string()).unwrap();
    stack.render("with", &place, &[(FROM, &file.to_string_lossy())]);
    assert_eq!(taken_in(&stack, "with"), sha_of(&file));

    let own = beside(&stack, "with");
    let was = sha_of(&own);
    std::fs::remove_dir_all(stack.root.join("with/store")).unwrap();
    std::fs::remove_file(stack.root.join("with/master.tiff")).unwrap();
    stack.render("with", &place, &[(FROM, &own.to_string_lossy())]);
    assert!(was != sha_of(&own), "it can fail");
    assert_eq!(taken_in(&stack, "with"), was);
}

/// Where one of the two does not say its stack, nobody can tell whether they are of the
/// same: refused, with a way that harms no window.
#[test]
fn a_window_takes_no_restoration_that_may_be_of_another_stack() {
    let (w, h) = SMALL;
    let stack = Stack::made("restore-whose", w, h, Shots::PLAIN);
    let (kept, _) = stack.render("plain", &format!("0,0,{w},{h}"), &[]);
    let own = json_of(&kept.join("finish.json"));
    let put = |name: &str, record: &Value| {
        let file = stack.root.join(name);
        std::fs::write(&file, record.to_string()).unwrap();
        file.to_string_lossy().into_owned()
    };
    let with = |record: &Value, files: Value, key: Value| {
        let mut record = record.clone();
        record["key"] = key;
        record["files"] = files;
        record
    };
    let given = made_kernels(&own, [0.3; 3]);
    let named = put(
        "named.json",
        &with(&given, own["files"].clone(), Value::Null),
    );
    let nobodys = put("nobodys.json", &with(&given, Value::Null, Value::Null));
    let its_own = put("own.json", &with(&given, Value::Null, own["key"].clone()));
    // A window that an older build filled does not say either.
    let older = put("older.json", &with(&own, Value::Null, own["key"].clone()));
    let finish = |name: &str, from: &str, more: &[&str]| {
        let set = format!("{FROM}={from}");
        let args = [&["--as-filled", "--set", &set], more].concat();
        finished(&stack, name, &kept, &args)
    };
    let right = finish("right", &named, &[]).unwrap().0;
    let said = finish("nobodys", &nobodys, &[]).unwrap_err();
    assert!(said.contains("file does not say which stack"), "{said}");
    assert!(said.contains("in a copy of"), "{said}");
    let said = finish("older", &named, &["--measured", &older]).unwrap_err();
    assert!(said.contains("window's record does not say"), "{said}");
    assert!(said.contains("in a copy of"), "{said}");
    assert!(said.contains("--measured"), "{said}");
    // The advice, followed; and the window's own record needs no name in its own window.
    put(
        "older.json",
        &with(&own, own["files"].clone(), own["key"].clone()),
    );
    let advised = finish("advised", &named, &["--measured", &older])
        .unwrap()
        .0;
    assert_eq!(apart(advised.iter(), right.iter()).0, 0);
    let mine = finish("mine", &its_own, &[]).unwrap().0;
    assert_eq!(apart(mine.iter(), right.iter()).0, 0);
}

/// Where it cannot act it is refused before a shot is read.
#[test]
fn a_restoration_that_cannot_be_taken_is_refused() {
    let (w, h) = SMALL;
    let stack = Stack::made("restore-no", w, h, Shots::PLAIN);
    let (kept, _) = stack.render("plain", &format!("0,0,{w},{h}"), &[]);
    let plain = json_of(&kept.join("finish.json"));
    let good = made_kernels(&plain, [0.3; 3]);
    let put = |name: &str, text: String| {
        let file = stack.root.join(name);
        std::fs::write(&file, text).unwrap();
        file.to_string_lossy().into_owned()
    };
    let mut other = good.clone();
    other["files"] = json!("ab".repeat(32));
    let mut torn = good.clone();
    torn["restoration"]["Kernels"][1]["taps"] = json!([1.0, 0.0]);
    let mut old = good.clone();
    old.as_object_mut().unwrap().remove("files");
    // Four that are whole and no design's: light times five, a wave lifted fiftyfold, a
    // radius that none has, and one side a thousandth heavier than the other.
    let mut five = good.clone();
    let mut wild = made_kernels(&plain, [49.0; 3]);
    wild["files"] = good["files"].clone();
    let mut small = good.clone();
    for c in 0..3 {
        for t in five["restoration"]["Kernels"][c]["taps"]
            .as_array_mut()
            .unwrap()
        {
            *t = json!(t.as_f64().unwrap() * 5.0);
        }
        small["restoration"]["Kernels"][c] = json!({"radius": 0, "taps": [1.0]});
    }
    let mut lopsided = good.clone();
    let taps = &mut lopsided["restoration"]["Kernels"][2]["taps"];
    for (at, by) in [(0, 0.001), (1, -0.001)] {
        taps[at] = json!(taps[at].as_f64().unwrap() + by);
    }
    let [good, other, torn, none, old, five, wild, small, lopsided] = [
        put("good.json", good.to_string()),
        put("other.json", other.to_string()),
        put("torn.json", torn.to_string()),
        put("none.json", plain.to_string()),
        put("old.json", old.to_string()),
        put("five.json", five.to_string()),
        put("wild.json", wild.to_string()),
        put("small.json", small.to_string()),
        put("lopsided.json", lopsided.to_string()),
    ];
    let gone = stack.root.join("gone.json").to_string_lossy().into_owned();
    let map = stack.map.to_string_lossy().into_owned();
    let dir = stack.dir.to_string_lossy().into_owned();
    let out = stack.root.join("out.tiff").to_string_lossy().into_owned();
    let whole = ["--merge", "pyramid", "--srgb"];
    type Case<'a> = (&'a str, &'a [(&'a str, &'a str)], &'a [&'a str], &'a str);
    let cases: [Case; 15] = [
        (&gone, &[], &whole, "gone.json"),
        (&torn, &[], &whole, "radius 4 has 2 numbers"),
        (&five, &[], &whole, "sum to 5.0"),
        (&wild, &[], &whole, "lifts a wave by"),
        (&small, &[], &whole, "a radius of 0 px"),
        (&lopsided, &[], &whole, "not the same from both sides"),
        (&old, &[], &whole, "does not say which stack"),
        (&none, &[], &whole, "holds no restoration"),
        (&other, &[], &whole, "measured on another stack"),
        (
            &good,
            &[("STREHL_OPTICAL_RESTORE", "off")],
            &whole,
            "leaves it out",
        ),
        (
            &good,
            &[("STREHL_OPTICAL_RESTORE_CUTOFF", "0.68,0.76,0.88")],
            &whole,
            "STREHL_OPTICAL_RESTORE_CUTOFF would do nothing",
        ),
        (
            &good,
            &[],
            &["--merge", "pyramid", "--srgb", "--detail", "crisp"],
            "STREHL_DETAIL would do nothing",
        ),
        (
            &good,
            &[],
            &["--merge", "estimator", "--srgb"],
            "--merge pyramid",
        ),
        (
            &good,
            &[("STREHL_PIXEL_SHIFT", "off")],
            &whole,
            "does not restore",
        ),
        (&good, &[], &["--merge", "pyramid"], "does not restore"),
    ];
    for (file, switches, args, says) in cases {
        let mut all = RECIPE.to_vec();
        all.extend([("STREHL_WARPMAP", map.as_str()), (FROM, file)]);
        all.extend(switches);
        let line = [&["stack", &dir, "--out", &out], args].concat();
        let (well, said) = run(&stack.root, &all, &line);
        assert!(!well && said.contains(says), "{says}: {said}");
        assert!(said.contains(FROM), "{said}");
        assert!(!said.contains("the merge ---"), "{said}");
        assert!(!Path::new(&out).exists());
    }
}

/// A render that measured its restoration, and one that is given that same file: the
/// same bytes. With two of the kernels changed about, not.
#[test]
#[ignore = "by hand: 1.6 GB of made shots"]
fn a_render_given_its_own_restoration_writes_the_same_bytes() {
    let stack = Stack::made("restore-own", 2816, 2560, Shots::PLAIN);
    let place = "1376,1000,320,320";
    let on = std::env::var("PITS_WHOLE_CARD").map_or("off", |_| "on");
    let fold = ("STREHL_GPU_FOLD", on);
    // Made light has no lens, so its limit of detail is given.
    let cutoff = ("STREHL_OPTICAL_RESTORE_CUTOFF", "0.68,0.76,0.88");
    let (_, said) = stack.render("measured", place, &[fold, cutoff]);
    let card = said.contains("accumulated on the device");
    assert_eq!(card, on == "on", "{said}");
    let file = beside(&stack, "measured").to_string_lossy().into_owned();
    assert!(said.contains(&file), "{said}");
    let (_, said) = stack.render("given", place, &[fold, (FROM, &file)]);
    assert!(said.contains("nothing measured here"), "{said}");
    assert!(pictures(&stack, "measured") == pictures(&stack, "given"));

    let mut swapped = json_of(Path::new(&file));
    let kernels = swapped["restoration"]["Kernels"].as_array_mut().unwrap();
    kernels.swap(0, 2);
    let other = stack.root.join("swapped.json");
    std::fs::write(&other, swapped.to_string()).unwrap();
    let other = other.to_string_lossy().into_owned();
    stack.render("swapped", place, &[fold, (FROM, &other)]);
    let [a, b] = ["measured", "swapped"].map(|n| pictures(&stack, n));
    assert!(a[0] != b[0] && a[1] != b[1]);
}

/// A window inside a larger picture, with the restoration measured: at the place it
/// is the whole render's master to the bit, given the light the whole merged there and
/// what the whole measured. Prints how far in from the border the last difference lies.
/// By hand, for the shots are 1.6 GB: `PITS_WHOLE_PROGRAM` naming a release build.
#[test]
#[ignore = "by hand: 1.6 GB of made shots and more"]
fn a_finished_window_inside_the_picture_is_the_master_there() {
    let (w, h) = (2816, 2560);
    let stack = Stack::made("finish-inside", w, h, Shots::PLAIN);
    let place = "1376,1000,320,320";
    // Made light has no lens, so its limit of detail is given.
    let cutoff = ("STREHL_OPTICAL_RESTORE_CUTOFF", "0.68,0.76,0.88");
    let (kept, said) = stack.render("whole", place, &[cutoff]);
    assert!(said.contains("optical restore : ON"), "{said}");
    let head: Value =
        serde_json::from_slice(&std::fs::read(kept.join("window.json")).unwrap()).unwrap();
    let rect: [usize; 4] = std::array::from_fn(|i| 2 * head["rect"][i].as_u64().unwrap() as usize);
    let [x0, y0, ww, wh] = rect;
    assert!(x0 > 0 && x0 + ww < w && y0 + wh < h, "{rect:?}");
    let all = master(&stack.root.join("whole/master.tiff"));
    let whole: Vec<f32> = (y0..y0 + wh)
        .flat_map(|y| all[3 * (y * w + x0)..3 * (y * w + x0 + ww)].to_vec())
        .collect();
    let light = kept.join("whole.f32").to_string_lossy().into_owned();
    // The deepest difference from a cut edge, in master px, and what the place holds.
    // The picture's own edge is no cut: above, the window goes on to it.
    assert_eq!(y0, 0);
    let against = |name: &str, args: &[&str], from: usize| -> (usize, usize, f32) {
        let (it, _) = finished(&stack, name, &kept, args).unwrap();
        let differs = |i: &usize| it[*i].to_bits() != whole[*i].to_bits();
        let depth = |i: usize| {
            let (x, y) = (i / 3 % ww, i / 3 / ww);
            x.min(ww - 1 - x).min(wh - 1 - y)
        };
        let deepest = (0..it.len()).filter(differs).map(depth).max();
        let inside = |i: &usize| depth(*i) >= from;
        let there: Vec<usize> = (0..it.len()).filter(inside).collect();
        let n = there.iter().filter(|i| differs(i)).count();
        let most = there.iter().map(|i| (it[*i] - whole[*i]).abs());
        let most = 65535.0 * most.fold(0.0, f32::max);
        println!("{name}: deepest {deepest:?}; from {from} px on {n} differ, by {most} of 65535");
        (deepest.unwrap_or(0), n, most)
    };
    let as_whole = ["--as-filled", "--light", &light];
    let (_, n, _) = against("same", &as_whole, 256);
    assert_eq!(n, 0);
    // The window's own fold: a cut edge spoils it farther in than it spoils the finish.
    let (_, _, most) = against("folded", &["--as-filled"], 896);
    assert!(most < 1.0, "{most}");
    let with = |args: &[&'static str]| [&as_whole[..], args].concat();
    assert!(
        against(
            "radius",
            &with(&["--set", "STREHL_GLINT_LAYER_RADIUS=8"]),
            256
        )
        .1 > 0
    );
    let mut record: Value =
        serde_json::from_slice(&std::fs::read(kept.join("finish.json")).unwrap()).unwrap();
    let kernels = &mut record["restoration"]["Kernels"];
    let red = kernels[0].take();
    kernels[0] = kernels[2].take();
    kernels[2] = red;
    let file = stack.root.join("swapped.json");
    std::fs::write(&file, record.to_string()).unwrap();
    let file = file.to_string_lossy().into_owned();
    let swapped = [&as_whole[..], &["--measured", &file]].concat();
    assert!(against("swapped", &swapped, 256).1 > 0);
    // Measured on the window alone: near, and not the same.
    let cutoff = format!("{}={}", cutoff.0, cutoff.1);
    let alone = ["--as-filled", "--alone", "--set", &cutoff];
    let (_, n, _) = against("alone", &alone, 896);
    assert!(n > 0);
}

/// `STREHL_GLINT_LAYER_SPARE=vouched`: a window finished under it, from a render that
/// ran without it, is the master of a render that ran with it, to the bit.
#[test]
fn a_window_finished_with_spared_lines_is_the_whole_render_with_them() {
    let (w, h) = SMALL;
    let stack = Stack::made("lines", w, h, Shots::LINE);
    let place = format!("0,0,{w},{h}");
    let (kept, _) = stack.render("without", &place, &[]);
    let (_, said) = stack.render("with", &place, &[LINES]);
    println!("{}", spared(&said));
    let [without, with] =
        ["without", "with"].map(|n| master(&stack.root.join(n).join("master.tiff")));
    assert!(
        apart(without.iter(), with.iter()).0 > 0,
        "no line is spared"
    );
    let set = format!("{}={}", LINES.0, LINES.1);
    let (mine, _) = finished(&stack, "finished", &kept, &["--as-filled", "--set", &set]).unwrap();
    assert_eq!(apart(mine.iter(), with.iter()).0, 0);
}

/// The card and the processor spare the same lines: the masters, the photographs and
/// what the program says of them are the same.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn spared_lines_are_the_same_from_the_card_and_the_processor() {
    let (w, h) = SMALL;
    let stack = Stack::made("lines-card", w, h, Shots::LINE);
    let place = format!("0,0,{w},{h}");
    for lines in [LINES, (LINES.0, "off")] {
        let of = |on: &str| {
            let name = format!("{}-{on}", lines.1);
            let (_, said) = stack.render(&name, &place, &[lines, ("STREHL_GPU_FOLD", on)]);
            let card = said.contains("accumulated on the device");
            assert_eq!(card, on == "on", "{said}");
            let read = |file: &str| std::fs::read(stack.root.join(&name).join(file)).unwrap();
            (read("master.tiff"), read("photo.tiff"), spared(&said))
        };
        let (processor, card) = (of("off"), of("on"));
        println!("{} {}", lines.1, card.2);
        assert!(processor == card, "{}", lines.1);
    }
}

/// The card's whole render with the form is the processor's, to the bit: its light, its
/// mask, its master and its picture, with and without shorter exposures. A shot changed
/// between the reads stops it.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn the_cards_two_reads_are_the_processors() {
    let (w, h) = SMALL;
    let place = format!("0,0,{w},{h}");
    for (name, shots) in [
        ("plain", Shots::PLAIN),
        ("short", Shots::SHORT),
        ("bright", Shots::BRIGHT),
    ] {
        let short = shots.short;
        let stack = Stack::made(&format!("two-{name}"), w, h, shots);
        for from in ["2", "1"] {
            let level = (HAZE_FROM, from);
            let of = |on: &str, form: &[(&str, &str)]| {
                let out = format!("{name}-{from}-{on}-{}", form.len());
                let switches = [form, &[level, ("STREHL_GPU_FOLD", on)][..]].concat();
                let (kept, said) = stack.render(&out, &place, &switches);
                let card = said.contains("accumulated on the device");
                assert_eq!(card, on == "on", "{said}");
                if !form.is_empty() {
                    let read = PLANES - usize::from(short);
                    let same = format!("all {read} planes came out as in the first read");
                    assert_eq!(said.matches(&same).count(), 1, "{said}");
                    assert_eq!(said.contains("planes once more, on the card"), card);
                }
                let read = |file: &str| std::fs::read(stack.root.join(&out).join(file));
                let mut all = vec![std::fs::read(kept.join("whole.f32")).unwrap()];
                all.extend([read("master.tiff").unwrap(), read("photo.tiff").unwrap()]);
                all.extend(read("master.pits-mask.tiff"));
                all.extend(read("master.pits.json"));
                all
            };
            let (processor, card) = (of("off", &[PITS]), of("on", &[PITS]));
            assert_eq!(processor.len(), 5);
            for (part, (a, b)) in processor.iter().zip(&card).enumerate() {
                println!("{name}, haze from {from}, part {part}: {} bytes", a.len());
                assert!(a == b, "{name} {from}: part {part} differs");
            }
            // It can fail: without the form the light is another, on both alike.
            let (plain, too) = (of("off", &[]), of("on", &[]));
            assert!(plain == too && plain[0] != card[0]);
        }
    }
}

const HAZE_FROM: &str = "STREHL_PYRAMID_COARSE_EVIDENCE_FINEST";

/// A short exposure that goes between the card's two reads stops it by the plane's
/// number, and it says which.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn a_short_exposure_that_goes_between_the_cards_reads_is_named() {
    let stack = Stack::made("gone-card", SMALL.0, SMALL.1, Shots::BRIGHT);
    let name = thirtieth(THIRD);
    let on = [PITS, ("STREHL_GPU_FOLD", "on")];
    let (well, said) = render_without(&stack, &on, &name, Some("folded          :"));
    let words = format!("a short exposure of plane {THIRD} is missing now ({name})");
    assert!(!well && said.contains(&words), "{said}");
}

const LINES: (&str, &str) = ("STREHL_GLINT_LAYER_SPARE", "vouched");

/// The line in which the program says how much it spared.
fn spared(said: &str) -> String {
    let line = said
        .lines()
        .find(|l| l.contains("of what the others would draw is left"));
    line.unwrap_or_default().to_owned()
}
