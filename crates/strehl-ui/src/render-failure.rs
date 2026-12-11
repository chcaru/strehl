//! Why a render stopped (X2, X61), read once from the end of its log when
//! the failure is met or the failed run is reopened, never per frame: the
//! engine's last error lines, a sentence in words where the engine gives
//! them, and whether the graphics card (GPU) failed, for which the CPU fold
//! is the workaround (`STREHL_GPU_FOLD=off`; identical pixels).
use std::{
    io::{Read, Seek, SeekFrom},
    path::{Path, PathBuf},
};

/// How much of the log's end is read. A panic and its cause sit in the last
/// few kilobytes; a backtrace adds about 4 KB.
const TAIL_BYTES: u64 = 64 * 1024;
/// The most lines the report keeps.
const MAX_LINES: usize = 14;

#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct FailureReport {
    /// The sheet's statement.
    pub words: String,
    /// The log's last error lines as written (terminal colours removed).
    pub lines: Vec<String>,
    /// The graphics card failed: offer the CPU fold.
    pub device: bool,
    /// X1: the graphics device was lost (a driver reset, or its memory
    /// taken by another program): offer Retry first.
    pub lost: bool,
    pub log: Option<PathBuf>,
    /// The desktop's own message (the engine's exit status), when known.
    pub message: Option<String>,
}

impl FailureReport {
    /// The report as copied: statement, lines, log path and exit message.
    pub(crate) fn text(&self) -> String {
        let mut out = format!("{}\n\n", self.words);
        for line in &self.lines {
            out.push_str(line);
            out.push('\n');
        }
        if let Some(message) = &self.message {
            out.push_str(&format!("\n{message}\n"));
        }
        if let Some(log) = &self.log {
            out.push_str(&format!(
                "\nLog: {}\n",
                crate::display_path::display_path(log)
            ));
        }
        out
    }
}

/// The report of the render whose log is `log`; `message` is the desktop's
/// own (the exit status) when the failure was just met.
pub(crate) fn read(log: &Path, message: Option<&str>) -> FailureReport {
    let tail = read_tail(log).unwrap_or_default();
    let mut report = from_text(&tail, message);
    report.log = Some(log.to_owned());
    report
}

fn read_tail(log: &Path) -> std::io::Result<String> {
    let mut file = std::fs::File::open(log)?;
    let bytes = file.metadata()?.len();
    let start = bytes.saturating_sub(TAIL_BYTES);
    file.seek(SeekFrom::Start(start))?;
    let mut buffer = Vec::new();
    file.take(TAIL_BYTES).read_to_end(&mut buffer)?;
    let text = String::from_utf8_lossy(&buffer).into_owned();
    // A tail that begins inside a line drops that line.
    Ok(if start > 0 {
        text.split_once('\n')
            .map_or_else(String::new, |(_, rest)| rest.to_owned())
    } else {
        text
    })
}

/// Terminal colour sequences (`ESC [ ... m`) removed.
fn plain(line: &str) -> String {
    let mut out = String::with_capacity(line.len());
    let mut chars = line.chars().peekable();
    while let Some(c) = chars.next() {
        if c == '\u{1b}' && chars.peek() == Some(&'[') {
            for c in chars.by_ref() {
                if c.is_ascii_alphabetic() {
                    break;
                }
            }
        } else {
            out.push(c);
        }
    }
    out.trim_end().to_owned()
}

fn backtrace_frame(line: &str) -> bool {
    let t = line.trim_start();
    let numbered = t.split_once(':').is_some_and(|(n, rest)| {
        n.chars().all(|c| c.is_ascii_digit())
            && !n.is_empty()
            && rest.trim_start().starts_with("0x")
    });
    numbered || t.starts_with("at ") || t == "stack backtrace:"
}

fn panic_header(line: &str) -> bool {
    line.starts_with("thread '") && line.contains("panicked at")
}

fn tracing_error(line: &str) -> bool {
    line.split_whitespace().nth(1) == Some("ERROR")
}

/// A failure of the graphics card or its driver rather than of the stack.
fn device_line(line: &str) -> bool {
    let l = line.to_ascii_lowercase();
    [
        "wgpu",
        "strehl-gpu",
        "strehl_gpu",
        "bufferasyncerror",
        "device lost",
        "dxgi",
        "gpu fold",
    ]
    .iter()
    .any(|needle| l.contains(needle))
}

/// A lost graphics device, as the engine (X1) or wgpu reports it.
fn lost_line(line: &str) -> bool {
    let l = line.to_ascii_lowercase();
    [
        "gpu device lost",
        "graphics device was lost",
        "parent device is lost",
    ]
    .iter()
    .any(|needle| l.contains(needle))
}

/// The report from the end of a log (`text`) and the desktop's message.
pub(crate) fn from_text(text: &str, message: Option<&str>) -> FailureReport {
    let all: Vec<String> = text.lines().map(plain).collect();
    let mut lines: Vec<String> = Vec::new();
    // Each panic, its message and its cause; each `Error:` (the engine's
    // own refusal) and logged ERROR, with their causes.
    // The statement comes from the first panic or refusal: its message and
    // the deepest line of its "Caused by:" section.
    let mut statement: Option<(String, Option<String>)> = None;
    let mut i = 0;
    while i < all.len() {
        let line = all[i].trim();
        i += 1;
        let panic = panic_header(line);
        let refusal = line.strip_prefix("Error:").map(str::trim);
        if !(panic || refusal.is_some() || tracing_error(line)) {
            continue;
        }
        lines.push(line.to_owned());
        if !(panic || refusal.is_some()) {
            // A logged ERROR is one line; what follows is the engine's
            // ordinary output.
            continue;
        }
        let (mut message, mut cause) = (refusal.filter(|m| !m.is_empty()).map(str::to_owned), None);
        let mut in_cause = false;
        let mut body = 0;
        while i < all.len() && body < 10 {
            let next = all[i].trim();
            if next.starts_with("note:")
                || backtrace_frame(next)
                || panic_header(next)
                || next.starts_with("Error:")
                || tracing_error(next)
            {
                break;
            }
            i += 1;
            if next.is_empty() {
                continue;
            }
            body += 1;
            lines.push(next.to_owned());
            if next == "Caused by:" {
                in_cause = true;
            } else if in_cause {
                cause = Some(next.to_owned());
            } else if message.is_none() {
                message = Some(next.to_owned());
            }
        }
        if statement.is_none() && (message.is_some() || cause.is_some()) {
            statement = Some((message.unwrap_or_default(), cause));
        }
    }
    if lines.is_empty() {
        // Nothing recognisable: the last lines that are not a backtrace.
        lines = all
            .iter()
            .rev()
            .map(|l| l.trim())
            .filter(|l| !l.is_empty() && !backtrace_frame(l))
            .take(8)
            .map(str::to_owned)
            .collect();
        lines.reverse();
    }
    if lines.len() > MAX_LINES {
        lines.drain(..lines.len() - MAX_LINES);
    }
    let device = lines.iter().any(|l| device_line(l));
    // A graphics error is this program's mistake, not a lost device: a
    // Retry would repeat it (X1 review).
    let lost = lines.iter().any(|l| lost_line(l))
        && !lines
            .iter()
            .any(|l| l.to_ascii_lowercase().contains("graphics error"));
    let detail = match statement {
        Some((m, Some(c))) if !m.is_empty() => format!("{m}: {c}"),
        Some((_, Some(c))) => c,
        Some((m, None)) => m,
        None => String::new(),
    };
    let words = match (device, detail.is_empty()) {
        _ if lost => format!(
            "The graphics card (GPU) was lost during the render: its driver reset it, or another \
             program took its memory. Retry renders it again. {detail}"
        )
        .trim_end()
        .to_owned(),
        (true, false) => format!("The graphics card (GPU) stopped the render. {detail}"),
        (true, true) => "The graphics card (GPU) stopped the render.".to_owned(),
        (false, false) => format!("The engine stopped the render. {detail}"),
        (false, true) => match message {
            Some(m) => format!("The render stopped. {m}"),
            None => "The render stopped, and its log does not say why; its last lines are below."
                .to_owned(),
        },
    };
    FailureReport {
        words,
        lines,
        device: device || lost,
        lost,
        log: None,
        message: message.map(str::to_owned),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The end of the 2026-11-25 test-slide render's log (its lines 242 to
    /// 258, the backtrace shortened): a device refusal, then the panic it
    /// caused on the main thread.
    const SLIDE: &str = "STREHL_UI_PROGRESS event=merge-step index=0 name=gather state=started level=none total=5\n\
\u{1b}[2m2026-11-25T21:11:07.114784Z\u{1b}[0m \u{1b}[31mERROR\u{1b}[0m \u{1b}[2mwgpu::backend::wgpu_core\u{1b}[0m\u{1b}[2m:\u{1b}[0m Handling wgpu errors as fatal by default\n\
\n\
thread '<unnamed>' (37676) panicked at C:\\Users\\chris\\.cargo\\registry\\src\\index.crates.io-1949cf8c6b5b557f\\wgpu-30.0.1\\src\\backend\\wgpu_core.rs:1280:26:\n\
wgpu error: Validation Error\n\
\n\
Caused by:\n\
  In Device::create_bind_group, label = 'fold-bind'\n\
    Buffer binding 9 range 2147483648 exceeds `max_*_buffer_binding_size` limit 2147483644\n\
\n\
\n\
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace\n\
\n\
thread 'main' (30660) panicked at crates\\strehl-gpu\\src\\lib.rs:2220:19:\n\
re-map upload buffer: BufferAsyncError\n\
stack backtrace:\n\
   0:     0x7ff62bd23ca3 - <unknown>\n\
   1:     0x7ff62b2e7cc1 - <unknown>\n\
  55:     0x7ffeccd6dda7 - BaseThreadInitThunk\n\
  56:     0x7ffecdef9c5c - RtlUserThreadStart\n";

    #[test]
    fn a_gpu_panic_is_a_device_failure_with_its_cause_in_words() {
        let r = from_text(SLIDE, Some("The engine exited with exit code: 101."));
        assert!(r.device);
        assert_eq!(
            r.words,
            "The graphics card (GPU) stopped the render. wgpu error: Validation Error: Buffer \
             binding 9 range 2147483648 exceeds `max_*_buffer_binding_size` limit 2147483644"
        );
        assert_eq!(
            r.lines.first().map(String::as_str),
            Some(
                "2026-11-25T21:11:07.114784Z ERROR wgpu::backend::wgpu_core: Handling wgpu errors as fatal by default"
            ),
            "colours removed"
        );
        assert!(
            r.lines
                .iter()
                .any(|l| l == "re-map upload buffer: BufferAsyncError")
        );
        assert!(
            !r.lines
                .iter()
                .any(|l| l.contains("0x7ff") || l.starts_with("note:")),
            "{:?}",
            r.lines
        );
        let text = r.text();
        assert!(text.contains("exit code: 101"), "{text}");
    }

    /// X1: the engine's own stop under `STREHL_GPU_LOST=fail`, and wgpu's
    /// panic of 2026-12-10, are a lost device: Retry is offered.
    #[test]
    fn a_lost_device_is_reported_as_lost() {
        let r = from_text(
            "gpu lost        : the driver lost the device; the pass stopped 0.4 s after the loss\n\
             Error: the graphics device was lost during the render (the driver lost the device); \
             STREHL_GPU_LOST=fail stops here\n",
            Some("The engine exited with exit code: 1."),
        );
        assert!(r.lost && r.device, "{r:?}");
        assert!(
            r.words.starts_with("The graphics card (GPU) was lost"),
            "{}",
            r.words
        );
        let r = from_text(
            "thread '<unnamed>' (18876) panicked at C:\\wgpu-30.0.1\\src\\backend\\wgpu_core.rs:1924:30:\n\
             Error in Device::poll: Validation Error\n\nCaused by:\n  Parent device is lost\n",
            None,
        );
        assert!(r.lost, "{r:?}");
        // An ordinary device failure is not a loss.
        assert!(!from_text(SLIDE, None).lost);
        // Nor is a graphics error (a debug build's stop): no Retry.
        let r = from_text(
            "gpu error       : GRAPHICS ERROR (a mistake in this program's use of the device, \
             not a lost device): a device error nobody captured: Validation Error\n\
             Error: graphics error (a mistake in this program's use of the device; a debug build \
             stops here, a release build finishes on the CPU): GPU device lost: ...\n",
            None,
        );
        assert!(!r.lost && r.device, "{r:?}");
    }

    #[test]
    fn an_engine_refusal_is_not_a_device_failure() {
        let r = from_text(
            "frames          : 5\nError: STREHL_FUSION=depth: 5 placed frames; a depth map needs at least 7\n",
            None,
        );
        assert!(!r.device);
        assert_eq!(
            r.words,
            "The engine stopped the render. STREHL_FUSION=depth: 5 placed frames; a depth map needs at least 7"
        );
        // A panic whose cause names no device either.
        let r = from_text(
            "thread 'main' (1) panicked at crates\\strehl-core\\src\\pyramid.rs:10:5:\nindex out of bounds: the len is 3 but the index is 7\nnote: run with `RUST_BACKTRACE=1`\n",
            None,
        );
        assert!(!r.device);
        assert_eq!(
            r.words,
            "The engine stopped the render. index out of bounds: the len is 3 but the index is 7"
        );
    }

    #[test]
    fn a_log_without_an_error_keeps_its_last_lines_and_the_exit_message() {
        let r = from_text(
            "one\ntwo\n   3:     0x7ff6 - <unknown>\n",
            Some("The engine exited with exit code: 3."),
        );
        assert_eq!(r.lines, ["one", "two"]);
        assert_eq!(
            r.words,
            "The render stopped. The engine exited with exit code: 3."
        );
        assert!(!r.device);
    }
}
