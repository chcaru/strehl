use anyhow::{Context, Result, bail, ensure};
use base64::Engine;
use image::RgbImage;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    io::{BufRead, BufReader, Write},
    path::{Path, PathBuf},
    process::{Child, ChildStdin, Command, Stdio},
    sync::{Arc, mpsc},
    thread,
    time::{Duration, Instant},
};

/// A focus move the lens stopped short of, and stayed short of: the end of
/// its travel, or a stall. Nothing was exposed.
///
/// MEASURED (2026-11-24, A7CR and the owner's lens; see
/// `experiments/capture-fixes-2026-11-24/focus-limits.md`): the lens travels
/// 1509 to 63487, the same after a power cycle. A target past either end
/// leaves the lens at the end, the camera connected and the readback still;
/// the move used to wait out its 10 s deadline and fault the controller.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct LensStopped {
    /// Where the move began, where it was sent and where the lens stays.
    pub from: u16,
    pub target: u16,
    pub at: u16,
}
impl LensStopped {
    /// The move went towards higher focus numbers (the rail's Far side).
    pub fn towards_far(&self) -> bool {
        self.target > self.from
    }
}
impl std::fmt::Display for LensStopped {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(
            f,
            "The lens stopped at {} and went no further towards {}; no exposure",
            self.at, self.target
        )
    }
}
impl std::error::Error for LensStopped {}

pub struct Preview {
    pub frame: u64,
    pub rgb: RgbImage,
    pub jpeg: Option<Arc<Vec<u8>>>,
}

pub trait Camera: Send {
    fn identity(&self) -> Value;
    fn status(&mut self) -> Result<Value>;
    fn configure(&mut self) -> Result<()>;
    fn set_pixel_shift(&mut self, shots: usize) -> Result<()> {
        ensure!(
            shots == 1,
            "Pixel shift is not supported by this camera backend"
        );
        Ok(())
    }
    /// Manual ISO and timed shutter, as the camera's own property codes.
    fn set_exposure(&mut self, _iso: u64, _shutter: u64) -> Result<()> {
        bail!("Remote exposure control is not supported by this camera backend")
    }
    /// The aperture as the camera's FNumber value (f/5.6 is 560), H24.
    fn set_aperture(&mut self, _f_number: u64) -> Result<()> {
        bail!("Remote aperture control is not supported by this camera backend")
    }
    /// H26: the pixel-shift interval, as the camera's 0xd23b value (65535 is
    /// its shortest, otherwise seconds).
    fn set_pixel_shift_interval(&mut self, _interval: u64) -> Result<()> {
        bail!("This camera backend cannot set the pixel-shift interval")
    }
    /// Every property the camera reports, for diagnostics (H31): code, type,
    /// writable, enabled, value and allowed values. Reads only.
    fn camera_properties(&mut self) -> Result<Value> {
        bail!("This camera backend cannot list the camera's properties")
    }
    /// Fresh whole-stack storage admission, before any lens or shutter action.
    fn prepare_stack(&mut self, _frames: usize, _max_raw_bytes: u64) -> Result<()> {
        Ok(())
    }
    fn focus(&mut self, target: u16, settle_ms: u32) -> Result<Value>;
    fn capture(&mut self, timeout_s: u32) -> Result<Value>;
    fn preview(&mut self) -> Result<Preview>;
    fn magnify(&mut self, ratio_tenths: u32, x: u16, y: u16) -> Result<()>;
    fn disconnect(&mut self) -> Result<Value>;
    fn standby(&mut self) -> Result<()> {
        bail!("This camera backend does not support verified standby")
    }
    /// Camera-safe: the camera's power has been cut. Lets go of the
    /// connection so a new one cannot meet it: a bridge process is told to
    /// stop and waited for up to `wait`, then ended (with no power there is
    /// no exposure left to protect). `true` when it had to be ended.
    fn release_after_cut(&mut self, _wait: Duration) -> bool {
        false
    }
    fn sync_journal(&mut self, _directory: &Path) -> Result<()> {
        Ok(())
    }
    fn prepare_capture(&mut self) -> Result<bool> {
        Ok(true)
    }
    fn finish_transfers(&mut self) -> Result<()> {
        Ok(())
    }
    /// Continues an ended run (h-retake: retakes after the capture): its
    /// journal at `directory`, `frames` RAWs and `planes` planes recorded so
    /// far, so new files take the next names and a retake keeps its plane's
    /// number.
    fn resume_run(&mut self, directory: &Path, frames: usize, planes: usize) -> Result<()> {
        let _ = (frames, planes);
        self.sync_journal(directory)
    }
    /// Error correction: the PC checker's verdict on a captured group (its
    /// camera group id, or its frame name for a single shot). `None` while
    /// it is pending; an error when this backend or receiver cannot answer.
    fn verdict(&mut self, _group: &str) -> Result<Option<Value>> {
        bail!("This camera backend does not receive group checks")
    }
    /// The next capture repeats the plane just captured (a retake) instead
    /// of starting the next one.
    fn repeat_plane(&mut self) {}
    /// The next capture retakes plane `plane` (the number its files carry),
    /// visited again after later planes. Without a number: the plane just
    /// captured.
    fn retake_plane(&mut self, plane: Option<u64>) {
        let _ = plane;
        self.repeat_plane();
    }
    /// The plane after the next capture, and its settle: a backend that can
    /// sends the lens there as soon as that capture's last exposure is in
    /// the camera, so the following `focus` does not wait for a move. `None`
    /// keeps the lens where it is (a retake may follow, or the run ends).
    fn set_next_focus(&mut self, _next: Option<(u16, u32)>) {}
}

pub fn property(status: &Value, name: &str) -> Option<u64> {
    status.get("properties")?.get(name)?.get("value")?.as_u64()
}

/// A text property (H29: `LensName`, `BodyFirmware`), when the camera
/// reports one that is not empty.
pub fn property_text<'a>(status: &'a Value, name: &str) -> Option<&'a str> {
    status
        .get("properties")?
        .get(name)?
        .get("value")?
        .as_str()
        .map(str::trim)
        .filter(|text| !text.is_empty())
}

pub struct Native {
    child: Option<Child>,
    input: Option<ChildStdin>,
    replies: mpsc::Receiver<Result<Value>>,
    hello: Value,
    poisoned: bool,
    executable: PathBuf,
    release_reply: Option<Value>,
    host_mode: bool,
    /// Sent with the next group command when the bridge supports it.
    next_focus: Option<(u16, u32)>,
    /// What the bridge set on the camera at connect (H30), in `identity`.
    connect_settings: Value,
}

impl Native {
    /// The bridge moves the lens to the next plane during a group.
    pub fn pipelined(&self) -> bool {
        self.hello["pipeline_protocol"] == 1
    }
    pub fn set_next_focus(&mut self, next: Option<(u16, u32)>) {
        self.next_focus = next;
    }
    pub fn group_stream(&self) -> bool {
        self.hello["group_stream_protocol"] == 1
    }
    pub fn raw_format(&self) -> &'static str {
        if self.group_stream() {
            "uncompressed"
        } else {
            "lossless-l"
        }
    }
    pub fn shots_per_plane(&self) -> usize {
        match self.hello["pixel_shift_shots"].as_u64() {
            Some(n @ (4 | 16)) if self.hello["group_stream_protocol"] == 1 => n as usize,
            _ => 1,
        }
    }
    pub fn capture_files(
        &mut self,
        timeout_s: u32,
        ready: &mut dyn FnMut(Value) -> Result<()>,
    ) -> Result<Value> {
        if !self.group_stream() {
            let response = self.capture(timeout_s)?;
            ready(response.clone())?;
            return Ok(response);
        }
        ensure!(
            !self.poisoned,
            "Bridge state is uncertain; reconnect after inspection"
        );
        let next = self.next_focus.take().filter(|_| self.pipelined());
        let command = match next {
            Some((target, settle)) => format!("capture-host\t{timeout_s}\t{target}\t{settle}"),
            None => format!("capture-host\t{timeout_s}"),
        };
        let input = self.input.as_mut().context("Bridge input is closed")?;
        if let Err(error) = writeln!(input, "{command}").and_then(|_| input.flush()) {
            self.poisoned = true;
            return Err(error).context("Write group command; it was not retried");
        }
        let shots = self.shots_per_plane();
        let mut count = 0;
        let mut failure = None;
        loop {
            let reply = self.receive(u64::from(timeout_s) + 20)?;
            if reply["event"] == "raw-ready" {
                count += 1;
                // Always drain the camera's current group. If queue persistence
                // fails, completed RAM files remain and no next release is sent.
                if count > shots {
                    failure = Some(anyhow::anyhow!("Unexpected extra group member"));
                } else if let Err(error) = ready(reply) {
                    failure = Some(error);
                }
            } else {
                if let Some(error) = failure {
                    return Err(error);
                }
                ensure!(
                    count == shots
                        && reply["completion"] == "ptp-group-complete"
                        && reply["pixel_shift_shots"] == shots
                        && reply["group_idle"] == true
                        && reply["buffer_empty"] == true
                        && reply["files"].as_array().is_some_and(|a| a.len() == shots),
                    "Capture group did not complete; no shutter retry"
                );
                return Ok(reply);
            }
        }
    }
    pub fn connect(executable: &Path) -> Result<Self> {
        Self::connect_mode(executable, None)
    }
    pub fn connect_host(executable: &Path, ram_directory: &Path) -> Result<Self> {
        Self::connect_mode(executable, Some(ram_directory))
    }
    fn connect_mode(executable: &Path, ram_directory: Option<&Path>) -> Result<Self> {
        // Camera-safe (second reading of the review's fix): the bridge not
        // found or not started says nothing about the camera.
        let before =
            |e: anyhow::Error| anyhow::Error::new(crate::transfer::BeforeCamera(format!("{e:#}")));
        if !executable.is_file() {
            return Err(before(anyhow::anyhow!(
                "Sony bridge is missing: {}. Extract the complete portable ZIP.",
                executable.display()
            )));
        }
        let executable = executable
            .canonicalize()
            .context("Resolve Sony bridge path")
            .map_err(before)?;
        let mut cmd = Command::new(&executable);
        if let Some(directory) = ram_directory {
            cmd.arg("serve-host").arg(directory);
        } else {
            cmd.arg("serve");
        }
        cmd.current_dir(executable.parent().context("Bridge has no parent folder")?)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null());
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            cmd.creation_flags(0x0800_0000); // CREATE_NO_WINDOW
        }
        let mut child = cmd
            .spawn()
            .context("Launch Sony SDK bridge")
            .map_err(before)?;
        let input = child.stdin.take();
        let output = child.stdout.take().context("Bridge stdout unavailable")?;
        let (tx, replies) = mpsc::sync_channel(2);
        thread::spawn(move || {
            let mut reader = BufReader::new(output);
            loop {
                let result = read_reply(&mut reader);
                let failed = result.is_err();
                if tx.send(result).is_err() || failed {
                    break;
                }
            }
        });
        // The Worker owns this process before the first SDK reply is read.
        // A failed handshake must retain that owner until release completes.
        Ok(Self {
            child: Some(child),
            input,
            replies,
            hello: Value::Null,
            poisoned: false,
            executable: executable.to_owned(),
            release_reply: None,
            host_mode: ram_directory.is_some(),
            next_focus: None,
            connect_settings: Value::Null,
        })
    }
    fn receive(&mut self, timeout_s: u64) -> Result<Value> {
        let reply = match self.replies.recv_timeout(Duration::from_secs(timeout_s)) {
            Ok(Ok(value)) => value,
            Ok(Err(error)) => {
                self.poisoned = true;
                return Err(error);
            }
            Err(error) => {
                self.poisoned = true;
                bail!(
                    "Camera bridge did not reply ({error}). No command was retried; inspect the camera before reconnecting."
                );
            }
        };
        ensure!(
            reply["ok"].as_bool() == Some(true),
            "{}",
            reply["error"]
                .as_str()
                .unwrap_or("Camera returned an invalid response")
        );
        Ok(reply)
    }
    fn call(&mut self, command: &str, timeout_s: u64) -> Result<Value> {
        ensure!(
            !self.poisoned,
            "Bridge state is uncertain; reconnect after inspecting the camera"
        );
        let input = self.input.as_mut().context("Bridge input is closed")?;
        if let Err(error) = writeln!(input, "{command}").and_then(|_| input.flush()) {
            self.poisoned = true;
            return Err(error).context("Write camera command; it was not retried");
        }
        self.receive(timeout_s)
    }
    fn set(&mut self, name: &str, value: u64) -> Result<()> {
        self.call(&format!("set\t{name}\t{value}"), 15)
            .with_context(|| format!("Configure {name}"))?;
        Ok(())
    }
}

pub fn read_reply(reader: &mut impl BufRead) -> Result<Value> {
    const MAX: u64 = 24 * 1024 * 1024;
    let mut line = Vec::new();
    std::io::Read::take(reader, MAX + 1).read_until(b'\n', &mut line)?;
    ensure!(
        !line.is_empty(),
        "Sony bridge exited; inspect USB connection and the Sony USB driver"
    );
    ensure!(
        line.len() as u64 <= MAX && line.last() == Some(&b'\n'),
        "Oversized or incomplete camera reply"
    );
    serde_json::from_slice(&line).context("Invalid camera reply JSON")
}

impl Camera for Native {
    fn identity(&self) -> Value {
        json!({"backend":if self.group_stream() {"sony-ptp3"}else{"sony-sdk-2.02"}, "hello":self.hello, "bridge_name":self.executable.file_name(),
            "bridge_sha256":std::fs::read(&self.executable).ok().map(|bytes|Sha256::digest(bytes).iter().map(|b|format!("{b:02x}")).collect::<String>()),
            "pixel_shift_supported_by_this_backend":self.group_stream(),
            "pixel_shift_shots":self.shots_per_plane(),
            "connect_settings":self.connect_settings})
    }
    fn status(&mut self) -> Result<Value> {
        let status = self.call("status", 20)?;
        if self.group_stream() {
            let shots = status["pixel_shift_shots"]
                .as_u64()
                .context("Missing pixel-shift count")?;
            ensure!(
                matches!(shots, 1 | 4 | 16),
                "Unsupported pixel-shift count; select one, four or sixteen"
            );
            self.hello["pixel_shift_shots"] = json!(shots);
        }
        Ok(status)
    }
    fn configure(&mut self) -> Result<()> {
        if self.hello.is_null() {
            self.hello = self.receive(35)?;
        }
        ensure!(
            self.hello["capture_protocol"] == 2 && self.hello["live_view_protocol"] == 1,
            crate::transfer::BeforeCamera(
                "This bridge predates the live-view capture app. Extract the entire new ZIP."
                    .into()
            )
        );
        ensure!(
            !self.host_mode || self.hello["host_pipeline_protocol"] == 1,
            crate::transfer::BeforeCamera(
                "This Sony bridge does not support the bounded RAW queue. Install the matching Pi bridge and controller together.".into()
            )
        );
        if self.group_stream() {
            ensure!(
                self.host_mode,
                "A7CR PTP capture requires the RAM-to-PC receiver"
            );
            let reply = self.call("configure", 20)?;
            self.connect_settings = reply["set"].clone();
            return Ok(());
        }
        // A connected callback can precede the SDK's property cache becoming
        // readable. Wait using read-only queries before any setting writes.
        let deadline = Instant::now() + Duration::from_secs(5);
        loop {
            let status = self.status()?;
            let required = [
                "StillImageStoreDestination",
                "DriveMode",
                "FocusMode",
                "FileType",
            ];
            let missing: Vec<_> = required
                .into_iter()
                .filter(|name| property(&status, name).is_none())
                .collect();
            if missing.is_empty() {
                break;
            }
            ensure!(
                Instant::now() < deadline,
                "Camera settings did not become readable: {}",
                missing.join(", ")
            );
            thread::sleep(Duration::from_millis(100));
        }
        // Host mode is explicit and requires the Linux bridge's checked tmpfs path.
        self.set(
            "StillImageStoreDestination",
            if self.host_mode { 1 } else { 2 },
        )?;
        self.set("DriveMode", 1)?;
        self.set("FocusMode", 1)?;
        self.set("FileType", 2)?;
        if self.host_mode {
            self.set("RAW_FileCompressionType", 5)?;
        }
        self.call("liveview\t1", 15)?;
        // Optional quality setting is capability-gated; absence does not block MF.
        let status = self.status()?;
        if status["properties"]["LiveView_Image_Quality"]["writable"] == true
            && status["properties"]["LiveView_Image_Quality"]["allowed"]
                .as_array()
                .is_some_and(|a| a.contains(&json!(1)))
        {
            self.set("LiveView_Image_Quality", 1)?;
        }
        ensure!(
            property(&status, "FocusPositionCurrentValue").is_some(),
            "Camera does not expose absolute focus; check the electronic lens and MF mode"
        );
        Ok(())
    }
    fn set_pixel_shift(&mut self, shots: usize) -> Result<()> {
        ensure!(
            self.group_stream() && matches!(shots, 1 | 4 | 16),
            "Pixel-shift selection unavailable"
        );
        let status = self.call(&format!("pixel-shift\t{shots}"), 20)?;
        ensure!(
            status["pixel_shift_shots"] == shots,
            "Capture mode did not read back"
        );
        self.hello["pixel_shift_shots"] = json!(shots);
        Ok(())
    }
    fn set_exposure(&mut self, iso: u64, shutter: u64) -> Result<()> {
        ensure!(
            self.group_stream() && self.hello["exposure_protocol"] == 1,
            "This Pi bridge predates remote exposure control; install the matching bridge"
        );
        let status = self.call(&format!("exposure	{iso}	{shutter}"), 20)?;
        ensure!(
            property(&status, "IsoSensitivity") == Some(iso)
                && property(&status, "ShutterSpeed") == Some(shutter),
            "Exposure did not read back"
        );
        Ok(())
    }
    fn set_aperture(&mut self, f_number: u64) -> Result<()> {
        ensure!(
            self.group_stream() && self.hello["aperture_protocol"] == 1,
            "This Pi bridge predates remote aperture control; install the matching bridge"
        );
        let status = self.call(&format!("aperture\t{f_number}"), 20)?;
        ensure!(
            property(&status, "FNumber") == Some(f_number),
            "Aperture did not read back"
        );
        Ok(())
    }
    fn set_pixel_shift_interval(&mut self, interval: u64) -> Result<()> {
        ensure!(
            self.group_stream() && self.hello["interval_protocol"] == 1,
            "This Pi bridge predates the pixel-shift interval; install the matching bridge"
        );
        let status = self.call(&format!("interval\t{interval}"), 20)?;
        ensure!(
            property(&status, "PixelShiftInterval") == Some(interval),
            "The pixel-shift interval did not read back"
        );
        Ok(())
    }
    fn camera_properties(&mut self) -> Result<Value> {
        ensure!(
            self.hello["dump_protocol"] == 1,
            "This Pi bridge predates the camera property list; install the matching bridge"
        );
        let mut reply = self.call("dump", 20)?;
        if let Some(map) = reply.as_object_mut() {
            map.remove("ok");
        }
        Ok(reply)
    }
    fn focus(&mut self, target: u16, settle_ms: u32) -> Result<Value> {
        let value = self.call(
            &format!("focus\t{target}\t{settle_ms}"),
            15 + u64::from(settle_ms).div_ceil(1000),
        )?;
        if value["stopped_short"] == true {
            let read = |k: &str| value[k].as_u64().and_then(|v| u16::try_from(v).ok());
            return Err(LensStopped {
                from: read("before").unwrap_or(target),
                target,
                at: read("readback").context("A stopped focus move without its readback")?,
            }
            .into());
        }
        ensure!(
            value["readback"].as_u64() == Some(u64::from(target)),
            "Focus did not read back the requested position; capture stopped"
        );
        Ok(value)
    }
    fn capture(&mut self, timeout_s: u32) -> Result<Value> {
        self.call(
            &if self.host_mode {
                format!("capture-host\t{timeout_s}")
            } else {
                format!("capture\t1\t{timeout_s}")
            },
            u64::from(timeout_s) + 20,
        )
    }
    fn preview(&mut self) -> Result<Preview> {
        let response = self.call("preview", 15)?;
        decode_preview(&response)
    }
    fn magnify(&mut self, ratio_tenths: u32, x: u16, y: u16) -> Result<()> {
        self.call(&format!("magnify\t{ratio_tenths}\t{x}\t{y}"), 15)?;
        Ok(())
    }
    fn disconnect(&mut self) -> Result<Value> {
        if self.input.is_some() {
            // Closing stdin also releases a poisoned protocol after its current
            // operation finishes. Never kill a bridge during an uncertain shot.
            let result = self.call("quit", 50);
            self.input.take();
            self.release_reply = Some(match result {
                Ok(reply) => reply,
                Err(error) => json!({"restored":false,"reason":format!("{error:#}")}),
            });
        }
        if let Some(child) = self.child.as_mut() {
            let end = Instant::now() + Duration::from_secs(5);
            while child.try_wait()?.is_none() {
                ensure!(
                    Instant::now() < end,
                    "Camera bridge is still finishing its previous operation. Wait for the camera/card to become idle, then retry reconnect. No replacement connection was opened."
                );
                thread::sleep(Duration::from_millis(50));
            }
            self.child.take();
        }
        Ok(self.release_reply.clone().unwrap_or_else(
            || json!({"restored":false,"reason":"Connection was already released"}),
        ))
    }
    fn standby(&mut self) -> Result<()> {
        ensure!(
            self.hello["power_off_protocol"] == 1,
            "The connected camera bridge cannot confirm standby"
        );
        let reply = self.call("power-off", 55)?;
        ensure!(
            reply["standby"] == true && reply["usb_absent"] == true && reply["restored"] == true,
            "Camera standby was not confirmed; supply left on"
        );
        self.input.take();
        self.release_reply = Some(reply);
        self.disconnect()?;
        Ok(())
    }
    fn release_after_cut(&mut self, wait: Duration) -> bool {
        // EOF first: a bridge whose camera lost power fails its USB calls and
        // leaves by itself.
        self.input.take();
        self.poisoned = true;
        let Some(mut child) = self.child.take() else {
            return false;
        };
        let end = Instant::now() + wait;
        while matches!(child.try_wait(), Ok(None)) && Instant::now() < end {
            thread::sleep(Duration::from_millis(50));
        }
        let ended = matches!(child.try_wait(), Ok(None));
        if ended {
            let _ = child.kill();
        }
        let _ = child.wait();
        ended
    }
}

fn decode_preview(response: &Value) -> Result<Preview> {
    let jpeg = base64::engine::general_purpose::STANDARD
        .decode(response["jpeg"].as_str().context("Missing preview")?)?;
    let mut decoder =
        image::ImageReader::with_format(std::io::Cursor::new(&jpeg), image::ImageFormat::Jpeg);
    let mut limits = image::Limits::default();
    limits.max_image_width = Some(8192);
    limits.max_image_height = Some(8192);
    limits.max_alloc = Some(128 * 1024 * 1024);
    decoder.limits(limits);
    let rgb = decoder.decode().context("Decode live-view JPEG")?.to_rgb8();
    Ok(Preview {
        frame: response["frame"]
            .as_u64()
            .context("Missing preview frame number")?,
        rgb,
        jpeg: Some(Arc::new(jpeg)),
    })
}
impl Drop for Native {
    fn drop(&mut self) {
        self.input.take(); // EOF: finish an in-flight operation, then release safely.
        if let Some(mut child) = self.child.take() {
            // No forced termination during an uncertain exposure. This owned
            // reaper does not issue camera commands or hold the UI thread.
            thread::spawn(move || {
                let _ = child.wait();
            });
        }
    }
}

/// The simulator's apertures: the A7CR's list with the owner's lens and 2x
/// teleconverter (census, 2026-11-28), f/5.6 to f/45.
const DEMO_F_NUMBERS: [u64; 19] = [
    560, 630, 710, 800, 900, 1000, 1100, 1300, 1400, 1600, 1800, 2000, 2200, 2500, 2900, 3200,
    3600, 4000, 4500,
];

/// The simulator's pixel-shift intervals: the A7CR's list (census,
/// 2026-11-28), shortest first.
const DEMO_INTERVALS: [u64; 9] = [65535, 1, 2, 3, 4, 5, 10, 15, 30];

/// Explicit simulator; never selected as a fallback for a failed camera.
pub struct Demo {
    pub shots: usize,
    pub iso: u64,
    pub shutter: u64,
    pub f_number: u64,
    /// The pixel-shift interval (0xd23b): 65535 is the camera's shortest.
    pub interval: u64,
    /// The lens the simulated camera reports (H29).
    pub lens: String,
    pub position: u16,
    pub frame: u64,
    pub remaining: u64,
    pub delay_ms: u64,
    pub fail_capture: bool,
    pub fail_preview: bool,
    pub fail_focus_after: Option<u32>,
    pub focus_calls: u32,
    /// The simulated lens's travel: a target outside stops at the end.
    pub travel: (u16, u16),
    /// Targets the simulated lens stalls a unit short of, once each.
    pub stalls: Vec<u16>,
}
impl Default for Demo {
    fn default() -> Self {
        Self {
            shots: 1,
            iso: 100,
            shutter: (1 << 16) | 5,
            f_number: 560,
            interval: 65535,
            lens: "Simulated macro lens".into(),
            position: 60627,
            frame: 0,
            remaining: 9000,
            delay_ms: 120,
            fail_capture: false,
            fail_preview: false,
            fail_focus_after: None,
            focus_calls: 0,
            travel: (0, u16::MAX),
            stalls: Vec::new(),
        }
    }
}
impl Camera for Demo {
    fn identity(&self) -> Value {
        json!({"backend":"simulator", "camera":"DEMO · no camera connected"})
    }
    fn status(&mut self) -> Result<Value> {
        let mut props = serde_json::Map::new();
        for (name, value) in [
            ("FocusPositionCurrentValue", u64::from(self.position)),
            ("MediaSLOT1_RemainingNumber", self.remaining),
            ("BatteryRemain", 87),
            ("USBPowerSupply", 2),
            ("StillImageStoreDestination", 2),
            ("IsoSensitivity", self.iso),
            ("FocusMode", 1),
            ("ExposureProgramMode", 1),
            ("ShutterSpeed", self.shutter),
        ] {
            props.insert(
                name.into(),
                json!({"value":value,"readable":true,"writable":false}),
            );
        }
        props.insert("IsoSensitivity".into(), json!({"value":self.iso,"readable":true,"writable":true,"allowed":[100,200,400,800,1600]}));
        props.insert("ShutterSpeed".into(), json!({"value":self.shutter,"readable":true,"writable":true,"allowed":[393226,65546,65541]}));
        props.insert(
            "FNumber".into(),
            json!({"value":self.f_number,"readable":true,"writable":true,"allowed":DEMO_F_NUMBERS}),
        );
        props.insert(
            "LensName".into(),
            json!({"value":self.lens,"readable":true,"writable":false}),
        );
        props.insert(
            "BodyFirmware".into(),
            json!({"value":"0.00","readable":true,"writable":false}),
        );
        props.insert(
            "PixelShiftInterval".into(),
            json!({"value":self.interval,"readable":true,"writable":true,"allowed":DEMO_INTERVALS}),
        );
        Ok(
            json!({"model":"Simulator","properties":props,"pixel_shift_shots":self.shots,"pixel_shift_options":[1,4,16]}),
        )
    }
    fn configure(&mut self) -> Result<()> {
        Ok(())
    }
    fn set_pixel_shift(&mut self, shots: usize) -> Result<()> {
        ensure!(matches!(shots, 1 | 4 | 16), "Unsupported simulated mode");
        self.shots = shots;
        Ok(())
    }
    fn set_aperture(&mut self, f_number: u64) -> Result<()> {
        ensure!(
            DEMO_F_NUMBERS.contains(&f_number),
            "Unsupported simulated aperture"
        );
        self.f_number = f_number;
        Ok(())
    }
    fn set_pixel_shift_interval(&mut self, interval: u64) -> Result<()> {
        ensure!(
            DEMO_INTERVALS.contains(&interval),
            "Unsupported simulated interval"
        );
        self.interval = interval;
        Ok(())
    }
    fn camera_properties(&mut self) -> Result<Value> {
        let status = self.status()?;
        let properties: Vec<Value> = status["properties"]
            .as_object()
            .into_iter()
            .flatten()
            .map(|(name, p)| {
                json!({"name":name,"writable":p["writable"],"value":p["value"],
                    "allowed":p.get("allowed").cloned().unwrap_or(json!([]))})
            })
            .collect();
        Ok(json!({"simulated":true,"count":properties.len(),"properties":properties}))
    }
    fn set_exposure(&mut self, iso: u64, shutter: u64) -> Result<()> {
        ensure!(
            [100, 200, 400, 800, 1600].contains(&iso) && [393226, 65546, 65541].contains(&shutter),
            "Unsupported simulated exposure"
        );
        self.iso = iso;
        self.shutter = shutter;
        Ok(())
    }
    fn focus(&mut self, target: u16, _settle_ms: u32) -> Result<Value> {
        ensure!(
            !self.fail_focus_after.is_some_and(|n| self.focus_calls >= n),
            "Simulated failure to get focus information"
        );
        self.focus_calls += 1;
        thread::sleep(Duration::from_millis(self.delay_ms.min(60)));
        let before = self.position;
        let mut at = target.clamp(self.travel.0, self.travel.1);
        if let Some(i) = self.stalls.iter().position(|&t| t == target) {
            self.stalls.remove(i);
            at = if target > before {
                target - 1
            } else {
                target + 1
            };
        }
        self.position = at;
        if at != target {
            return Err(LensStopped {
                from: before,
                target,
                at,
            }
            .into());
        }
        Ok(json!({"requested":target,"before":before,"readback":target,"completion":"simulated"}))
    }
    fn capture(&mut self, _timeout_s: u32) -> Result<Value> {
        ensure!(
            matches!(self.shots, 1 | 4),
            "Sixteen-shot groups cannot be stacked yet; no simulated shutter was sent"
        );
        thread::sleep(Duration::from_millis(self.delay_ms));
        ensure!(
            !self.fail_capture,
            "Simulated acknowledgement loss after release"
        );
        ensure!(self.remaining >= self.shots as u64, "Simulated card full");
        self.remaining -= self.shots as u64;
        Ok(
            json!({"captured_events":1,"pixel_shift_shots":self.shots,"destination":"memory-card","completion":"camera-events-and-card-idle","simulated":true,"card_state":"not-writing","bracket_idle":true,"files":[],"file_verification":"not-performed"}),
        )
    }
    fn preview(&mut self) -> Result<Preview> {
        ensure!(!self.fail_preview, "Simulated invalid live-view JPEG");
        self.frame += 1;
        Ok(Preview {
            frame: self.frame,
            rgb: demo_image(self.position, 960, 640),
            jpeg: None,
        })
    }
    fn magnify(&mut self, _: u32, _: u16, _: u16) -> Result<()> {
        Ok(())
    }
    fn disconnect(&mut self) -> Result<Value> {
        Ok(json!({"restored":true,"simulated":true}))
    }
}

pub fn demo_image(focus: u16, width: u32, height: u32) -> RgbImage {
    RgbImage::from_fn(width, height, |x, y| {
        let u = x as f32 / width as f32;
        let v = y as f32 / height as f32;
        let dx = (u - 0.5) * 2.0;
        let dy = (v - 0.5) * 2.0;
        if (dx * 1.18).powi(2) + (dy * 1.34).powi(2) > 1.0 {
            return image::Rgb([18, 23, 30]);
        }
        let depth = 60580.0 + u * 100.0 + v * 35.0;
        let amplitude = ((-((f32::from(focus) - depth) / 23.0).powi(2)) * 0.5).exp();
        let pattern =
            (u * 500.0).sin() * (v * 470.0).cos() * 0.5 + (u * 177.0 + v * 245.0).sin() * 0.5;
        let light = 0.62 + 0.27 * amplitude * pattern + 0.08 * (u * 20.0).cos();
        image::Rgb([
            (light * 168.0) as u8,
            (light * 180.0) as u8,
            (light * 130.0) as u8,
        ])
    })
}

/// A simulated four-shot camera storing to the PC (tests): planes numbered
/// as `PcCamera` numbers them (a retake keeps its plane's number; a resumed
/// run continues its names), and a scripted checker.
#[cfg(test)]
pub(crate) mod sim {
    use super::*;
    use std::sync::{
        Mutex,
        atomic::{AtomicU8, Ordering},
    };

    /// How the checker judges one try.
    #[derive(Clone, Copy, Debug)]
    pub(crate) enum Fail {
        /// Fails and asks for a retake ("witness tiles disagree locally").
        Retake,
        /// Fails and does not ask (the shift-pattern rule).
        Kept,
    }

    pub(crate) struct PcSim {
        pub demo: Demo,
        /// `(plane, try)` -> how it fails; every other try passes.
        pub fail: Vec<((u64, usize), Fail)>,
        /// Each group taken: its plane and identity, in order.
        pub groups: Vec<(u64, String)>,
        pub focuses: Vec<u16>,
        pub asked: Vec<String>,
        planes: usize,
        ordinal: usize,
        retake: Option<u64>,
        repeat: bool,
        /// At its n-th capture (from 1): queue these manual retakes into the
        /// shared state, as a desktop's request would.
        pub inject: Vec<(usize, Vec<u64>, Arc<Mutex<crate::worker::Snapshot>>)>,
        /// At its n-th capture: request Stop.
        pub stop_at: Option<(usize, Arc<AtomicU8>)>,
        /// Each verdict is pending for this many asks first.
        pub late: usize,
        /// At its n-th capture, during the exposure: run this (C8 tests: a
        /// hold released while a group is taken).
        #[allow(clippy::type_complexity)]
        pub during: Vec<(usize, Box<dyn FnMut() + Send>)>,
        /// A checker on a busy PC (lane capture-fixes); `None`: `late`.
        pub checker: Option<SlowChecker>,
        /// Session-hold round 2: saving the RAWs on the PC fails at the end
        /// (a fault after the stack's end).
        pub finish_fails: bool,
    }

    /// A checker on a busy PC (lane capture-fixes): it checks every group
    /// (base and highlight) one at a time, in the order they were taken,
    /// each from when its RAWs are on the PC (`durable` after the group),
    /// taking `took[i % took.len()]`; a verdict reaches the receiver `relay`
    /// after its check ends. `dies_after`: it checks that many groups, then
    /// no more. The camera takes group `i` at `at[i]` from the first (the
    /// last gap repeats past the list). Times in units of `unit`.
    pub(crate) struct SlowChecker {
        pub unit: Duration,
        pub at: Vec<f64>,
        pub durable: f64,
        pub took: Vec<f64>,
        pub relay: f64,
        pub dies_after: Option<usize>,
        /// When each group was taken.
        pub taken: Vec<Instant>,
        /// The checker takes base groups first (`strehl follow` since the
        /// root's ruling of 2026-12-11): whenever it is free, every base
        /// group whose RAWs are on the PC, else the oldest other one.
        /// `base[i]`: group `i` is a base group (the list repeats). `None`:
        /// in the order taken.
        pub base_first: Option<Vec<bool>>,
    }

    impl SlowChecker {
        fn units(&self, n: f64) -> Duration {
            self.unit.mul_f64(n.max(0.0))
        }
        /// When group `n` (from 0) is due to be taken, from the first.
        fn due(&self, n: usize) -> f64 {
            match self.at.get(n) {
                Some(&t) => t,
                None => {
                    let len = self.at.len();
                    let gap = if len >= 2 {
                        self.at[len - 1] - self.at[len - 2]
                    } else {
                        1.0
                    };
                    self.at.last().copied().unwrap_or(0.0) + gap * (n + 1 - len) as f64
                }
            }
        }
        /// Waits until group `n` is due, then records it taken.
        fn take(&mut self, n: usize) {
            if let Some(first) = self.taken.first().copied() {
                let due = first + self.units(self.due(n));
                let now = Instant::now();
                if due > now {
                    std::thread::sleep(due - now);
                }
            }
            self.taken.push(Instant::now());
        }
        /// When group `index`'s verdict reaches the receiver; `None` if
        /// the checker never checks it.
        pub fn ready(&self, index: usize) -> Option<Instant> {
            if let Some(base) = &self.base_first {
                return self.ready_base_first(index, base);
            }
            if self.dies_after.is_some_and(|k| index >= k) {
                return None;
            }
            let mut end: Option<Instant> = None;
            for (j, taken) in self.taken.iter().enumerate().take(index + 1) {
                let durable = *taken + self.units(self.durable);
                let start = end.map_or(durable, |e| e.max(durable));
                end = Some(start + self.units(self.took[j % self.took.len()]));
            }
            end.map(|e| e + self.units(self.relay))
        }
        /// [`SlowChecker::ready`] with base groups first, the checker's
        /// passes replayed over the groups taken so far (a group taken later
        /// has its RAWs on the PC later, so it cannot change a check that
        /// ended before now). `dies_after`: that many checks, then none.
        fn ready_base_first(&self, index: usize, base: &[bool]) -> Option<Instant> {
            let first = *self.taken.first()?;
            let unit = self.unit.as_secs_f64();
            let durable: Vec<f64> = self
                .taken
                .iter()
                .map(|t| t.duration_since(first).as_secs_f64() / unit + self.durable)
                .collect();
            let is_base = |i: usize| base[i % base.len()];
            let mut done = vec![None::<f64>; durable.len()];
            let (mut t, mut checks) = (0.0f64, 0usize);
            while done[index].is_none() {
                let fresh: Vec<usize> = (0..durable.len())
                    .filter(|&i| done[i].is_none() && durable[i] <= t)
                    .collect();
                if fresh.is_empty() {
                    t = (0..durable.len())
                        .filter(|&i| done[i].is_none())
                        .map(|i| durable[i])
                        .fold(f64::INFINITY, f64::min);
                    continue;
                }
                let bases: Vec<usize> = fresh.iter().copied().filter(|&i| is_base(i)).collect();
                let pass = if bases.is_empty() {
                    vec![fresh[0]]
                } else {
                    bases
                };
                for i in pass {
                    if self.dies_after.is_some_and(|k| checks >= k) {
                        return None;
                    }
                    t += self.took[i % self.took.len()];
                    done[i] = Some(t);
                    checks += 1;
                }
            }
            done[index].map(|d| first + self.units(d + self.relay))
        }
    }

    impl PcSim {
        pub fn new(fail: Vec<((u64, usize), Fail)>) -> Self {
            Self {
                demo: Demo {
                    shots: 4,
                    delay_ms: 2,
                    ..Demo::default()
                },
                fail,
                groups: Vec::new(),
                focuses: Vec::new(),
                asked: Vec::new(),
                planes: 0,
                ordinal: 0,
                retake: None,
                repeat: false,
                inject: Vec::new(),
                stop_at: None,
                late: 0,
                during: Vec::new(),
                checker: None,
                finish_fails: false,
            }
        }
        /// The tries of `plane` taken, in order.
        pub fn tries(&self, plane: u64) -> usize {
            self.groups.iter().filter(|(p, _)| *p == plane).count()
        }
    }

    impl Camera for PcSim {
        fn identity(&self) -> Value {
            self.demo.identity()
        }
        fn status(&mut self) -> Result<Value> {
            let mut s = self.demo.status()?;
            s["capture_destination"] = json!("host-pc");
            s["raw_max_bytes"] = json!(crate::ptp::MEMBER_LIMIT);
            Ok(s)
        }
        fn configure(&mut self) -> Result<()> {
            Ok(())
        }
        fn set_pixel_shift(&mut self, shots: usize) -> Result<()> {
            self.demo.set_pixel_shift(shots)
        }
        fn set_exposure(&mut self, iso: u64, shutter: u64) -> Result<()> {
            self.demo.set_exposure(iso, shutter)
        }
        fn focus(&mut self, target: u16, settle_ms: u32) -> Result<Value> {
            self.focuses.push(target);
            self.demo.focus(target, settle_ms)
        }
        fn capture(&mut self, _: u32) -> Result<Value> {
            let n = self.groups.len();
            if let Some(checker) = &mut self.checker {
                checker.take(n);
            }
            let plane = match self
                .retake
                .take()
                .filter(|p| (1..=self.planes as u64).contains(p))
            {
                Some(p) => {
                    self.repeat = false;
                    p
                }
                None => {
                    if !std::mem::take(&mut self.repeat) || self.planes == 0 {
                        self.planes += 1;
                    }
                    self.planes as u64
                }
            };
            let group = format!("ptp-sim-{}", self.groups.len() + 1);
            let files: Vec<_> = (1..=4)
                .map(|k| json!({"name":format!("frame-{:06}.ARW",self.ordinal+k),"bytes":122_968_064,
                    "sha256":"a".repeat(64),"durable":false,"plane":plane,"group_id":group,"member_index":k,"members":4}))
                .collect();
            self.ordinal += 4;
            self.groups.push((plane, group));
            let n = self.groups.len();
            for (at, during) in &mut self.during {
                if *at == n {
                    during();
                }
            }
            for (at, planes, shared) in &self.inject {
                if *at == n {
                    let mut v = shared.lock().unwrap();
                    v.retake_queue.extend(planes.iter().copied());
                }
            }
            if let Some((at, control)) = &self.stop_at
                && *at == n
            {
                control.store(crate::worker::STOP, Ordering::SeqCst);
            }
            Ok(
                json!({"destination":"host-pc-queue","completion":"ram-queued-sha256","file_verification":"ram-sha256",
                "raw_compression":"uncompressed","pixel_shift_shots":4,"group_complete":true,"files":files,
                "camera_reply":{"completion":"ptp-group-complete","group_idle":true,"buffer_empty":true}}),
            )
        }
        fn preview(&mut self) -> Result<Preview> {
            self.demo.preview()
        }
        fn magnify(&mut self, _: u32, _: u16, _: u16) -> Result<()> {
            Ok(())
        }
        fn disconnect(&mut self) -> Result<Value> {
            self.demo.disconnect()
        }
        fn resume_run(&mut self, _: &Path, frames: usize, planes: usize) -> Result<()> {
            self.ordinal = frames;
            self.planes = planes;
            self.retake = None;
            self.repeat = false;
            Ok(())
        }
        fn finish_transfers(&mut self) -> Result<()> {
            anyhow::ensure!(
                !self.finish_fails,
                "the RAWs could not be saved (simulated)"
            );
            Ok(())
        }
        fn verdict(&mut self, group: &str) -> Result<Option<Value>> {
            self.asked.push(group.to_owned());
            let Some(index) = self.groups.iter().position(|(_, g)| g == group) else {
                return Ok(None);
            };
            match &self.checker {
                Some(checker) => {
                    if checker.ready(index).is_none_or(|t| Instant::now() < t) {
                        return Ok(None);
                    }
                }
                None => {
                    if self.asked.iter().filter(|g| *g == group).count() <= self.late {
                        return Ok(None);
                    }
                }
            }
            let plane = self.groups[index].0;
            let attempt = self.groups[..=index]
                .iter()
                .filter(|(p, _)| *p == plane)
                .count();
            let fail = self
                .fail
                .iter()
                .find(|(k, _)| *k == (plane, attempt))
                .map(|(_, f)| *f);
            Ok(Some(match fail {
                None => json!({"state":"checked","verdict":"pass","retake":false}),
                Some(Fail::Retake) => json!({"state":"checked","verdict":"demote","retake":true,
                    "reason":"witness tiles disagree locally"}),
                Some(Fail::Kept) => json!({"state":"checked","verdict":"demote","retake":false,
                    "reason":"offsets do not cover the four CFA parities"}),
            }))
        }
        fn repeat_plane(&mut self) {
            self.repeat = true;
        }
        fn retake_plane(&mut self, plane: Option<u64>) {
            match plane {
                Some(p) => self.retake = Some(p),
                None => self.repeat = true,
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    /// A bridge stand-in: a process that runs `seconds` and ignores its
    /// standard input.
    fn sleeper(seconds: u32) -> std::process::Child {
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            Command::new("powershell.exe")
                .args([
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    &format!("Start-Sleep -Seconds {seconds}"),
                ])
                .stdin(Stdio::null())
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .creation_flags(0x0800_0000)
                .spawn()
                .unwrap()
        }
        #[cfg(unix)]
        {
            Command::new("sleep")
                .arg(seconds.to_string())
                .stdin(Stdio::null())
                .spawn()
                .unwrap()
        }
    }
    fn native(child: std::process::Child) -> Native {
        let (_, replies) = mpsc::sync_channel(1);
        Native {
            host_mode: true,
            child: Some(child),
            input: None,
            replies,
            hello: Value::Null,
            poisoned: false,
            executable: PathBuf::new(),
            release_reply: None,
            next_focus: None,
            connect_settings: Value::Null,
        }
    }
    /// Camera-safe, second reading of the review's fix: a bridge that is not
    /// there was never started, so the camera was never asked; the failure
    /// says so to the worker (no cut, no "not answering"), its words as before.
    #[test]
    fn a_missing_bridge_is_a_failure_before_the_camera() {
        let dir = tempfile::tempdir().unwrap();
        let missing = dir.path().join("no-bridge.exe");
        let e = match Native::connect_host(&missing, dir.path()) {
            Err(e) => e,
            Ok(_) => panic!("a missing bridge connected"),
        };
        assert!(
            e.chain().any(|c| c.is::<crate::transfer::BeforeCamera>()),
            "{e:#}"
        );
        assert!(
            format!("{e:#}").starts_with("Sony bridge is missing: "),
            "{e:#}"
        );
    }
    /// Camera-safe (rig day 2, d2): after the camera's power is cut the old
    /// bridge is waited for and, if it does not leave, ended, so no new
    /// connect meets it. One that leaves by itself is not ended (control).
    #[test]
    fn after_a_cut_the_bridge_is_waited_for_then_ended() {
        fn alive(pid: u32) -> bool {
            #[cfg(windows)]
            {
                !crate::hold::sys::program_gone(pid, true)
            }
            #[cfg(unix)]
            {
                Command::new("kill")
                    .args(["-0", &pid.to_string()])
                    .stderr(Stdio::null())
                    .status()
                    .is_ok_and(|s| s.success())
            }
        }
        let child = sleeper(60);
        let pid = child.id();
        assert!(alive(pid), "control: the stand-in runs");
        let mut stuck = native(child);
        let start = Instant::now();
        assert!(stuck.release_after_cut(Duration::from_millis(800)));
        assert!(stuck.child.is_none() && stuck.poisoned);
        assert!(!alive(pid), "the stuck bridge was ended");
        assert!(
            start.elapsed() < Duration::from_secs(20),
            "{:?}",
            start.elapsed()
        );
        let mut leaving = native(sleeper(1));
        assert!(!leaving.release_after_cut(Duration::from_secs(30)));
        assert!(leaving.child.is_none());
    }
    #[cfg(windows)]
    #[test]
    fn disconnect_waits_for_owned_bridge_exit_and_can_be_retried() {
        use std::os::windows::process::CommandExt;
        let child = Command::new("powershell.exe")
            .args([
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                "Start-Sleep -Seconds 6",
            ])
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .creation_flags(0x0800_0000)
            .spawn()
            .unwrap();
        let (_, replies) = mpsc::sync_channel(1);
        let mut camera = Native {
            host_mode: false,
            child: Some(child),
            input: None,
            replies,
            hello: Value::Null,
            poisoned: true,
            executable: PathBuf::new(),
            release_reply: Some(json!({"restored":false,"reason":"fixture: uncertain operation"})),
            next_focus: None,
            connect_settings: Value::Null,
        };
        assert!(
            camera
                .disconnect()
                .unwrap_err()
                .to_string()
                .contains("still finishing")
        );
        assert!(camera.child.as_mut().unwrap().try_wait().unwrap().is_none());
        assert_eq!(camera.disconnect().unwrap()["restored"], false);
        assert!(camera.child.is_none());
    }
    #[test]
    fn real_jpeg_round_trip_uses_camera_decode_path() {
        let image = image::RgbImage::from_pixel(64, 48, image::Rgb([40, 100, 180]));
        let mut jpeg = Vec::new();
        image::codecs::jpeg::JpegEncoder::new(&mut jpeg)
            .encode_image(&image::DynamicImage::ImageRgb8(image))
            .unwrap();
        let response =
            json!({"frame":42,"jpeg":base64::engine::general_purpose::STANDARD.encode(&jpeg)});
        let preview = decode_preview(&response).unwrap();
        assert_eq!((preview.frame, preview.rgb.dimensions()), (42, (64, 48)));
        for (actual, expected) in preview
            .rgb
            .get_pixel(32, 24)
            .0
            .into_iter()
            .zip([40i16, 100, 180])
        {
            assert!((i16::from(actual) - expected).abs() <= 3);
        }
        let bad = json!({"frame":43,"jpeg":base64::engine::general_purpose::STANDARD.encode(b"not JPEG")});
        assert!(decode_preview(&bad).is_err());
        assert!(decode_preview(&json!({"frame":44,"jpeg":"%%%"})).is_err());
    }
    #[test]
    fn protocol_rejects_truncated_or_non_json_replies() {
        assert!(read_reply(&mut std::io::Cursor::new(b"{\"ok\":true}")).is_err());
        assert!(read_reply(&mut std::io::Cursor::new(b"not-json\n")).is_err());
        assert_eq!(
            read_reply(&mut std::io::Cursor::new(b"{\"ok\":false}\n")).unwrap()["ok"],
            false
        );
    }
}
