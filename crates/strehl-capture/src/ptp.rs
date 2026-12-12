//! Original, bounded Sony Camera Remote Command PTP 3 client.
//! Wire definitions: owner's 2.02 reference pp. 43–49, 110–120, 460–463,
//! 567–568, 645–646 and 691. This is a separate exclusive USB owner, not an
//! SDK property-code extension. The first qualified model is ILCE-7CR.
#![cfg_attr(not(target_os = "linux"), allow(dead_code, unused_imports))]
use anyhow::{Context, Result, bail, ensure};
use base64::Engine;
use serde_json::{Value, json};
use std::{
    collections::BTreeMap,
    fs::OpenOptions,
    io::{BufRead, Write},
    path::{Path, PathBuf},
    thread,
    time::{Duration, Instant},
};

const META_LIMIT: usize = 16 * 1024 * 1024;
pub const MEMBER_LIMIT: u64 = 160 * 1024 * 1024;

trait Link {
    fn write(&mut self, bytes: &[u8]) -> Result<()>;
    fn read(&mut self, bytes: &mut [u8]) -> Result<usize>;
    fn event(&mut self) -> Result<Option<Vec<u8>>>;
}

struct Ptp<L> {
    link: L,
    tx: u32,
    buffer: Vec<u8>,
    cursor: usize,
    poisoned: bool,
}
impl<L: Link> Ptp<L> {
    fn new(link: L) -> Self {
        Self {
            link,
            tx: 0,
            buffer: Vec::new(),
            cursor: 0,
            poisoned: false,
        }
    }
    fn take(&mut self, count: usize, output: &mut impl Write) -> Result<()> {
        let mut remaining = count;
        while remaining != 0 {
            if self.cursor == self.buffer.len() {
                self.buffer.resize(1024 * 1024, 0);
                let n = self.link.read(&mut self.buffer)?;
                ensure!(
                    n > 0 && n <= self.buffer.len(),
                    "Empty/invalid USB data transfer"
                );
                self.buffer.truncate(n);
                self.cursor = 0;
            }
            let n = remaining.min(self.buffer.len() - self.cursor);
            output.write_all(&self.buffer[self.cursor..self.cursor + n])?;
            self.cursor += n;
            remaining -= n;
        }
        Ok(())
    }
    fn command(&mut self, op: u16, args: &[u32], outgoing: Option<&[u8]>) -> Result<Vec<u8>> {
        let mut bytes = Vec::new();
        self.stream(op, args, outgoing, META_LIMIT, &mut bytes)?;
        Ok(bytes)
    }
    fn stream(
        &mut self,
        op: u16,
        args: &[u32],
        outgoing: Option<&[u8]>,
        bound: usize,
        output: &mut impl Write,
    ) -> Result<usize> {
        ensure!(
            !self.poisoned,
            "USB transaction uncertain; close the session, never retry the shutter"
        );
        self.poisoned = true;
        ensure!(args.len() <= 5, "Too many PTP parameters");
        let tx = self.tx;
        self.tx = self
            .tx
            .checked_add(1)
            .context("PTP transaction counter exhausted")?;
        let mut packet = header(12 + args.len() * 4, 1, op, tx);
        for arg in args {
            packet.extend(arg.to_le_bytes());
        }
        self.link.write(&packet)?;
        if let Some(data) = outgoing {
            ensure!(data.len() <= META_LIMIT, "Oversized outgoing property");
            let mut packet = header(12 + data.len(), 2, op, tx);
            packet.extend(data);
            self.link.write(&packet)?;
        }
        let mut size = 0;
        let mut seen_data = false;
        loop {
            let mut h = Vec::with_capacity(12);
            self.take(12, &mut h)?;
            let mut r = Reader::new(&h);
            let length = r.number(4)? as usize;
            let kind = r.number(2)?;
            let code = r.number(2)?;
            let received_tx = r.number(4)?;
            ensure!(
                length >= 12 && received_tx == u64::from(tx),
                "Invalid PTP container length or transaction"
            );
            if kind == 2 {
                ensure!(
                    !seen_data && code == u64::from(op) && outgoing.is_none(),
                    "Unexpected PTP data phase"
                );
                size = length - 12;
                ensure!(size <= bound, "PTP payload exceeds reserved bound");
                self.take(size, output)?;
                seen_data = true;
            } else {
                ensure!(
                    kind == 3 && length <= 32 && (length - 12).is_multiple_of(4),
                    "Invalid PTP response"
                );
                self.take(length - 12, &mut std::io::sink())?;
                // A complete explicit rejection leaves the transport synchronized.
                self.poisoned = false;
                ensure!(
                    code == 0x2001,
                    "PTP operation 0x{op:04x} rejected: 0x{code:04x}"
                );
                return Ok(size);
            }
        }
    }
    fn properties(&mut self) -> Result<Properties> {
        parse_properties(&self.command(0x9209, &[0, 1], None)?)
    }
    fn events(&mut self) -> Result<Vec<(u16, u32)>> {
        let mut events = Vec::new();
        for _ in 0..512 {
            let Some(b) = self.link.event()? else {
                return Ok(events);
            };
            events.extend(parse_events(&b)?);
        }
        bail!("Camera event flood; capture stopped")
    }
}
fn parse_events(bytes: &[u8]) -> Result<Vec<(u16, u32)>> {
    let mut result = Vec::new();
    let mut r = Reader::new(bytes);
    while r.cursor < bytes.len() {
        let length = r.number(4)? as usize;
        ensure!(
            (12..=32).contains(&length) && (length - 12).is_multiple_of(4),
            "Malformed PTP event length"
        );
        ensure!(r.number(2)? == 4, "Malformed PTP event type");
        let code = r.number(2)? as u16;
        r.number(4)?;
        let args = r.take(length - 12)?;
        let arg = if args.len() >= 4 {
            u32::from_le_bytes(args[..4].try_into()?)
        } else {
            0
        };
        result.push((code, arg));
    }
    Ok(result)
}
fn interrupt_bytes(code: i32, count: i32, mut bytes: Vec<u8>) -> Result<Option<Vec<u8>>> {
    // libusb timeouts can still contain transferred bytes. The event parser
    // validates complete containers; never discard an arrived focus result.
    if code == -7 && count == 0 {
        return Ok(None);
    }
    ensure!(
        matches!(code, 0 | -7) && count >= 12 && count as usize <= bytes.len(),
        "USB event read failed: {code}, {count} bytes"
    );
    bytes.truncate(count as usize);
    Ok(Some(bytes))
}

fn header(length: usize, kind: u16, code: u16, tx: u32) -> Vec<u8> {
    let mut v = Vec::with_capacity(length.min(4096));
    v.extend((length as u32).to_le_bytes());
    v.extend(kind.to_le_bytes());
    v.extend(code.to_le_bytes());
    v.extend(tx.to_le_bytes());
    v
}

struct Reader<'a> {
    bytes: &'a [u8],
    cursor: usize,
}
impl<'a> Reader<'a> {
    fn new(bytes: &'a [u8]) -> Self {
        Self { bytes, cursor: 0 }
    }
    fn take(&mut self, count: usize) -> Result<&'a [u8]> {
        let end = self
            .cursor
            .checked_add(count)
            .context("Dataset length overflow")?;
        let bytes = self
            .bytes
            .get(self.cursor..end)
            .context("Truncated PTP dataset")?;
        self.cursor = end;
        Ok(bytes)
    }
    fn number(&mut self, width: usize) -> Result<u64> {
        ensure!(width <= 8, "Unsupported numeric width");
        let mut v = [0; 8];
        v[..width].copy_from_slice(self.take(width)?);
        Ok(u64::from_le_bytes(v))
    }
    fn value(&mut self, ty: u16) -> Result<Value> {
        if ty == 0xffff {
            let n = self.number(1)? as usize;
            let b = self.take(n * 2)?;
            let words: Vec<u16> = b
                .as_chunks::<2>()
                .0
                .iter()
                .map(|c| u16::from_le_bytes([c[0], c[1]]))
                .collect();
            return Ok(json!(String::from_utf16(&words)?.trim_end_matches('\0')));
        }
        if ty & 0x4000 != 0 {
            let n = self.number(4)? as usize;
            ensure!(
                n <= 65536 && ty & !0x4000 <= 10,
                "Oversized/invalid PTP array"
            );
            return (0..n)
                .map(|_| self.value(ty & !0x4000))
                .collect::<Result<Vec<_>>>()
                .map(Value::Array);
        }
        ensure!((1..=10).contains(&ty), "Unknown PTP datatype 0x{ty:x}");
        let width = 1usize << ((ty - 1) / 2);
        if width == 16 {
            return Ok(json!(
                self.take(width)?
                    .iter()
                    .map(|b| format!("{b:02x}"))
                    .collect::<String>()
            ));
        }
        let n = self.number(width)?;
        Ok(if ty % 2 == 1 {
            json!(((n << (64 - width * 8)) as i64) >> (64 - width * 8))
        } else {
            json!(n)
        })
    }
}
#[derive(Clone, Debug)]
struct Property {
    ty: u16,
    writable: bool,
    enabled: u8,
    value: Value,
    form: u8,
    allowed: Vec<Value>,
}
type Properties = BTreeMap<u16, Property>;
fn parse_properties(bytes: &[u8]) -> Result<Properties> {
    let mut r = Reader::new(bytes);
    let count = r.number(8)?;
    ensure!(count <= 4096, "Too many properties");
    let mut properties = BTreeMap::new();
    for _ in 0..count {
        let code = r.number(2)? as u16;
        let ty = r.number(2)? as u16;
        let writable = r.number(1)? == 1;
        let enabled = r.number(1)? as u8;
        r.value(ty)?;
        let value = r.value(ty)?;
        let form = r.number(1)? as u8;
        let mut allowed = Vec::new();
        match form {
            0 => (),
            1 => {
                for _ in 0..3 {
                    allowed.push(r.value(ty)?);
                }
            }
            2 => {
                let n = r.number(2)?;
                for _ in 0..n {
                    allowed.push(r.value(ty)?);
                }
                let n = r.number(2)?;
                for _ in 0..n {
                    r.value(ty)?;
                }
            }
            _ => bail!("Unknown PTP property form"),
        }
        ensure!(
            properties
                .insert(
                    code,
                    Property {
                        ty,
                        writable,
                        enabled,
                        value,
                        form,
                        allowed
                    }
                )
                .is_none(),
            "Duplicate property"
        );
    }
    ensure!(r.cursor == bytes.len(), "Trailing property dataset bytes");
    Ok(properties)
}
fn value(p: &Properties, code: u16) -> Result<u64> {
    let property = p
        .get(&code)
        .with_context(|| format!("Camera lacks property 0x{code:04x}"))?;
    ensure!(
        property.enabled != 0,
        "Camera property 0x{code:04x} is unavailable"
    );
    property.value.as_u64().context("Non-numeric property")
}
/// Whether the camera took a setting: it reads back what was asked. The
/// magnifier (0xd254: ratio << 32 | x << 16 | y) is taken once its ratio
/// reads back; the camera keeps the centre where the magnified view stays
/// inside the frame. MEASURED on the A7CR, 2026-11-25: at 9.3x it holds
/// the centre within x 73..567, y 59..421 of 639 x 479 and moves a centre
/// outside to the nearest edge (asked 478, 53, it reads 478, 59), with the
/// magnifier off as well. A subject box at the frame's top or side edge
/// asked for such a centre, and the exact comparison failed the stillness
/// check with "Setting 0xd254 did not read back".
fn took(code: u16, asked: u64, read: u64) -> bool {
    if code == 0xd254 {
        read >> 32 == asked >> 32
    } else {
        read == asked
    }
}
fn valid_setting(p: &Property, n: u64, magnifier: bool) -> Result<()> {
    ensure!(
        p.writable && p.enabled == 1 && matches!(p.ty, 2 | 4 | 6 | 8),
        "Camera setting is read-only in this mode"
    );
    if p.form == 1 {
        let v = p
            .allowed
            .iter()
            .map(|v| v.as_u64().context("Invalid unsigned range"))
            .collect::<Result<Vec<_>>>()?;
        ensure!(
            v.len() == 3
                && n >= v[0]
                && n <= v[1]
                && (v[2] == 0 || (n - v[0]).is_multiple_of(v[2])),
            "Setting outside advertised range"
        );
    } else if p.form == 2 {
        ensure!(
            p.allowed
                .iter()
                .any(|v| v.as_u64().is_some_and(|v| if magnifier {
                    v >> 32 == n >> 32
                } else {
                    v == n
                })),
            "Setting outside advertised choices"
        );
    }
    Ok(())
}
fn live_jpeg(bytes: &[u8]) -> Result<&[u8]> {
    let mut r = Reader::new(bytes);
    let offset = r.number(4)? as usize;
    let size = r.number(4)? as usize;
    ensure!(offset >= 16 && size >= 4, "Invalid preview offsets");
    let end = offset
        .checked_add(size)
        .context("Preview length overflow")?;
    let jpeg = bytes.get(offset..end).context("Preview outside payload")?;
    ensure!(jpeg.starts_with(&[0xff, 0xd8]), "Invalid preview JPEG");
    Ok(jpeg)
}
fn object_info(bytes: &[u8]) -> Result<(usize, String, u64)> {
    let mut r = Reader::new(bytes);
    r.number(4)?;
    let format = r.number(2)?;
    r.number(2)?;
    let size = r.number(4)? as usize;
    r.take(36)?;
    let sequence = r.number(4)?;
    let name = r
        .value(0xffff)?
        .as_str()
        .context("Invalid object filename")?
        .to_owned();
    ensure!(
        format == 0xb101 && name.to_ascii_lowercase().ends_with(".arw"),
        "Expected Sony RAW, received {name}"
    );
    ensure!(
        (1024..=MEMBER_LIMIT as usize).contains(&size),
        "A7CR RAW exceeds reserved member size"
    );
    Ok((size, name, sequence))
}

struct Camera<L> {
    ptp: Ptp<L>,
    ram: PathBuf,
    saved: Vec<(u16, u64)>,
    frame: u64,
    group: u64,
    uncertain: bool,
    configured: bool,
    shots: usize,
    /// H26: the pixel-shift interval (0xd23b) the groups are shot at:
    /// [`SHORTEST_INTERVAL`] unless a command chose one of the camera's.
    interval: u64,
    /// Where the last group sent the lens after its last exposure, and when
    /// the camera reported that move's result: the next `focus` to the same
    /// target only waits out what is left of its settle.
    pre_moved: Option<(u16, Instant)>,
}

/// Camera events the bridge acts on (Sony PTP 3 event codes).
const EVENT_IMAGE_ARRIVED: u16 = 0xc206;
const EVENT_FOCUS_RESULT: u16 = 0xc218;

/// The camera's own value for its shortest pixel-shift interval (0xd23b).
const SHORTEST_INTERVAL: u64 = 65535;

/// Pixel-shift shot counts the bridge sets (0xd23a). Sixteen is set but not
/// shot: the engine has no assembly for a sixteen-shot group yet.
const SHOT_COUNTS: [u64; 3] = [1, 4, 16];

/// Capture-mode settings `mode` requires that `configure` sets at connect
/// when the body reads otherwise (H30): drive mode, file type, RAW
/// compression, at the values the bridge has always required.
const CONNECT_SETTINGS: [(u16, u64, &str); 3] = [
    (0x5013, 1, "DriveMode"),
    (0xd253, 1, "FileType"),
    (0xd288, 5, "RAW_FileCompressionType"),
];

/// What a capture loop does next.
#[derive(Debug, PartialEq)]
enum Act {
    Wait,
    /// Fetch the RAW the camera reports ready.
    Fetch,
    /// Every exposure of the group is in the camera: send the lens on.
    Move(u16),
    /// Group fetched, camera idle and the lens (if sent) settled.
    Done,
}

/// One group's progress, decided only from what the camera reports, so the
/// order of a capture can be tested with scripted reports. Times are seconds
/// since the shutter.
struct Group {
    shots: usize,
    focus: u64,
    next: Option<(u16, f64)>,
    arrivals: usize,
    active_seen: bool,
    files: usize,
    moved_at: Option<f64>,
    result_at: Option<f64>,
    at_target_since: Option<f64>,
    idle_since: Option<f64>,
}
impl Group {
    fn new(shots: usize, focus: u64, next: Option<(u16, u32)>) -> Self {
        Self {
            shots,
            focus,
            next: next.map(|(t, ms)| (t, f64::from(ms) / 1000.0)),
            arrivals: 0,
            active_seen: false,
            files: 0,
            moved_at: None,
            result_at: None,
            at_target_since: None,
            idle_since: None,
        }
    }
    /// The lens may leave only once every exposure is in the camera: the
    /// group's last image-arrival event, or the camera reporting the group
    /// over after it was seen active.
    fn exposed(&self, active: u64) -> bool {
        self.arrivals >= self.shots || (self.active_seen && active == 0)
    }
    fn step(
        &mut self,
        t: f64,
        events: &[(u16, u32)],
        active: u64,
        ready: u64,
        lens: u64,
    ) -> Result<Act> {
        for &(code, arg) in events {
            if code == EVENT_IMAGE_ARRIVED && self.moved_at.is_none() {
                self.arrivals += 1;
            } else if code == EVENT_FOCUS_RESULT && self.moved_at.is_some() {
                ensure!(
                    arg == 1,
                    "Camera rejected the move to the next plane: {arg}"
                );
                self.result_at.get_or_insert(t);
            }
        }
        self.active_seen |= active != 0;
        if self.moved_at.is_none() {
            ensure!(lens == self.focus, "Focus changed within pixel-shift group");
        }
        if let Some((target, _)) = self.next
            && self.moved_at.is_none()
            && self.exposed(active)
        {
            self.moved_at = Some(t);
            return Ok(Act::Move(target));
        }
        if ready & 0x8000 != 0 && ready & 0x7fff != 0 {
            ensure!(
                self.files < self.shots,
                "Unexpected extra RAW; inspect camera buffer before reconnecting"
            );
            self.idle_since = None;
            return Ok(Act::Fetch);
        }
        let settled = match self.next {
            None => true,
            Some((target, settle)) => {
                if self.moved_at.is_some() && lens == u64::from(target) {
                    let since = *self.at_target_since.get_or_insert(t);
                    match self.result_at {
                        Some(at) => t - at >= settle,
                        // No focus-result event: the readback rule of old.
                        None => t - since >= settle.max(0.2),
                    }
                } else {
                    self.at_target_since = None;
                    false
                }
            }
        };
        if self.files == self.shots && active == 0 && ready == 0 {
            let since = *self.idle_since.get_or_insert(t);
            // The pipelined order overlaps this check with the lens's settle.
            let needed = if self.next.is_some() { 0.08 } else { 0.25 };
            if t - since >= needed && settled {
                return Ok(Act::Done);
            }
        } else {
            self.idle_since = None;
        }
        Ok(Act::Wait)
    }
    fn fetched(&mut self) {
        self.files += 1;
    }
}

impl<L: Link> Camera<L> {
    fn open(link: L, ram: PathBuf) -> Result<Self> {
        let mut ptp = Ptp::new(link);
        ptp.command(0x1002, &[1], None)?;
        for phase in [1, 2] {
            ptp.command(0x9201, &[phase, 0, 0], None)?;
        }
        let mut ext = Vec::new();
        for _ in 0..30 {
            ext = ptp.command(0x9202, &[0x12c, 1], None)?;
            if !ext.is_empty() {
                break;
            }
            thread::sleep(Duration::from_millis(100));
        }
        ensure!(
            ext.len() >= 2 && u16::from_le_bytes([ext[0], ext[1]]) == 0x12c,
            "Camera did not negotiate Sony PTP 3"
        );
        ptp.command(0x9201, &[3, 0, 0], None)?;
        Ok(Self {
            ptp,
            ram,
            saved: vec![],
            frame: 0,
            group: 0,
            uncertain: false,
            configured: false,
            shots: 4,
            interval: SHORTEST_INTERVAL,
            pre_moved: None,
        })
    }
    fn set(&mut self, code: u16, n: u64, save: bool) -> Result<()> {
        let p = self.ptp.properties()?;
        let current = value(&p, code)?;
        if current == n && code != 0xe042 {
            return Ok(());
        }
        let prop = p.get(&code).context("Missing setting")?;
        valid_setting(prop, n, code == 0xd254)?;
        if save && !self.saved.iter().any(|s| s.0 == code) {
            self.saved.push((code, current));
        }
        let width = 1usize << ((prop.ty - 1) / 2);
        self.ptp.command(
            0x9205,
            &[u32::from(code), 1],
            Some(&n.to_le_bytes()[..width]),
        )?;
        if code != 0xe042 {
            let end = Instant::now() + Duration::from_secs(3);
            loop {
                let read = value(&self.ptp.properties()?, code)?;
                if took(code, n, read) {
                    break;
                }
                ensure!(
                    Instant::now() < end,
                    "Setting 0x{code:04x} did not read back: asked for {n:#x}, the camera reads {read:#x}"
                );
                thread::sleep(Duration::from_millis(40));
            }
        }
        Ok(())
    }
    fn idle(p: &Properties) -> Result<()> {
        ensure!(
            value(p, 0xd23c)? == 0 && value(p, 0xd215)? == 0,
            "Camera group or download buffer is not idle"
        );
        Ok(())
    }
    fn configure(&mut self) -> Result<Value> {
        ensure!(!self.uncertain, "Previous capture is uncertain");
        let p = self.ptp.properties()?;
        Self::idle(&p)?;
        ensure!(
            value(&p, 0xd239)? == 1,
            "Enable Pixel Shift Multi Shoot. on the camera: 4 images, shortest interval, then reconnect"
        );
        value(&p, 0xe043)?; // Require genuine current-focus readback.
        // H30: a body used by hand may be left in another drive mode, file
        // type or compression; set them (saved, so release restores them)
        // instead of failing on "Capture mode invariant ... changed".
        let mut changed = Vec::new();
        for (code, n, name) in CONNECT_SETTINGS {
            let from = value(&p, code)?;
            if from != n {
                self.set(code, n, true).with_context(|| {
                    format!(
                        "{name} (0x{code:04x}) reads {from}, and the camera did not take {n}: set it on the camera, then reconnect"
                    )
                })?;
                changed
                    .push(json!({"code":format!("0x{code:04x}"),"name":name,"from":from,"to":n}));
            }
        }
        self.set(0x500a, 1, true)?; // MF
        self.set(0xd222, 1, true)?; // Host only
        // Writes 1, 4 and 16 are accepted (MEASURED 2026-11-28, firmware
        // 2.01: 0xd23a lists [1, 4, 16] and took 16, sixteen RAWs arrived).
        self.set(0xd23a, 4, true)?;
        // Every connect starts at the shortest interval; a chosen one is
        // set again after it (the state reports the camera's own value).
        self.interval = SHORTEST_INTERVAL;
        self.set(0xd23b, self.interval, true)?;
        let p = self.ptp.properties()?;
        self.mode(&p)?;
        self.configured = true;
        Ok(json!({"ok":true,"pixel_shift_shots":4,"set":changed}))
    }
    fn set_pixel_shift(&mut self, shots: usize) -> Result<Value> {
        ensure!(self.configured && !self.uncertain, "Camera is not ready");
        ensure!(
            SHOT_COUNTS.contains(&(shots as u64)),
            "Select one, four or sixteen RAWs per plane"
        );
        Self::idle(&self.ptp.properties()?)?;
        self.set(0xd23a, shots as u64, true)?;
        if shots != 1 {
            self.set(0xd23b, self.interval, true)?;
        }
        // Keep the lossless transport's known uncompressed sensor representation.
        self.set(0xd288, 5, true)?;
        self.shots = shots;
        let p = self.ptp.properties()?;
        self.mode(&p)?;
        self.status()
    }
    /// Manual-mode ISO and shutter. Both are saved, so release restores the
    /// owner's original exposure exactly as it restores the capture mode.
    fn set_exposure(&mut self, iso: u64, shutter: u64) -> Result<Value> {
        ensure!(self.configured && !self.uncertain, "Camera is not ready");
        let p = self.ptp.properties()?;
        Self::idle(&p)?;
        ensure!(
            value(&p, 0x500e)? == 1,
            "Set the camera to M (manual exposure) before changing exposure remotely"
        );
        ensure!(
            iso & 0xff_ffff != 0xff_ffff && shutter != 0,
            "Choose a fixed ISO and a timed shutter speed"
        );
        self.set(0xd21e, iso, true)?;
        self.set(0xd20d, shutter, true)?;
        let p = self.ptp.properties()?;
        self.mode(&p)?;
        ensure!(
            value(&p, 0xd21e)? == iso && value(&p, 0xd20d)? == shutter,
            "Exposure did not read back"
        );
        self.status()
    }
    /// H24: the aperture, as the camera's FNumber value (f/5.6 is 560).
    /// MEASURED 2026-11-28 on the A7CR in M: 0x5007 took every value from
    /// f/5.6 to f/45 and back, each read back in 0.1-0.3 s. Saved, so release
    /// restores the owner's aperture. Refused while a group is in the camera;
    /// a capture run still refuses a change between its groups.
    fn set_aperture(&mut self, f_number: u64) -> Result<Value> {
        ensure!(self.configured && !self.uncertain, "Camera is not ready");
        let p = self.ptp.properties()?;
        Self::idle(&p)?;
        self.set(0x5007, f_number, true)?;
        let p = self.ptp.properties()?;
        self.mode(&p)?;
        ensure!(value(&p, 0x5007)? == f_number, "Aperture did not read back");
        self.status()
    }
    /// H26: the pixel-shift interval, one of the values the camera lists for
    /// 0xd23b (65535 is its shortest; 1, 2, 3 ... are seconds). Saved, so
    /// release restores the owner's; refused while a group is in the camera.
    /// Every later group is checked against it before its shutter.
    fn set_interval(&mut self, interval: u64) -> Result<Value> {
        ensure!(self.configured && !self.uncertain, "Camera is not ready");
        Self::idle(&self.ptp.properties()?)?;
        self.set(0xd23b, interval, true)?;
        self.interval = interval;
        let p = self.ptp.properties()?;
        self.mode(&p)?;
        self.status()
    }
    /// H31: every property the camera reports, as it reports it. Reads only.
    fn dump(&mut self) -> Result<Value> {
        let p = self.ptp.properties()?;
        let properties: Vec<Value> = p
            .iter()
            .map(|(code, v)| {
                json!({"code":format!("0x{code:04x}"),"type":v.ty,"writable":v.writable,
                    "enabled":v.enabled,"value":v.value,"form":v.form,"allowed":v.allowed})
            })
            .collect();
        Ok(json!({"ok":true,"count":properties.len(),"properties":properties}))
    }
    fn mode(&self, p: &Properties) -> Result<()> {
        if self.shots != 1 {
            ensure!(
                value(p, 0xd239)? == 1 && value(p, 0xd23b)? == self.interval,
                "Pixel-shift interval/mode changed; no shutter was sent"
            );
        }
        for (code, n) in [
            (0x500a, 1),
            (0xd222, 1),
            (0xd253, 1),
            (0xd288, 5),
            (0xd23a, self.shots as u64),
            (0x5013, 1),
        ] {
            ensure!(
                value(p, code)? == n,
                "Capture mode invariant 0x{code:04x} changed; no shutter was sent"
            );
        }
        Ok(())
    }
    fn status(&mut self) -> Result<Value> {
        let p = self.ptp.properties()?;
        let mut result = serde_json::Map::new();
        for (code, name) in [
            (0x500a, "FocusMode"),
            (0xe042, "FocusPositionSetting"),
            (0xe043, "FocusPositionCurrentValue"),
            (0x5013, "DriveMode"),
            (0xd222, "StillImageStoreDestination"),
            (0xd253, "FileType"),
            (0xd288, "RAW_FileCompressionType"),
            (0x5007, "FNumber"),
            (0xd20d, "ShutterSpeed"),
            (0xd21e, "IsoSensitivity"),
            (0x500e, "ExposureProgramMode"),
            (0x5001, "BatteryRemain"),
            (0xd221, "LiveViewStatus"),
            (0xd254, "Focus_Magnifier_Setting"),
            // H29: what the body and the lens are (census 2026-11-28:
            // "2.01"; "FE 100mm F2.8 Macro GM OSS + 2X Teleconverter").
            (0xd040, "BodyFirmware"),
            (0xd07b, "LensName"),
            (0xd239, "PixelShiftMode"),
            (0xd23a, "PixelShiftShots"),
            (0xd23b, "PixelShiftInterval"),
            (0xd23c, "PixelShiftStatus"),
            (0xd23d, "PixelShiftProgress"),
            (0xd215, "ShootingFileInfo"),
            (0xd214, "PredictedMaximumFileSize"),
        ] {
            if let Some(v) = p.get(&code).filter(|p| p.enabled != 0) {
                result.insert(name.into(), json!({"value":v.value,"writable":v.writable && v.enabled==1,"allowed":v.allowed}));
            }
        }
        // The counts the body lists for 0xd23a that the bridge sets.
        let options: Vec<u64> = p
            .get(&0xd23a)
            .map(|v| {
                v.allowed
                    .iter()
                    .filter_map(Value::as_u64)
                    .collect::<Vec<_>>()
            })
            .filter(|listed| !listed.is_empty())
            .map_or_else(
                || vec![1, 4],
                |listed| {
                    SHOT_COUNTS
                        .into_iter()
                        .filter(|n| listed.contains(n))
                        .collect()
                },
            );
        Ok(
            json!({"ok":true,"model":"ILCE-7CR","pixel_shift_shots":value(&p,0xd23a)?,"pixel_shift_options":options,"raw_max_bytes":MEMBER_LIMIT,"properties":result}),
        )
    }
    fn focus(&mut self, target: u16, settle: u32) -> Result<Value> {
        /// A readback unchanged this long, short of the target, is a lens
        /// that has stopped: over twice the readback's measured lag.
        const LENS_STOPPED: Duration = Duration::from_millis(1500);
        ensure!(
            self.configured && !self.uncertain && (100..=30000).contains(&settle),
            "Focus unavailable or invalid settling delay"
        );
        let started = Instant::now();
        let p = self.ptp.properties()?;
        Self::idle(&p)?;
        self.mode(&p)?;
        let before = value(&p, 0xe043)?;
        let settle_for = Duration::from_millis(settle.into());
        // The last group sent the lens here after its last exposure and the
        // camera reported the move's result: wait out the rest of the settle.
        if let Some((moved_to, result_at)) = self.pre_moved.take()
            && moved_to == target
            && before == u64::from(target)
        {
            let since = result_at.elapsed();
            if since < settle_for {
                thread::sleep(settle_for - since);
            }
            let p = self.ptp.properties()?;
            let actual = value(&p, 0xe043)?;
            ensure!(
                actual == u64::from(target),
                "Focus did not hold target {target} (the lens reads {actual}); no exposure"
            );
            return Ok(
                json!({"ok":true,"before":before,"requested":target,"readback":target,"completion":"moved-during-previous-group","focus_result_event":1,"settle_ms":settle,"settle_from":"focus-result-event","settled_before_ms":since.as_millis().min(u128::from(settle)),"seconds":started.elapsed().as_secs_f64(),"pixel_shift_shots":self.shots}),
            );
        }
        self.ptp.events()?;
        let moved = before != u64::from(target);
        // Target-setting readback is NOT current lens position. Always use E043.
        if moved {
            self.set(0xe042, target.into(), false)?;
        }
        let deadline = Instant::now() + Duration::from_secs(10) + settle_for;
        let mut stable = None;
        let mut result_at = None;
        // The readback and when it last changed: a lens that stays short of
        // the target is reported at once (`stopped_short`), not after the
        // deadline. MEASURED (2026-11-24): past either end of its travel the
        // lens stops at the end and the readback stays there; the readback
        // lags the lens by up to 0.67 s, and a move across the whole travel
        // takes about a second.
        let mut last = before;
        let mut changed_at = Instant::now();
        loop {
            for (code, result) in self.ptp.events()? {
                if code == EVENT_FOCUS_RESULT && moved {
                    ensure!(result == 1, "Camera rejected focus movement: {result}");
                    result_at.get_or_insert_with(Instant::now);
                }
            }
            let p = self.ptp.properties()?;
            let actual = value(&p, 0xe043)?;
            if actual != last {
                last = actual;
                changed_at = Instant::now();
            }
            if actual == u64::from(target) {
                let since = *stable.get_or_insert_with(Instant::now);
                // MEASURED (2026-11-20): the lens arrives about 0.18 s after
                // the command and the camera's focus-result event comes at
                // 0.20-0.25 s, while the position readback lags by up to
                // 0.67 s. The settle counts from the event; without one, from
                // a stable readback as before.
                let done = match result_at {
                    Some(at) => at.elapsed() >= settle_for,
                    None if !moved => true,
                    None => since.elapsed() >= settle_for.max(Duration::from_millis(200)),
                };
                if done {
                    break;
                }
            } else {
                stable = None;
                if moved && changed_at.elapsed() >= LENS_STOPPED {
                    return Ok(
                        json!({"ok":true,"before":before,"requested":target,"readback":actual,"completion":"stopped-short","stopped_short":true,"focus_result_event":result_at.map(|_|1),"settle_ms":settle,"seconds":started.elapsed().as_secs_f64(),"pixel_shift_shots":self.shots}),
                    );
                }
            }
            ensure!(
                Instant::now() < deadline,
                "Focus did not reach and hold target {target} (the lens reads {actual}); no exposure"
            );
            thread::sleep(Duration::from_millis(10));
        }
        let completion = match (result_at.is_some(), moved) {
            (true, _) => "focus-result-event-and-readback",
            (false, true) => "stable-current-readback",
            (false, false) => "already-at-target",
        };
        Ok(
            json!({"ok":true,"before":before,"requested":target,"readback":target,"completion":completion,"focus_result_event":result_at.map(|_|1),"settle_ms":settle,"settle_from":"focus-result-event","seconds":started.elapsed().as_secs_f64(),"pixel_shift_shots":self.shots}),
        )
    }
    fn preview(&mut self) -> Result<Value> {
        ensure!(
            value(&self.ptp.properties()?, 0xd221)? == 1,
            "Live preview temporarily unavailable"
        );
        if self.frame == 0 {
            self.ptp.command(0x1008, &[0xffffc002], None)?;
        }
        let data = self.ptp.command(0x1009, &[0xffffc002], None)?;
        let jpeg = live_jpeg(&data)?;
        self.frame += 1;
        Ok(
            json!({"ok":true,"frame":self.frame,"jpeg":base64::engine::general_purpose::STANDARD.encode(jpeg)}),
        )
    }
    fn button(&mut self, code: u32, down: bool) -> Result<()> {
        self.ptp.command(
            0x9207,
            &[code, 1],
            Some(&(if down { 2u16 } else { 1u16 }).to_le_bytes()),
        )?;
        Ok(())
    }
    /// One group. With `next`, the lens is sent to the next plane as soon as
    /// the group's last exposure is in the camera, and the group ends when
    /// its RAWs are fetched and that move has settled (`next.1` ms after the
    /// camera's focus result), so the next `focus` is immediate.
    fn capture(
        &mut self,
        timeout: u32,
        next: Option<(u16, u32)>,
        emit: &mut impl FnMut(Value) -> Result<()>,
    ) -> Result<Value> {
        ensure!(
            self.configured && !self.uncertain && (5..=3600).contains(&timeout),
            "Capture unavailable or invalid timeout"
        );
        ensure!(
            matches!(self.shots, 1 | 4),
            "Sixteen-shot groups cannot be stacked yet (the engine has no assembly for them); choose one or four RAWs per plane. No shutter was sent"
        );
        ensure!(
            next.is_none_or(|(_, settle)| (100..=30000).contains(&settle)),
            "Invalid settling delay for the next plane"
        );
        self.pre_moved = None;
        let p = self.ptp.properties()?;
        Self::idle(&p)?;
        self.mode(&p)?;
        ensure!(
            value(&p, 0x500e)? == 1
                && value(&p, 0xd20d)? != 0
                && value(&p, 0xd21e)? & 0xffffff != 0xffffff,
            "Use manual timed exposure and fixed ISO"
        );
        ensure!(
            fs2::available_space(&self.ram)? >= MEMBER_LIMIT * self.shots as u64 + 4 * 1024 * 1024,
            "Insufficient reserved group RAM"
        );
        let focus = value(&p, 0xe043)?;
        self.ptp.events()?;
        self.group += 1;
        let group = format!("ptp-{}-{}", std::process::id(), self.group);
        let started = Instant::now();
        let mut files = Vec::new();
        let mut progress = Vec::new();
        let mut moved = None;
        let mut state = Group::new(self.shots, focus, next);
        self.uncertain = true; // Set BEFORE any shutter transition. Never retry it.
        // MEASURED (2026-11-20): in manual focus the half press needs no pause
        // before the full press (5.42 s to the fourth RAW against 5.58 s).
        let half = self.button(0xd2c1, true);
        let release = half.and_then(|()| self.button(0xd2c2, true));
        // Balanced button-up commands are cleanup, never another exposure.
        let up2 = self.button(0xd2c2, false);
        let up1 = self.button(0xd2c1, false);
        release?;
        up2?;
        up1?;
        loop {
            let events = self.ptp.events()?;
            let p = self.ptp.properties()?;
            if moved.is_none() {
                self.mode(&p)?;
            }
            let active = value(&p, 0xd23c)?;
            let member = value(&p, 0xd23d)?;
            let ready = value(&p, 0xd215)?;
            let lens = value(&p, 0xe043)?;
            let t = started.elapsed().as_secs_f64();
            if progress.len() < 4096
                && progress.last().is_none_or(|v: &Value| {
                    v["active"] != active || v["member"] != member || v["buffer"] != ready
                })
            {
                progress.push(json!({"seconds":t,"active":active,"member":member,"buffer":ready}));
            }
            match state.step(t, &events, active, ready, lens)? {
                Act::Move(target) => {
                    self.ptp
                        .command(0x9205, &[0xe042, 1], Some(&target.to_le_bytes()))?;
                    moved = Some(t);
                }
                Act::Fetch => {
                    let (expected, name, sequence) =
                        object_info(&self.ptp.command(0x1008, &[0xffffc001], None)?)?;
                    let path = self.ram.join(format!("{group}-{:02}.ARW", files.len() + 1));
                    let mut file = OpenOptions::new()
                        .write(true)
                        .create_new(true)
                        .open(&path)?;
                    let bytes =
                        self.ptp
                            .stream(0x1009, &[0xffffc001], None, expected, &mut file)?;
                    file.flush()?;
                    drop(file);
                    ensure!(
                        bytes == expected,
                        "Incomplete RAW body retained; never replay shutter"
                    );
                    state.fetched();
                    let item = json!({"ok":true,"event":"raw-ready","destination":"host-ram","completion":"ptp-object-complete","raw_compression":"uncompressed","path":path,"bytes":bytes,"group_id":group,"member_index":files.len()+1,"members":self.shots,"camera_name":name,"camera_sequence":sequence,"focus":focus,"seconds":started.elapsed().as_secs_f64()});
                    files.push(item.clone());
                    emit(item)?;
                    continue;
                }
                Act::Done => break,
                Act::Wait => {}
            }
            ensure!(
                started.elapsed() < Duration::from_secs(timeout.into()),
                "Capture group incomplete or timed out; files retained, shutter never retried"
            );
            thread::sleep(Duration::from_millis(5));
        }
        self.uncertain = false;
        let next_focus = next.map(|(target, settle)| {
            let result = state.result_at;
            if let Some(at) = result {
                self.pre_moved = Some((target, started + Duration::from_secs_f64(at)));
            }
            json!({"requested":target,"readback":target,"settle_ms":settle,"moved_seconds":moved,
                "focus_result_seconds":result,"focus_result_event":result.map(|_|1)})
        });
        Ok(
            json!({"ok":true,"destination":"host-ram","completion":"ptp-group-complete","raw_compression":"uncompressed","pixel_shift_shots":self.shots,"group_id":group,"focus":focus,"group_idle":true,"buffer_empty":true,"files":files,"progress":progress,"image_arrivals":state.arrivals,"next_focus":next_focus,"seconds":started.elapsed().as_secs_f64()}),
        )
    }
    fn restore_settings(&mut self) -> Vec<String> {
        let mut errors = Vec::new();
        if !self.uncertain && !self.ptp.poisoned {
            for (code, n) in self.saved.clone().into_iter().rev() {
                if let Err(e) = self.set(code, n, false) {
                    errors.push(format!("0x{code:04x}: {e:#}"));
                }
            }
        } else {
            errors.push(
                "Uncertain operation: settings and focus left untouched for inspection".into(),
            );
        }
        errors
    }
    #[cfg(target_os = "linux")]
    fn power_off(&mut self) -> Result<Value> {
        ensure!(
            self.configured && !self.uncertain && !self.ptp.poisoned,
            "Recover the camera before shutdown"
        );
        Self::idle(&self.ptp.properties()?)?;
        let errors = self.restore_settings();
        ensure!(
            errors.is_empty(),
            "Keeping camera powered. Settings restoration failed: {errors:?}"
        );
        Self::idle(&self.ptp.properties()?)?;
        ensure!(
            usb::count_a7cr()? == 1,
            "Camera USB identity changed before shutdown"
        );
        // Sony PTP 3, Power Off (0xD301). A body can leave USB before its
        // response or button-up arrives. Its disappearance is independent
        // evidence; never replay the button or cut AC on a timeout alone.
        let sent = match self
            .button(0xd301, true)
            .and_then(|()| self.button(0xd301, false))
        {
            // The camera explicitly rejected the command with a valid response.
            Err(e) if !self.ptp.poisoned => {
                return Err(e).context("Sony declined standby; camera supply left on");
            }
            result => result,
        };
        let deadline = Instant::now() + Duration::from_secs(15);
        while usb::count_a7cr()? != 0 {
            if Instant::now() >= deadline {
                sent?;
                bail!("Sony standby did not release USB; camera supply left on");
            }
            thread::sleep(Duration::from_millis(100));
        }
        Ok(json!({"ok":true,"restored":true,"standby":true,"usb_absent":true}))
    }
    fn close(&mut self) -> Result<Value> {
        let errors = self.restore_settings();
        if !self.ptp.poisoned {
            self.ptp.command(0x1003, &[], None)?;
        }
        Ok(json!({"ok":true,"restored":errors.is_empty(),"warnings":errors}))
    }
}

/// The USB speed the ILCE-7CR negotiated with this host, in Mbit/s (sysfs
/// `speed`: 480 is USB 2.0, 5000 USB 3), when exactly one is attached.
/// MEASURED on the studio Pi, 2026-11-15 to 19: a camera that fell back to
/// 480 took 3.1 s to deliver each RAW against 0.4 s at 5000, and a four-shot
/// plane 16.4 s against 7.1 s; nothing reported it.
pub fn camera_usb_speed_mbps() -> Option<u32> {
    #[cfg(target_os = "linux")]
    return usb::a7cr_speed();
    #[cfg(not(target_os = "linux"))]
    None
}

/// Below this the camera's link is not USB 3 SuperSpeed.
pub const USB3_MBPS: u32 = 5000;

#[cfg(target_os = "linux")]
mod usb {
    use super::*;
    use libloading::Library;
    use std::ffi::{c_int, c_uchar, c_uint, c_void};
    type Transfer =
        unsafe extern "C" fn(*mut c_void, c_uchar, *mut u8, c_int, *mut c_int, c_uint) -> c_int;
    pub struct Usb {
        _lib: Library,
        context: *mut c_void,
        device: *mut c_void,
        bulk: Transfer,
        interrupt: Transfer,
        release: unsafe extern "C" fn(*mut c_void, c_int) -> c_int,
        close: unsafe extern "C" fn(*mut c_void),
        exit: unsafe extern "C" fn(*mut c_void),
    }
    /// The `speed` of the one attached ILCE-7CR, rounded down to Mbit/s.
    pub(crate) fn a7cr_speed() -> Option<u32> {
        let mut found = Vec::new();
        for e in std::fs::read_dir("/sys/bus/usb/devices").ok()? {
            let p = e.ok()?.path();
            let read = |name: &str| std::fs::read_to_string(p.join(name)).ok();
            if read("idVendor").as_deref().map(str::trim) == Some("054c")
                && read("idProduct").as_deref().map(str::trim) == Some("0e88")
            {
                found.push(read("speed")?.trim().parse::<f64>().ok()? as u32);
            }
        }
        (found.len() == 1).then(|| found[0])
    }

    pub(crate) fn count_a7cr() -> Result<usize> {
        fn id(path: &Path) -> std::io::Result<Option<String>> {
            match std::fs::read_to_string(path) {
                Ok(s) => Ok(Some(s.trim().to_owned())),
                Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(None),
                Err(e) => Err(e),
            }
        }
        let mut matches = 0;
        for e in std::fs::read_dir("/sys/bus/usb/devices")? {
            let p = e?.path();
            if id(&p.join("idVendor"))?.as_deref() == Some("054c")
                && id(&p.join("idProduct"))?.as_deref() == Some("0e88")
            {
                matches += 1;
            }
        }
        Ok(matches)
    }
    impl Usb {
        pub fn open() -> Result<Self> {
            let matches = count_a7cr()?;
            ensure!(
                matches == 1,
                "Connect exactly one ILCE-7CR in USB Remote Shoot; found {matches}"
            );
            // libusb public C ABI; function pointers remain valid while _lib lives.
            unsafe {
                let lib = Library::new("libusb-1.0.so.0")?;
                let init: libloading::Symbol<unsafe extern "C" fn(*mut *mut c_void) -> c_int> =
                    lib.get(b"libusb_init\0")?;
                let open: libloading::Symbol<
                    unsafe extern "C" fn(*mut c_void, u16, u16) -> *mut c_void,
                > = lib.get(b"libusb_open_device_with_vid_pid\0")?;
                let claim: libloading::Symbol<unsafe extern "C" fn(*mut c_void, c_int) -> c_int> =
                    lib.get(b"libusb_claim_interface\0")?;
                let release = *lib.get::<unsafe extern "C" fn(*mut c_void, c_int) -> c_int>(
                    b"libusb_release_interface\0",
                )?;
                let close = *lib.get::<unsafe extern "C" fn(*mut c_void)>(b"libusb_close\0")?;
                let exit = *lib.get::<unsafe extern "C" fn(*mut c_void)>(b"libusb_exit\0")?;
                let bulk = *lib.get::<Transfer>(b"libusb_bulk_transfer\0")?;
                let interrupt = *lib.get::<Transfer>(b"libusb_interrupt_transfer\0")?;
                // After a cold start sysfs can publish the Sony ID before udev
                // grants access to the device node. Retry only opening a handle,
                // before claiming an interface or issuing any PTP command.
                let deadline = Instant::now() + Duration::from_secs(6);
                let (context, device) = loop {
                    let mut context = std::ptr::null_mut();
                    ensure!(init(&mut context) == 0, "Initialize libusb failed");
                    let device = open(context, 0x054c, 0x0e88);
                    if !device.is_null() {
                        break (context, device);
                    }
                    exit(context);
                    ensure!(
                        Instant::now() < deadline,
                        "Open A7CR USB failed; check udev permissions and USB mode"
                    );
                    thread::sleep(Duration::from_millis(150));
                    ensure!(
                        count_a7cr()? == 1,
                        "A7CR USB identity changed while opening"
                    );
                };
                if claim(device, 0) != 0 {
                    close(device);
                    exit(context);
                    bail!("Camera USB interface busy; close other camera clients");
                }
                Ok(Self {
                    _lib: lib,
                    context,
                    device,
                    bulk,
                    interrupt,
                    release,
                    close,
                    exit,
                })
            }
        }
    }
    impl Link for Usb {
        fn write(&mut self, b: &[u8]) -> Result<()> {
            let mut n = 0;
            // libusb takes a mutable pointer for both directions; OUT does not modify it.
            let code = unsafe {
                (self.bulk)(
                    self.device,
                    2,
                    b.as_ptr().cast_mut(),
                    b.len().try_into()?,
                    &mut n,
                    5000,
                )
            };
            ensure!(
                code == 0 && n as usize == b.len(),
                "USB write failed: {code}, {n} bytes"
            );
            Ok(())
        }
        fn read(&mut self, b: &mut [u8]) -> Result<usize> {
            let mut n = 0;
            let code = unsafe {
                (self.bulk)(
                    self.device,
                    0x81,
                    b.as_mut_ptr(),
                    b.len().try_into()?,
                    &mut n,
                    10000,
                )
            };
            ensure!(code == 0 && n >= 0, "USB read failed: {code}, {n} bytes");
            Ok(n as usize)
        }
        fn event(&mut self) -> Result<Option<Vec<u8>>> {
            let mut b = vec![0; 64];
            let mut n = 0;
            let code =
                unsafe { (self.interrupt)(self.device, 0x83, b.as_mut_ptr(), 64, &mut n, 10) };
            interrupt_bytes(code, n, b)
        }
    }
    impl Drop for Usb {
        fn drop(&mut self) {
            unsafe {
                (self.release)(self.device, 0);
                (self.close)(self.device);
                (self.exit)(self.context);
            }
        }
    }
    pub fn check_ram(path: &Path) -> Result<PathBuf> {
        let path = path.canonicalize()?;
        ensure!(
            path == Path::new("/run/strehl-raw"),
            "Use the dedicated /run/strehl-raw mount"
        );
        let mounts = std::fs::read_to_string("/proc/mounts")?;
        ensure!(
            mounts.lines().any(|line| {
                let p: Vec<_> = line.split_whitespace().collect();
                p.len() >= 4
                    && p[1] == "/run/strehl-raw"
                    && p[2] == "tmpfs"
                    && p[3].split(',').any(|v| v == "noswap")
            }),
            "RAW mount must be tmpfs,noswap"
        );
        ensure!(
            std::fs::read_to_string("/proc/swaps")?.lines().count() == 1,
            "Disable swap for RAM-only RAW capture"
        );
        Ok(path)
    }
}

/// The bridge's own check of the RAM folder (tmpfs, no swap), run by the host
/// before it starts the bridge: a bridge that fails it exits without a word,
/// which the host would take for a camera that does not answer (camera-safe,
/// second reading of the review's fix). Linux only; elsewhere nothing.
#[cfg(target_os = "linux")]
pub(crate) fn check_host_ram(path: &Path) -> Result<()> {
    usb::check_ram(path).map(|_| ())
}
#[cfg(not(target_os = "linux"))]
pub(crate) fn check_host_ram(_path: &Path) -> Result<()> {
    Ok(())
}
#[cfg(target_os = "linux")]
pub(crate) fn a7cr_usb_count() -> Result<usize> {
    usb::count_a7cr()
}
#[cfg(not(target_os = "linux"))]
pub(crate) fn a7cr_usb_count() -> Result<usize> {
    bail!("Camera supply control requires the Linux A7CR USB host")
}

pub fn serve() -> Result<()> {
    #[cfg(target_os = "linux")]
    {
        let args: Vec<_> = std::env::args().collect();
        ensure!(
            args.len() == 3 && args[1] == "serve-host",
            "Usage: strehl-sony-ptp serve-host /run/strehl-raw"
        );
        let ram = usb::check_ram(Path::new(&args[2]))?;
        let mut camera = Camera::open(usb::Usb::open()?, ram)?;
        let mut emit = |v: Value| -> Result<()> {
            println!("{v}");
            std::io::stdout().flush()?;
            Ok(())
        };
        emit(
            json!({"ok":true,"model":"ILCE-7CR","backend":"sony-ptp3","capture_protocol":2,"live_view_protocol":1,"host_pipeline_protocol":1,"group_stream_protocol":1,"power_off_protocol":1,"exposure_protocol":1,"pipeline_protocol":1,"aperture_protocol":1,"interval_protocol":1,"dump_protocol":1,"pixel_shift_shots":4,"raw_format":"uncompressed"}),
        )?;
        for line in std::io::stdin().lock().lines() {
            let line = line?;
            let a: Vec<_> = line.split('\t').collect();
            if a[0] == "quit" {
                emit(camera.close()?)?;
                return Ok(());
            }
            if a.as_slice() == ["power-off"] {
                match camera.power_off() {
                    Ok(reply) => {
                        emit(reply)?;
                        return Ok(());
                    }
                    Err(e) => {
                        emit(json!({"ok":false,"error":format!("{e:#}")}))?;
                        continue;
                    }
                }
            }
            let result = (|| -> Result<Value> {
                match a.as_slice() {
                    ["configure"] => camera.configure(),
                    ["status"] => camera.status(),
                    ["pixel-shift", shots] => camera.set_pixel_shift(shots.parse()?),
                    ["exposure", iso, shutter] => {
                        camera.set_exposure(iso.parse()?, shutter.parse()?)
                    }
                    ["aperture", f_number] => camera.set_aperture(f_number.parse()?),
                    ["interval", value] => camera.set_interval(value.parse()?),
                    ["dump"] => camera.dump(),
                    ["preview"] => camera.preview(),
                    ["focus", target, settle] => camera.focus(target.parse()?, settle.parse()?),
                    ["capture-host", timeout] => camera.capture(timeout.parse()?, None, &mut emit),
                    ["capture-host", timeout, target, settle] => camera.capture(
                        timeout.parse()?,
                        Some((target.parse()?, settle.parse()?)),
                        &mut emit,
                    ),
                    ["magnify", ratio, x, y] => {
                        let (r, x, y): (u64, u16, u16) = (ratio.parse()?, x.parse()?, y.parse()?);
                        ensure!(
                            r <= u32::MAX.into() && x <= 639 && y <= 479,
                            "Invalid magnifier position"
                        );
                        Camera::<usb::Usb>::idle(&camera.ptp.properties()?)?;
                        camera.set(
                            0xd254,
                            (r << 32) | (u64::from(x) << 16) | u64::from(y),
                            true,
                        )?;
                        Ok(json!({"ok":true}))
                    }
                    _ => bail!("Unsupported PTP bridge command"),
                }
            })();
            emit(result.unwrap_or_else(|e| json!({"ok":false,"error":format!("{e:#}")})))?;
        }
        camera.close()?;
        Ok(())
    }
    #[cfg(not(target_os = "linux"))]
    {
        bail!("The A7CR PTP backend currently runs on Linux USB hosts")
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    struct Fake {
        incoming: Vec<u8>,
        cursor: usize,
        writes: Vec<Vec<u8>>,
    }
    impl Link for Fake {
        fn write(&mut self, b: &[u8]) -> Result<()> {
            self.writes.push(b.to_vec());
            Ok(())
        }
        fn read(&mut self, b: &mut [u8]) -> Result<usize> {
            let n = (self.incoming.len() - self.cursor).min(b.len()).min(7);
            b[..n].copy_from_slice(&self.incoming[self.cursor..self.cursor + n]);
            self.cursor += n;
            Ok(n)
        }
        fn event(&mut self) -> Result<Option<Vec<u8>>> {
            Ok(None)
        }
    }
    fn fixture(bytes: Vec<u8>) -> Ptp<Fake> {
        Ptp::new(Fake {
            incoming: bytes,
            cursor: 0,
            writes: vec![],
        })
    }
    /// A scripted four-shot group as the camera reported it on 2026-11-20
    /// (`l3-overlap`): arrivals at 1.11, 2.28, 3.39, 4.53 s; RAWs ready
    /// after each of the first three arrivals and 0.35 s after the fourth.
    fn script(
        group: &mut Group,
        move_result: u32,
        lens_after_move: u64,
    ) -> Result<Vec<(f64, Act)>> {
        let mut acts = Vec::new();
        let mut moved_at: Option<f64> = None;
        let mut fetching: Vec<f64> = Vec::new();
        let mut t = 0.0;
        while t < 8.0 {
            let mut events = Vec::new();
            for arrival in [1.11, 2.28, 3.39, 4.53] {
                if (t - arrival) >= 0.0 && (t - arrival) < 0.005 {
                    events.push((EVENT_IMAGE_ARRIVED, 0));
                    fetching.push(arrival + 0.35);
                }
            }
            if let Some(at) = moved_at
                && (t - at - 0.22f64).abs() < 0.0025
            {
                events.push((EVENT_FOCUS_RESULT, move_result));
            }
            let active = u64::from(t > 0.1 && t < 4.6);
            let ready = if fetching.iter().any(|&r| t >= r) {
                0x8001
            } else {
                0
            };
            let lens = match moved_at {
                Some(at) if t >= at + 0.3 => lens_after_move,
                _ => 100,
            };
            let act = group.step(t, &events, active, ready, lens)?;
            match act {
                Act::Fetch => {
                    let first = fetching.iter().position(|&r| t >= r).unwrap();
                    fetching.remove(first);
                    group.fetched();
                    acts.push((t, Act::Fetch));
                }
                Act::Move(target) => {
                    moved_at = Some(t);
                    acts.push((t, Act::Move(target)));
                }
                Act::Done => {
                    acts.push((t, Act::Done));
                    return Ok(acts);
                }
                Act::Wait => {}
            }
            t += 0.005;
        }
        bail!("group never finished")
    }

    #[test]
    fn the_lens_leaves_only_after_the_last_exposure_and_the_group_waits_for_its_settle() {
        let mut g = Group::new(4, 100, Some((108, 300)));
        let acts = script(&mut g, 1, 108).unwrap();
        let moves: Vec<_> = acts
            .iter()
            .filter(|a| matches!(a.1, Act::Move(_)))
            .collect();
        assert_eq!(moves.len(), 1);
        assert_eq!(moves[0].1, Act::Move(108));
        // Not before the fourth image arrived, and not later than one poll after it.
        assert!(moves[0].0 >= 4.53 && moves[0].0 < 4.54, "{acts:?}");
        // Three RAWs fetched before the move, the fourth after it.
        let fetches: Vec<f64> = acts
            .iter()
            .filter(|a| a.1 == Act::Fetch)
            .map(|a| a.0)
            .collect();
        assert_eq!(fetches.len(), 4);
        assert!(fetches[2] < moves[0].0 && fetches[3] > moves[0].0);
        // Done only once the focus result is 300 ms old (move + 0.22 + 0.3).
        let done = acts.last().unwrap();
        assert_eq!(done.1, Act::Done);
        assert!(
            done.0 >= moves[0].0 + 0.52 && done.0 < moves[0].0 + 0.6,
            "{acts:?}"
        );
    }

    #[test]
    fn without_a_next_plane_the_group_ends_as_before() {
        let mut g = Group::new(4, 100, None);
        let acts = script(&mut g, 1, 100).unwrap();
        assert!(acts.iter().all(|a| !matches!(a.1, Act::Move(_))));
        assert_eq!(acts.iter().filter(|a| a.1 == Act::Fetch).count(), 4);
        // The 250 ms idle check after the last fetch.
        let last_fetch = acts.iter().rev().find(|a| a.1 == Act::Fetch).unwrap().0;
        assert!(acts.last().unwrap().0 >= last_fetch + 0.25);
    }

    #[test]
    fn a_rejected_move_a_lens_that_never_arrives_and_a_focus_change_fail_the_group() {
        let mut g = Group::new(4, 100, Some((108, 300)));
        assert!(script(&mut g, 2, 108).is_err());
        let mut g = Group::new(4, 100, Some((108, 300)));
        assert!(script(&mut g, 1, 104).is_err());
        let mut g = Group::new(4, 100, None);
        assert!(g.step(0.5, &[], 1, 0, 101).is_err());
    }

    #[test]
    fn the_magnifier_is_taken_at_its_ratio_wherever_the_camera_keeps_the_centre() {
        let at = |r: u64, x: u64, y: u64| (r << 32) | (x << 16) | y;
        // The camera's readbacks on the rig, 2026-11-25.
        assert!(took(0xd254, at(93, 320, 240), at(93, 320, 240)));
        assert!(took(0xd254, at(93, 478, 53), at(93, 478, 59)));
        assert!(took(0xd254, at(93, 40, 240), at(93, 73, 240)));
        assert!(took(0xd254, at(0, 478, 53), at(0, 478, 59)));
        // Not yet at the ratio asked: still waiting.
        assert!(!took(0xd254, at(93, 320, 240), at(0, 320, 240)));
        assert!(!took(0xd254, at(0, 320, 240), at(93, 320, 240)));
        // Every other setting reads back exactly.
        assert!(took(0xd23a, 4, 4));
        assert!(!took(0xd23a, 4, 1));
        assert!(!took(0xd21e, at(93, 478, 53), at(93, 478, 59)));
    }

    #[test]
    fn a_fifth_raw_is_refused() {
        let mut g = Group::new(1, 100, None);
        assert_eq!(g.step(1.5, &[], 0, 0x8001, 100).unwrap(), Act::Fetch);
        g.fetched();
        assert!(g.step(1.6, &[], 0, 0x8001, 100).is_err());
    }

    #[test]
    fn interrupt_timeout_with_arrived_bytes_keeps_focus_result() {
        let mut b = header(16, 4, 0xc218, u32::MAX);
        b.extend(1u32.to_le_bytes());
        let packet = interrupt_bytes(-7, 16, b.clone()).unwrap().unwrap();
        assert_eq!(parse_events(&packet).unwrap(), vec![(0xc218, 1)]);
        let mut batch = b.clone();
        batch.extend(&b);
        assert_eq!(parse_events(&batch).unwrap().len(), 2);
        assert!(interrupt_bytes(-7, 0, vec![0; 64]).unwrap().is_none());
        assert!(interrupt_bytes(-4, 16, b.clone()).is_err());
        assert!(parse_events(&b[..15]).is_err());
    }
    #[test]
    fn fragmented_usb_and_wrong_transaction_and_size_fail_closed() {
        let mut bytes = header(16, 2, 0x1009, 0);
        bytes.extend([1, 2, 3, 4]);
        bytes.extend(header(12, 3, 0x2001, 0));
        assert_eq!(
            fixture(bytes.clone()).command(0x1009, &[], None).unwrap(),
            vec![1, 2, 3, 4]
        );
        let mut p = fixture(bytes.clone());
        assert!(p.stream(0x1009, &[], None, 3, &mut Vec::new()).is_err());
        assert!(p.poisoned);
        bytes[8] = 1;
        let mut p = fixture(bytes);
        assert!(p.command(0x1009, &[], None).is_err());
        assert!(p.poisoned);
        assert_eq!(p.link.writes.len(), 1);
        assert!(p.command(0x1009, &[], None).is_err());
        assert_eq!(p.link.writes.len(), 1);
    }
    /// A scripted body: answers property reads (0x9209) with its table,
    /// applies property writes (0x9205) a property that is writable and
    /// enabled takes, and logs every operation it was sent.
    struct Body {
        /// code -> (type, writable, enabled, value, allowed)
        props: BTreeMap<u16, (u16, bool, u8, u64, Vec<u64>)>,
        out: std::collections::VecDeque<u8>,
        pending: Option<(u16, u32, Vec<u32>)>,
        ops: Vec<u16>,
        writes: Vec<(u16, u64)>,
    }
    impl Body {
        /// Shaped on the A7CR's census of 2026-11-28 (types and current
        /// values; ISO and shutter lists shortened). NOT as the census has
        /// them: 0xd253 and 0xd288 are writable and enabled here with
        /// invented lists, so the connect path can be exercised; the census
        /// shows them enabled 2 (display only) with empty lists in the
        /// capture mode, and whether the body takes a write is for the rig.
        fn a7cr() -> Self {
            let mut props = BTreeMap::new();
            let f: Vec<u64> = vec![
                560, 630, 710, 800, 900, 1000, 1100, 1300, 1400, 1600, 1800, 2000, 2200, 2500,
                2900, 3200, 3600, 4000, 4500,
            ];
            for (code, entry) in [
                (0x5007, (4, true, 1, 560, f)),
                (0x500a, (4, true, 1, 1, vec![2, 32774, 1])),
                (0x500e, (6, true, 2, 1, vec![])),
                (0x5013, (6, true, 1, 1, vec![1, 229380, 229379, 229381])),
                (0xd20d, (6, true, 1, 393226, vec![393226, 65546])),
                (0xd215, (4, false, 1, 0, vec![])),
                (0xd21e, (6, true, 1, 100, vec![100, 200])),
                (0xd222, (4, true, 1, 1, vec![1, 17, 16])),
                (0xd239, (2, false, 1, 1, vec![])),
                (0xd23a, (4, true, 1, 4, vec![1, 4, 16])),
                (0xd23b, (4, true, 1, 65535, vec![65535, 1, 2, 3])),
                (0xd23c, (2, false, 1, 0, vec![])),
                (0xd253, (2, true, 1, 1, vec![1, 2, 3])),
                (0xd288, (2, true, 1, 5, vec![5, 6])),
                (0xe043, (4, false, 1, 32750, vec![])),
            ] {
                props.insert(code, entry);
            }
            Self {
                props,
                out: Default::default(),
                pending: None,
                ops: vec![],
                writes: vec![],
            }
        }
        fn dataset(&self) -> Vec<u8> {
            let mut d = (self.props.len() as u64).to_le_bytes().to_vec();
            for (code, (ty, writable, enabled, value, allowed)) in &self.props {
                let width = 1usize << ((ty - 1) / 2);
                d.extend(code.to_le_bytes());
                d.extend(ty.to_le_bytes());
                d.extend([u8::from(*writable), *enabled]);
                d.extend(&value.to_le_bytes()[..width]);
                d.extend(&value.to_le_bytes()[..width]);
                d.push(2);
                d.extend((allowed.len() as u16).to_le_bytes());
                for v in allowed {
                    d.extend(&v.to_le_bytes()[..width]);
                }
                d.extend(0u16.to_le_bytes());
            }
            d
        }
        fn respond(&mut self, op: u16, tx: u32, data: Option<Vec<u8>>) {
            if let Some(data) = data {
                self.out.extend(header(12 + data.len(), 2, op, tx));
                self.out.extend(data);
            }
            self.out.extend(header(12, 3, 0x2001, tx));
        }
    }
    impl Link for Body {
        fn write(&mut self, b: &[u8]) -> Result<()> {
            let mut r = Reader::new(b);
            r.number(4)?;
            let kind = r.number(2)? as u16;
            let op = r.number(2)? as u16;
            let tx = r.number(4)? as u32;
            if kind == 2 {
                let (pop, ptx, args) = self.pending.take().context("data without command")?;
                assert_eq!((pop, ptx), (op, tx));
                let code = args[0] as u16;
                let mut v = [0u8; 8];
                v[..b.len() - 12].copy_from_slice(&b[12..]);
                let n = u64::from_le_bytes(v);
                self.writes.push((code, n));
                if let Some(p) = self.props.get_mut(&code)
                    && p.1
                    && p.2 == 1
                {
                    p.3 = n;
                }
                self.respond(op, tx, None);
                return Ok(());
            }
            let mut args = Vec::new();
            while r.cursor < b.len() {
                args.push(r.number(4)? as u32);
            }
            self.ops.push(op);
            match op {
                0x9209 => {
                    let d = self.dataset();
                    self.respond(op, tx, Some(d));
                }
                0x9205 => self.pending = Some((op, tx, args)),
                _ => self.respond(op, tx, None),
            }
            Ok(())
        }
        fn read(&mut self, b: &mut [u8]) -> Result<usize> {
            let n = self.out.len().min(b.len());
            for (i, byte) in self.out.drain(..n).enumerate() {
                b[i] = byte;
            }
            Ok(n)
        }
        fn event(&mut self) -> Result<Option<Vec<u8>>> {
            Ok(None)
        }
    }
    fn body_camera(body: Body) -> Camera<Body> {
        Camera {
            ptp: Ptp::new(body),
            ram: std::env::temp_dir(),
            saved: vec![],
            frame: 0,
            group: 0,
            uncertain: false,
            configured: false,
            shots: 4,
            interval: SHORTEST_INTERVAL,
            pre_moved: None,
        }
    }

    #[test]
    fn connect_sets_drive_mode_file_type_and_compression_and_says_so() {
        // A body used by hand: continuous drive, RAW+JPEG, compressed RAW.
        let mut body = Body::a7cr();
        body.props.get_mut(&0x5013).unwrap().3 = 229380;
        body.props.get_mut(&0xd253).unwrap().3 = 3;
        body.props.get_mut(&0xd288).unwrap().3 = 6;
        let mut camera = body_camera(body);
        let reply = camera.configure().unwrap();
        let set = reply["set"].as_array().unwrap();
        assert_eq!(set.len(), 3, "{reply}");
        assert_eq!(set[0]["name"], "DriveMode");
        assert_eq!(
            (set[0]["from"].as_u64(), set[0]["to"].as_u64()),
            (Some(229380), Some(1))
        );
        assert_eq!(set[2]["code"], "0xd288");
        let b = &camera.ptp.link;
        assert_eq!(
            (b.props[&0x5013].3, b.props[&0xd253].3, b.props[&0xd288].3),
            (1, 1, 5)
        );
        // Saved, so release puts the owner's settings back.
        assert!(camera.saved.contains(&(0x5013, 229380)) && camera.saved.contains(&(0xd253, 3)));
        assert!(camera.restore_settings().is_empty());
        let b = &camera.ptp.link;
        assert_eq!(
            (b.props[&0x5013].3, b.props[&0xd253].3, b.props[&0xd288].3),
            (229380, 3, 6)
        );

        // Already right: nothing is written and nothing is reported.
        let mut camera = body_camera(Body::a7cr());
        assert_eq!(camera.configure().unwrap()["set"], json!([]));
        assert!(
            camera
                .ptp
                .link
                .writes
                .iter()
                .all(|w| w.0 != 0x5013 && w.0 != 0xd253)
        );

        // A setting the camera will not take in this mode still fails, by name.
        let mut body = Body::a7cr();
        body.props.get_mut(&0xd253).unwrap().2 = 2;
        body.props.get_mut(&0xd253).unwrap().3 = 3;
        let mut camera = body_camera(body);
        let error = format!("{:#}", camera.configure().unwrap_err());
        assert!(error.contains("FileType (0xd253) reads 3"), "{error}");
        assert!(!camera.configured);
    }

    #[test]
    fn aperture_is_set_with_readback_from_the_advertised_list_and_restored() {
        let mut camera = body_camera(Body::a7cr());
        assert!(camera.set_aperture(800).is_err(), "not configured yet");
        camera.configure().unwrap();
        let status = camera.set_aperture(1100).unwrap();
        assert_eq!(status["properties"]["FNumber"]["value"], 1100);
        assert_eq!(camera.ptp.link.props[&0x5007].3, 1100);
        // Not a value the lens lists, and no write was sent for it.
        let writes = camera.ptp.link.writes.len();
        assert!(camera.set_aperture(1200).is_err());
        assert_eq!(camera.ptp.link.writes.len(), writes);
        // Refused while a group is in the camera.
        camera.ptp.link.props.get_mut(&0xd23c).unwrap().3 = 1;
        assert!(camera.set_aperture(560).is_err());
        camera.ptp.link.props.get_mut(&0xd23c).unwrap().3 = 0;
        assert!(camera.restore_settings().is_empty());
        assert_eq!(camera.ptp.link.props[&0x5007].3, 560);
    }

    /// H26: the interval is set from the camera's list and read back, every
    /// later group is checked against it, and a connect starts at shortest.
    #[test]
    fn the_pixel_shift_interval_is_set_checked_and_reset_at_connect() {
        let mut camera = body_camera(Body::a7cr());
        assert!(camera.set_interval(1).is_err(), "not configured yet");
        camera.configure().unwrap();
        let status = camera.set_interval(1).unwrap();
        assert_eq!(status["properties"]["PixelShiftInterval"]["value"], 1);
        assert_eq!(camera.ptp.link.props[&0xd23b].3, 1);
        // The check before a shutter holds the chosen value, not shortest.
        let p = camera.ptp.properties().unwrap();
        camera.mode(&p).unwrap();
        camera.ptp.link.props.get_mut(&0xd23b).unwrap().3 = 65535;
        let p = camera.ptp.properties().unwrap();
        assert!(camera.mode(&p).is_err(), "changed behind the bridge");
        camera.ptp.link.props.get_mut(&0xd23b).unwrap().3 = 1;
        // A value the camera does not list is refused before any write.
        let writes = camera.ptp.link.writes.len();
        assert!(camera.set_interval(7).is_err());
        assert_eq!(camera.ptp.link.writes.len(), writes);
        // Switching shot counts keeps the chosen interval.
        camera.set_pixel_shift(1).unwrap();
        camera.set_pixel_shift(4).unwrap();
        assert_eq!(camera.ptp.link.props[&0xd23b].3, 1);
        // A new connect starts at the camera's shortest.
        camera.configure().unwrap();
        assert_eq!(camera.interval, SHORTEST_INTERVAL);
        assert_eq!(camera.ptp.link.props[&0xd23b].3, 65535);
    }

    #[test]
    fn sixteen_shots_are_set_and_offered_but_never_shot() {
        let mut camera = body_camera(Body::a7cr());
        camera.configure().unwrap();
        assert_eq!(
            camera.status().unwrap()["pixel_shift_options"],
            json!([1, 4, 16])
        );
        assert!(camera.set_pixel_shift(2).is_err());
        let status = camera.set_pixel_shift(16).unwrap();
        assert_eq!(status["pixel_shift_shots"], 16);
        assert_eq!(camera.shots, 16);
        let error = camera.capture(30, None, &mut |_| Ok(())).unwrap_err();
        assert!(
            error
                .to_string()
                .contains("Sixteen-shot groups cannot be stacked yet")
        );
        // No button (shutter) command reached the camera, and no doubt was left.
        assert!(!camera.ptp.link.ops.contains(&0x9207));
        assert!(!camera.uncertain);
        camera.set_pixel_shift(4).unwrap();
        // A body that lists only one and four offers only those.
        let mut body = Body::a7cr();
        body.props.get_mut(&0xd23a).unwrap().4 = vec![1, 4];
        let mut camera = body_camera(body);
        assert_eq!(
            camera.status().unwrap()["pixel_shift_options"],
            json!([1, 4])
        );
    }

    #[test]
    fn dump_lists_every_property_the_camera_reports() {
        let mut camera = body_camera(Body::a7cr());
        let dump = camera.dump().unwrap();
        let count = camera.ptp.link.props.len();
        assert_eq!(dump["count"], count);
        let list = dump["properties"].as_array().unwrap();
        assert_eq!(list.len(), count);
        let f = list.iter().find(|p| p["code"] == "0x5007").unwrap();
        assert_eq!(f["type"], 4);
        assert_eq!(
            (f["writable"].as_bool(), f["enabled"].as_u64()),
            (Some(true), Some(1))
        );
        assert_eq!(f["value"], 560);
        assert_eq!(f["allowed"].as_array().unwrap().len(), 19);
        assert!(camera.ptp.link.writes.is_empty(), "a dump only reads");
    }

    #[test]
    fn properties_and_preview_are_bounded_and_not_assumed_offset_zero() {
        let mut bytes = 1u64.to_le_bytes().to_vec();
        bytes.extend(0xd23au16.to_le_bytes());
        bytes.extend(4u16.to_le_bytes());
        bytes.extend([1, 1]);
        bytes.extend(1u16.to_le_bytes());
        bytes.extend(4u16.to_le_bytes());
        bytes.push(2);
        bytes.extend(2u16.to_le_bytes());
        bytes.extend(1u16.to_le_bytes());
        bytes.extend(4u16.to_le_bytes());
        bytes.extend(0u16.to_le_bytes());
        let p = parse_properties(&bytes).unwrap();
        assert_eq!(value(&p, 0xd23a).unwrap(), 4);
        valid_setting(&p[&0xd23a], 4, false).unwrap();
        assert!(valid_setting(&p[&0xd23a], 16, false).is_err());
        for n in 0..bytes.len() {
            assert!(parse_properties(&bytes[..n]).is_err());
        }
        bytes.push(0);
        assert!(parse_properties(&bytes).is_err());
        let mut b = vec![0; 36];
        b[..4].copy_from_slice(&32u32.to_le_bytes());
        b[4..8].copy_from_slice(&4u32.to_le_bytes());
        b[32..].copy_from_slice(&[255, 216, 255, 217]);
        assert_eq!(live_jpeg(&b).unwrap(), &[255, 216, 255, 217]);
        b[4] = 5;
        assert!(live_jpeg(&b).is_err());
        b[4] = 4;
        b[32] = 0;
        assert!(live_jpeg(&b).is_err());
    }
}
