//! Probe for `docs/proposals/agent-toolbox-2/ledger.md`: a history of N
//! entries as JSON lines, each naming the hash of the one before it.
//! Measures writing, reading, checking, folding into the state, blame for a
//! place, and the state with one entry off. Keys are made in memory from fixed
//! bytes and never written: they protect nothing.
use anyhow::{Result, ensure};
use ed25519_dalek::{Signature, Signer, SigningKey, VerifyingKey, verify_batch};
use rayon::prelude::*;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{collections::BTreeMap, time::Instant};

/// Tiles of 64 px on a 9504 x 6336 picture.
const TW: u32 = 149;
const TH: u32 = 99;

#[derive(Serialize, Deserialize, Clone)]
struct Entry {
    n: u32,
    before: String,
    at: u64,
    hand: String,
    session: String,
    cause: String,
    stage: String,
    /// `nudge` adds to a number; `set` replaces it.
    write: Vec<Write>,
    /// Tiles whose finished pixels moved: `[row, first, end)`.
    tiles: Vec<[u32; 3]>,
    moved: f32,
    claim: String,
    evidence: Vec<String>,
    after_reading: Vec<String>,
}
#[derive(Serialize, Deserialize, Clone)]
struct Write {
    field: String,
    how: String,
    value: f32,
}

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0
    }
    fn below(&mut self, n: u32) -> u32 {
        (self.next() % u64::from(n)) as u32
    }
}

fn hex(b: &[u8]) -> String {
    b.iter().map(|x| format!("{x:02x}")).collect()
}
fn sha(b: &[u8]) -> [u8; 32] {
    Sha256::digest(b).into()
}
fn ms(t: Instant) -> f64 {
    t.elapsed().as_secs_f64() * 1e3
}
fn best<T>(mut f: impl FnMut() -> T) -> f64 {
    (0..7)
        .map(|_| {
            let t = Instant::now();
            std::hint::black_box(f());
            ms(t)
        })
        .fold(f64::MAX, f64::min)
}

fn make(n: u32) -> Vec<Entry> {
    let mut r = Rng(0x9e37_79b9_7f4a_7c15);
    let causes = ["spot", "glint disc", "leg lift", "hot site", "edge line", "tone"];
    (0..n)
        .map(|i| {
            // Most changes are small and local, one in fifty is global.
            let global = i % 50 == 0;
            let tiles = if global {
                (0..TH).map(|y| [y, 0, TW]).collect()
            } else {
                let (w, h) = (1 + r.below(6), 1 + r.below(6));
                let (x, y) = (r.below(TW - w), r.below(TH - h));
                (y..y + h).map(|yy| [yy, x, x + w]).collect()
            };
            Entry {
                n: i,
                before: String::new(),
                at: 1_800_000_000 + u64::from(i) * 7,
                hand: if i % 9 == 0 { "person" } else { "agent" }.into(),
                session: format!("s{:04}", i / 120),
                cause: causes[r.below(6) as usize].into(),
                stage: "develop".into(),
                write: vec![Write {
                    field: if global {
                        "global.exposure".into()
                    } else {
                        format!("regions.e{}.exposure", r.below(n.max(2)))
                    },
                    how: if i % 4 == 0 { "set" } else { "nudge" }.into(),
                    value: r.below(100) as f32 / 200.0,
                }],
                tiles,
                moved: r.below(1000) as f32 / 1000.0,
                claim: "Light at the place nearer the sharp plane; the scales beside it unchanged".into(),
                evidence: vec![hex(&sha(&r.next().to_le_bytes())), hex(&sha(&r.next().to_le_bytes()))],
                after_reading: Vec::new(),
            }
        })
        .collect()
}

fn state(entries: &[Entry], off: Option<u32>) -> BTreeMap<&str, f32> {
    let mut s = BTreeMap::new();
    for e in entries {
        if Some(e.n) == off {
            continue;
        }
        for w in &e.write {
            let v = s.entry(w.field.as_str()).or_insert(0.0);
            if w.how == "set" { *v = w.value } else { *v += w.value }
        }
    }
    s
}

fn chain_ok(lines: &[&[u8]], hashes: &[[u8; 32]]) -> bool {
    lines.par_iter().enumerate().skip(1).all(|(i, l)| {
        // `"before":"<64 hex>"` is the second field of every line.
        let at = l.windows(10).position(|w| w == b"\"before\":\"").unwrap() + 10;
        l[at..at + 64] == *hex(&hashes[i - 1]).as_bytes()
    })
}

fn main() -> Result<()> {
    println!("threads {}", rayon::current_num_threads());
    let key = SigningKey::from_bytes(&sha(b"probe key, protects nothing"));
    let public: VerifyingKey = key.verifying_key();
    for n in [100u32, 1_000, 10_000] {
        let mut entries = make(n);
        let t = Instant::now();
        let mut before = [0u8; 32];
        let mut text = Vec::new();
        let mut signatures: Vec<Signature> = Vec::new();
        let mut hashes = Vec::new();
        for e in &mut entries {
            e.before = hex(&before);
            let line = serde_json::to_vec(e)?;
            before = sha(&line);
            hashes.push(before);
            text.extend_from_slice(&line);
            text.push(b'\n');
        }
        let write = ms(t);
        let t = Instant::now();
        for h in &hashes {
            signatures.push(key.sign(h));
        }
        let sign = ms(t);
        let packed = zstd::encode_all(&text[..], 3)?;
        println!(
            "\n{n} entries: {:.2} MB as text ({} bytes each), {:.2} MB packed; made {write:.1} ms; {:.1} us a signature",
            text.len() as f64 / 1e6,
            text.len() / n as usize,
            packed.len() as f64 / 1e6,
            sign * 1e3 / f64::from(n)
        );
        let lines: Vec<&[u8]> = text.split(|b| *b == b'\n').filter(|l| !l.is_empty()).collect();
        let read = best(|| {
            lines
                .par_iter()
                .map(|l| serde_json::from_slice::<Entry>(l).unwrap())
                .collect::<Vec<_>>()
        });
        let read1 = best(|| {
            lines.iter().map(|l| serde_json::from_slice::<Entry>(l).unwrap()).collect::<Vec<_>>()
        });
        let check = best(|| {
            let h: Vec<[u8; 32]> = lines.par_iter().map(|l| sha(l)).collect();
            assert!(chain_ok(&lines, &h));
        });
        let one = best(|| public.verify_strict(&before, signatures.last().unwrap()).unwrap());
        let each = best(|| {
            hashes
                .par_iter()
                .zip(&signatures)
                .for_each(|(h, s)| public.verify_strict(h, s).unwrap())
        });
        let each1 = if n <= 1000 {
            best(|| hashes.iter().zip(&signatures).for_each(|(h, s)| public.verify_strict(h, s).unwrap()))
        } else {
            f64::NAN
        };
        let refs: Vec<&[u8]> = hashes.iter().map(|h| &h[..]).collect();
        let keys = vec![public; n as usize];
        let batch = best(|| verify_batch(&refs, &signatures, &keys).unwrap());
        println!("  read {read1:.1} ms on 1 thread, {read:.1} on all; hashes and chain {check:.2} ms");
        println!(
            "  signatures: only the last {:.3} ms; each one {each1:.0} ms on 1 thread, {each:.1} on all; batch {batch:.0} on 1",
            one
        );
        let fold = best(|| state(&entries, None).len());
        let off = best(|| state(&entries, Some(n / 2)).len());
        // Index: for each tile the entries that moved it.
        let t = Instant::now();
        let mut index: Vec<Vec<u32>> = vec![Vec::new(); (TW * TH) as usize];
        for e in &entries {
            for [y, a, b] in &e.tiles {
                for x in *a..*b {
                    index[(y * TW + x) as usize].push(e.n);
                }
            }
        }
        let build = ms(t);
        let deepest = index.iter().map(Vec::len).max().unwrap();
        let blame = best(|| index[(50 * TW + 75) as usize].clone());
        println!(
            "  state {fold:.2} ms; with one entry off {off:.2} ms; index of tiles {build:.1} ms, deepest {deepest}; who moved this place {:.4} ms",
            blame
        );
        // Must fail: one byte changed in the middle of the history.
        let mut bad = text.clone();
        let mid = bad.len() / 2;
        let at = mid + bad[mid..].windows(8).position(|w| w == b"\"claim\":").unwrap() + 12;
        bad[at] ^= 1;
        let bl: Vec<&[u8]> = bad.split(|b| *b == b'\n').filter(|l| !l.is_empty()).collect();
        let bh: Vec<[u8; 32]> = bl.par_iter().map(|l| sha(l)).collect();
        ensure!(!chain_ok(&bl, &bh), "a changed history passed");
        println!("  one changed byte in the middle: refused");
    }
    Ok(())
}
