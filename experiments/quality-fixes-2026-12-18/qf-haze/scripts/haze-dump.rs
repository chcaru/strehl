//! Diagnostic (lane qf-haze): `STREHL_HAZE_DUMP=<dir>` with `STREHL_HAZE_RECTS=x,y,w,h;...` (level-0
//! pixels, corners on multiples of 128) writes what the device fold reads and gives, cropped: every
//! folded frame's planes as supplied and its luma variance, and every finish's planes and blend maps.
//! It only reads the device. Raw little-endian f32.
use std::io::Write;
use std::sync::OnceLock;
use std::sync::atomic::{AtomicUsize, Ordering};

pub(crate) struct Dump {
    pub dir: std::path::PathBuf,
    pub rects: Vec<[usize; 4]>,
}

static PASS: AtomicUsize = AtomicUsize::new(0);
static FINISH: AtomicUsize = AtomicUsize::new(0);

pub(crate) fn on() -> Option<&'static Dump> {
    static D: OnceLock<Option<Dump>> = OnceLock::new();
    D.get_or_init(|| {
        let dir = std::path::PathBuf::from(std::env::var("STREHL_HAZE_DUMP").ok()?);
        let rects = std::env::var("STREHL_HAZE_RECTS")
            .expect("STREHL_HAZE_RECTS")
            .split(';')
            .map(|r| {
                let v: Vec<usize> = r.split(',').map(|n| n.parse().expect("a rect")).collect();
                [v[0], v[1], v[2], v[3]]
            })
            .collect();
        std::fs::create_dir_all(&dir).expect("the dump folder");
        Some(Dump { dir, rects })
    })
    .as_ref()
}

/// The pass number of a fold whose frame count is `folded` (0 starts one).
pub(crate) fn pass(folded: usize) -> usize {
    if folded == 0 {
        PASS.fetch_add(1, Ordering::SeqCst) + 1
    } else {
        PASS.load(Ordering::SeqCst)
    }
}

pub(crate) fn next_finish() -> usize {
    FINISH.fetch_add(1, Ordering::SeqCst)
}

impl Dump {
    /// The crop `rects[r]` at level `k` of every plane, appended to `name-r<r>.f32`.
    pub fn crop(&self, name: &str, planes: &[&[f32]], w: usize, h: usize, k: usize) {
        for (r, rect) in self.rects.iter().enumerate() {
            if (w << k) < rect[0] + rect[2] {
                continue; // the device's self-test folds a small picture
            }
            let up = |v: usize| v.div_ceil(1 << k);
            let (x0, y0) = (rect[0] >> k, rect[1] >> k);
            let (x1, y1) = (up(rect[0] + rect[2]).min(w), up(rect[1] + rect[3]).min(h));
            let path = self.dir.join(format!("{name}-r{r}.f32"));
            let mut f = std::io::BufWriter::new(
                std::fs::OpenOptions::new()
                    .create(true)
                    .append(true)
                    .open(path)
                    .expect("a dump file"),
            );
            for p in planes {
                for y in y0..y1 {
                    f.write_all(bytemuck::cast_slice(&p[y * w + x0..y * w + x1]))
                        .expect("the dump");
                }
            }
            f.flush().expect("the dump");
        }
    }

    pub fn note(&self, line: &str) {
        let mut f = std::fs::OpenOptions::new()
            .create(true)
            .append(true)
            .open(self.dir.join("notes.txt"))
            .expect("the notes");
        writeln!(f, "{line}").expect("the notes");
    }
}
