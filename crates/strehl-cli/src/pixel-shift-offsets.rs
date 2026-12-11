//! Frontier plan P4 step 2 (`STREHL_PIXEL_SHIFT_OFFSETS`): when the witness
//! measurement cannot place a group's members, measure them again from the
//! group's own structure ([`strehl_core::pixel_shift_windows`]) before the
//! gate refuses it.
//!
//! `witness` (unset, empty; the default) changes nothing. `windows`: a group
//! whose measurement failed ("offsets unmeasurable", or offsets that do not
//! cover the four CFA parities with no member measured off zero, which is
//! the sensor's fixed pattern read as the scene) is measured from ten
//! windows it chooses for itself. When every member's position is accepted
//! (spread under 0.05 photosite over at least five windows) the group's
//! measurement becomes: integer offsets the rounded positions, residuals
//! the remainders, structure 1, gains the windows' flux ratios, and the
//! green witness run again at those offsets. The gate then judges it as it
//! judges any group, and N11 rebuilds a refused one from those positions.
//! Otherwise the witness measurement stands and the windows are only
//! reported. A group the witness measured, passed or refused for what it
//! saw (a slip, misregistration, local motion), is never measured again.
//!
//! The windowed measurement is kept for the process ([`windowed`]), never in
//! the group journal: the journal keeps what the witness measured. It runs
//! where the group is measured, on the decoder thread that decoded it.
use super::*;
use strehl_core::pixel_shift_windows as windows;

/// The switch.
pub const OFFSETS_ENV: &str = "STREHL_PIXEL_SHIFT_OFFSETS";

/// Where a group's member offsets come from.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum OffsetsMode {
    /// The witness measurement alone (the default).
    #[default]
    Witness,
    /// The witness, and the group's own windows where the witness failed.
    Windows,
}

impl OffsetsMode {
    /// Unset, empty or `witness`: [`OffsetsMode::Witness`]; `windows`.
    pub fn parse(value: Option<&str>) -> Result<Self> {
        match value.map(str::trim) {
            None | Some("") | Some("witness") => Ok(Self::Witness),
            Some("windows") => Ok(Self::Windows),
            Some(other) => {
                anyhow::bail!("{OFFSETS_ENV}: expected witness or windows, got {other:?}")
            }
        }
    }

    pub fn from_env() -> Result<Self> {
        match std::env::var(OFFSETS_ENV) {
            Err(std::env::VarError::NotPresent) => Ok(Self::Witness),
            Err(e) => Err(e).context(OFFSETS_ENV),
            Ok(v) => Self::parse(Some(&v)),
        }
    }

    pub fn name(self) -> &'static str {
        match self {
            Self::Witness => "witness",
            Self::Windows => "windows",
        }
    }
}

/// The demotion reason of a group whose members the witness could not
/// measure.
pub(crate) const UNMEASURABLE: &str = "offsets unmeasurable (too little scene structure)";

/// Whether the witness measurement of `m` failed to place its members (as
/// opposed to measuring them and finding a fault): "offsets unmeasurable",
/// or offsets that do not cover the four parities without any member
/// measured off zero.
pub fn witness_failed(m: &GroupMeasurement, residual: ResidualMode) -> bool {
    match demotion(m, residual) {
        Some((reason, _)) => {
            reason == UNMEASURABLE || (!m.check.parities && !reason.ends_with(SLIP_WORDS))
        }
        None => false,
    }
}

/// What the windows measured for one group.
#[derive(Clone, Debug)]
pub struct WindowRemeasure {
    pub placement: windows::Placement,
    /// The witness measurement's reason for refusing the group.
    pub witness_reason: String,
    /// Whether the windowed measurement replaced the witness's.
    pub used: bool,
}

type Windowed = std::sync::Mutex<HashMap<MeasurementKey, std::sync::Arc<WindowRemeasure>>>;

/// Every group this process measured from its windows, by its files and
/// noise model (as [`measured_groups`]).
pub(crate) fn windowed() -> &'static Windowed {
    static W: std::sync::OnceLock<Windowed> = std::sync::OnceLock::new();
    W.get_or_init(Default::default)
}

/// The window measurement's settings under `noise`: the plan's, with the
/// level floor from the first green plane's model.
pub fn window_settings(noise: &strehl_core::noise::NoiseModel) -> windows::Settings {
    let g = noise.plane(strehl_core::CfaPlane::G1);
    windows::settings(windows::level_floor_dn(g.read_floor_dn(), g.gain_dn_per_e))
}

/// Measure a group from its windows; with every member accepted, the
/// group's measurement from those positions (see the module).
pub fn measure_windows(
    frames: [&strehl_raw::Frame; 4],
    noise: &strehl_core::noise::NoiseModel,
    residual: ResidualMode,
    witness: &GroupMeasurement,
) -> (Option<GroupMeasurement>, WindowRemeasure) {
    let m = views_of(frames);
    let placement = windows::measure(&m, &window_settings(noise));
    let witness_reason = judge(witness, residual).unwrap_or_default();
    if !placement.accepted() {
        return (
            None,
            WindowRemeasure {
                placement,
                witness_reason,
                used: false,
            },
        );
    }
    let mut c = GroupCheck {
        offsets: [(0, 0); 4],
        precision: [1.0; 4],
        residual: [[0.0; 2]; 4],
        gains: [1.0; 4],
        parities: false,
    };
    for (k, p) in (1..4).zip(&placement.members) {
        let o = (
            p.position[0].round() as isize,
            p.position[1].round() as isize,
        );
        c.offsets[k] = o;
        c.residual[k] = [p.position[0] - o.0 as f64, p.position[1] - o.1 as f64];
        c.gains[k] = p.gain;
    }
    c.parities = pixel_shift::covers_all_parities(&c.offsets);
    let w = c.parities.then(|| {
        pixel_shift::witness_without_ptc(
            &m,
            &c.offsets,
            &c.gains,
            |s| noise.variance(strehl_core::CfaPlane::G1, s),
            CHECK_TILE,
        )
    });
    let (measured, _) = finish_measurement(frames, c, w);
    (
        Some(measured),
        WindowRemeasure {
            placement,
            witness_reason,
            used: true,
        },
    )
}

/// The report's words for a group's windows (empty for none).
pub(crate) fn windows_note(w: &WindowRemeasure) -> String {
    let members: Vec<String> = w
        .placement
        .members
        .iter()
        .enumerate()
        .map(|(i, p)| {
            format!(
                "m{} ({:+.3}, {:+.3}) +- ({:.3}, {:.3})",
                i + 2,
                p.position[0],
                p.position[1],
                p.spread[0],
                p.spread[1]
            )
        })
        .collect();
    format!(
        "{} from {} windows at {:.0} DN: {} (witness: {})",
        if w.used {
            "placed"
        } else {
            "NOT placed (a spread over 0.05 photosite or too few windows)"
        },
        w.placement.windows.len(),
        w.placement.level_dn,
        members.join(", "),
        w.witness_reason
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_switch_parses_and_defaults_to_witness() {
        assert_eq!(OffsetsMode::parse(None).unwrap(), OffsetsMode::Witness);
        for v in ["", " ", "witness", " witness "] {
            assert_eq!(OffsetsMode::parse(Some(v)).unwrap(), OffsetsMode::Witness);
        }
        assert_eq!(
            OffsetsMode::parse(Some("windows")).unwrap(),
            OffsetsMode::Windows
        );
        for bad in ["on", "Windows", "1", "window"] {
            let e = OffsetsMode::parse(Some(bad)).unwrap_err().to_string();
            assert!(e.contains(OFFSETS_ENV), "{bad}: {e}");
        }
    }

    fn measurement(offsets: [(isize, isize); 4], precision: f64) -> GroupMeasurement {
        GroupMeasurement {
            check: GroupCheck {
                offsets,
                precision: [1.0, precision, precision, precision],
                residual: [[0.0; 2]; 4],
                gains: [1.0; 4],
                parities: pixel_shift::covers_all_parities(&offsets),
            },
            witness: None,
            margins: [8; 4],
            levels_agree: true,
        }
    }

    /// Only a failed measurement is measured again: unmeasurable, or
    /// uncovered parities with nothing measured off zero. A slip the
    /// witness measured is a finding, not a failure.
    #[test]
    fn only_a_failed_measurement_is_measured_again() {
        let r = ResidualMode::Compensate;
        let unmeasured = measurement([(0, 0), (0, -1), (1, -1), (1, 0)], 0.3);
        assert!(witness_failed(&unmeasured, r));
        let zeros = measurement([(0, 0); 4], 0.95);
        assert!(witness_failed(&zeros, r));
        let slip = measurement([(0, 0), (0, -1), (1, -2), (1, 0)], 0.95);
        assert!(judge(&slip, r).unwrap().ends_with(SLIP_WORDS));
        assert!(!witness_failed(&slip, r));
    }
}
