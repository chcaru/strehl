//! Active-time countdown: camera cadence, not exposure time alone.
use std::time::{Duration, Instant};

pub fn shutter_seconds(value: u64) -> Option<f64> {
    if value == 0 || value >= u64::from(u32::MAX) {
        return None;
    }
    let numerator = value >> 16;
    let denominator = value & 0xffff;
    (numerator > 0 && denominator > 0).then(|| numerator as f64 / denominator as f64)
}

pub fn initial_cycle(shutter: u64, settle_ms: u32) -> Option<Duration> {
    // A rough allowance for focus, status, shutter acknowledgement and SD write.
    // Real completed cycles replace this guess; it is not a hardware calibration.
    Some(Duration::from_secs_f64(
        shutter_seconds(shutter)? + f64::from(settle_ms) / 1000.0 + 1.0,
    ))
}

/// What a highlight group adds to its plane (plan X3): its exposures and
/// the time around them: the camera's own (a short four-shot group 3.6 s,
/// a single shot about 1.1 s), the lens no longer moving on during the
/// base group's last RAW fetch, and two shutter changes. MEASURED on the
/// rig 2026-11-24 (`stack-1795512705325-11344`, 2 s base, 1/4 s groups):
/// 19.0 s a plane with a group against 11.3 s without, 7.7 s for 1 s of
/// exposure, so 6.0 s around a four-shot group with the changes below.
pub fn highlight_group(shutter: u64, shots: u64) -> Option<Duration> {
    let exposure = shutter_seconds(shutter)?;
    let overhead = if shots == 4 { 6.0 } else { 3.5 };
    Some(Duration::from_secs_f64(
        shots as f64 * exposure + overhead + 2.0 * 0.35,
    ))
}

pub fn initial_setup(settle_ms: u32) -> Duration {
    Duration::from_millis(u64::from(settle_ms) + 1000)
}

pub fn initial_plane(shutter: u64, settle_ms: u32, shots: u64) -> Option<Duration> {
    if !matches!(shots, 1 | 4) {
        return None;
    }
    // MEASURED on the studio A7CR (2026-11-20, pipelined controller): the
    // camera spends about 0.55 s on each image beyond its exposure, and a plane
    // adds about 1.0 s (the last RAW's fetch, the controller's own steps). The
    // lens moves to the next plane during that fetch, so a settle up to about
    // 0.55 s after the camera's focus result costs nothing. 0.6 s four-shot:
    // 5.6 s predicted, 5.65-5.69 s measured; with a 2 s settle 7.05 against
    // 7.03. Shorter exposures stop helping where the camera's own cadence
    // and the RAW fetches take over: MEASURED 4.29-4.44 s a four-shot plane
    // and 1.64-1.79 s a single shot from 1/6 s down to 1/25 s. An initial
    // allowance; measured whole-plane cycles take over.
    let settle = f64::from(settle_ms) / 1000.0;
    let floor = if shots == 4 { 0.83 } else { 0.65 };
    let image = (shutter_seconds(shutter)? + 0.55).max(floor);
    Some(Duration::from_secs_f64(
        image * shots as f64 + 1.0 + (settle - 0.55).max(0.0),
    ))
}

pub fn format_duration(duration: Duration) -> String {
    let secs = duration.as_secs() + u64::from(duration.subsec_nanos() > 0);
    if secs >= 3600 {
        format!("{}h {:02}m {:02}s", secs / 3600, secs / 60 % 60, secs % 60)
    } else {
        format!("{}m {:02}s", secs / 60, secs % 60)
    }
}

#[derive(Clone, Debug)]
pub struct RunTiming {
    active_since: Option<Instant>,
    accrued: Duration,
    last_cycle: Duration,
    setup: Duration,
    cycle: Duration,
    measured: Duration,
    pub completed: usize,
    pub total: usize,
    pub finished: bool,
    approach_complete: bool,
    /// What the program adds between and after the planes (C1: sentinel
    /// visits) and has not yet taken.
    tail: Duration,
}

impl RunTiming {
    pub fn new(total: usize, cycle: Duration, setup: Duration, now: Instant) -> Self {
        Self {
            active_since: Some(now),
            accrued: Duration::ZERO,
            last_cycle: Duration::ZERO,
            setup,
            cycle,
            measured: Duration::ZERO,
            completed: 0,
            total,
            finished: false,
            approach_complete: false,
            tail: Duration::ZERO,
        }
    }
    /// The time the program's entries beyond its planes are expected to
    /// take (C1: sentinel visits).
    pub fn with_tail(mut self, tail: Duration) -> Self {
        self.tail = tail;
        self
    }
    /// An entry between planes ended (a sentinel visit, expected to take
    /// `allowance`): its time is not a plane's cycle.
    pub fn interlude(&mut self, now: Instant, allowance: Duration) {
        self.last_cycle = self.elapsed(now);
        self.tail = self.tail.saturating_sub(allowance);
    }
    pub fn elapsed(&self, now: Instant) -> Duration {
        self.accrued
            + self
                .active_since
                .map(|start| now.saturating_duration_since(start))
                .unwrap_or_default()
    }
    pub fn pause(&mut self, now: Instant) {
        self.accrued = self.elapsed(now);
        self.active_since = None;
    }
    pub fn resume(&mut self, now: Instant) {
        if !self.finished && self.active_since.is_none() {
            self.active_since = Some(now);
        }
    }
    pub fn approached(&mut self, now: Instant) {
        self.approach_complete = true;
        self.last_cycle = self.elapsed(now);
    }
    pub fn complete_cycle(&mut self, now: Instant) {
        let elapsed = self.elapsed(now);
        self.measured += elapsed.saturating_sub(self.last_cycle);
        self.last_cycle = elapsed;
        self.completed += 1;
        self.cycle = self.measured.div_f64(self.completed as f64);
    }
    pub fn finish(&mut self, now: Instant) {
        self.pause(now);
        self.finished = true;
    }
    pub fn remaining(&self, now: Instant) -> Duration {
        if self.completed >= self.total {
            return Duration::ZERO;
        }
        let pending = self.cycle.mul_f64((self.total - self.completed) as f64)
            + self.tail
            + if self.approach_complete {
                Duration::ZERO
            } else {
                self.setup
            };
        pending.saturating_sub(self.elapsed(now).saturating_sub(self.last_cycle))
    }
    pub fn label(&self, now: Instant, paused: bool) -> String {
        let elapsed = format_duration(self.elapsed(now));
        if self.finished {
            return format!("Active time {elapsed}");
        }
        if self.completed >= self.total {
            return format!("Elapsed {elapsed} · Finishing…");
        }
        let remaining = self.remaining(now);
        let remaining = if remaining.is_zero() {
            "Updating estimate…".to_owned()
        } else {
            format!("~{} remaining", format_duration(remaining))
        };
        format!(
            "{} {elapsed} · {remaining}{}",
            if paused {
                "Paused · active time"
            } else {
                "Elapsed"
            },
            if self.completed == 0 {
                " · initial estimate"
            } else {
                ""
            },
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sdk_fraction_and_long_duration_estimates() {
        assert_eq!(shutter_seconds((15 << 16) | 10), Some(1.5));
        assert_eq!(shutter_seconds((1 << 16) | 1000), Some(0.001));
        for invalid in [0, u64::from(u32::MAX), 1 << 16, 10, u64::MAX] {
            assert_eq!(shutter_seconds(invalid), None);
        }
        assert_eq!(
            initial_cycle((1 << 16) | 2, 500),
            Some(Duration::from_secs(2))
        );
        assert_eq!(
            format_duration(Duration::from_millis(3_600_001)),
            "1h 00m 01s"
        );
    }

    #[test]
    fn four_shot_estimate_counts_exposures_but_one_focus_settle() {
        let shutter = (6 << 16) | 10;
        let plane = |settle, shots| initial_plane(shutter, settle, shots).unwrap().as_secs_f64();
        // The rig's measured periods (2026-11-20): 5.65-5.69 s and 7.03 s.
        assert!((plane(500, 4) - 5.6).abs() < 1e-6);
        assert!((plane(2000, 4) - 7.05).abs() < 1e-6);
        assert!((plane(500, 1) - 2.15).abs() < 1e-6);
        // A settle the last RAW's fetch hides costs nothing.
        assert_eq!(plane(100, 4), plane(500, 4));
        // Below about 1/6 s the camera sets the pace (4.29-4.44 s measured).
        let fast = |num: u64, den: u64, shots| {
            initial_plane((num << 16) | den, 500, shots)
                .unwrap()
                .as_secs_f64()
        };
        assert!((fast(1, 25, 4) - 4.32).abs() < 1e-6);
        assert_eq!(fast(1, 25, 4), fast(1, 10, 4));
        assert!((fast(1, 25, 1) - 1.65).abs() < 1e-6);
        assert!(initial_plane(shutter, 500, 16).is_none());
    }
    #[test]
    fn observed_cadence_excludes_approach_and_pauses() {
        let t = Instant::now();
        let seconds = Duration::from_secs;
        let mut run = RunTiming::new(5, seconds(4), seconds(2), t);
        assert_eq!(run.remaining(t), seconds(22));
        run.approached(t + seconds(2));
        run.complete_cycle(t + seconds(12)); // Actual 10 s cycle replaces 4 s guess.
        assert_eq!(run.remaining(t + seconds(12)), seconds(40));
        run.pause(t + seconds(15));
        assert_eq!(run.elapsed(t + seconds(115)), seconds(15));
        assert_eq!(run.remaining(t + seconds(115)), seconds(37));
        run.resume(t + seconds(115));
        run.complete_cycle(t + seconds(122));
        assert_eq!(run.elapsed(t + seconds(122)), seconds(22));
        assert_eq!(run.remaining(t + seconds(122)), seconds(30));
        run.finish(t + seconds(125));
        assert_eq!(run.elapsed(t + seconds(225)), seconds(25));
        run.resume(t + seconds(225));
        assert_eq!(run.elapsed(t + seconds(325)), seconds(25));
    }

    #[test]
    fn overrun_never_claims_completion_and_final_cycle_is_zero() {
        let t = Instant::now();
        let mut run = RunTiming::new(1, Duration::from_secs(1), Duration::ZERO, t);
        run.approached(t);
        assert!(
            run.label(t + Duration::from_secs(20), false)
                .contains("Updating estimate")
        );
        run.complete_cycle(t + Duration::from_secs(21));
        assert!(run.remaining(t + Duration::from_secs(21)).is_zero());
        assert!(
            run.label(t + Duration::from_secs(21), false)
                .contains("Finishing")
        );
        run.finish(t + Duration::from_secs(22));
        assert_eq!(
            run.label(t + Duration::from_secs(99), false),
            "Active time 0m 22s"
        );
    }
}
