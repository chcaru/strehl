//! Survey item Q2 (`experiments/q2-rotation-2026-11-28/`): a research
//! constraint on the global solve's rotation, and a per-edge report for
//! comparing arms.
//!
//! `STREHL_ALIGN_ROTATION` is default-off. Unset (or `free`) is the ordinary
//! solve on the ordinary code path; `zero`, `linear` and `drift=<weight>` are
//! the [`RotationModel`] arms. It is hashed into the solve key **only when
//! set**, so every unset key, and so every cached map, is what it was.
//!
//! `STREHL_ALIGN_EDGES_OUT=<path>` (`strehl align` only) writes the solve's
//! per-frame placements and every edge's residual, and each held-out edge's
//! residual against the training solve, as JSON. It reads the solve and
//! writes only its report; the sidecar is unchanged.

use std::hash::{Hash, Hasher};
use std::path::Path;

use anyhow::{Context, Result, bail};
use serde::Serialize;
use strehl_core::align::{
    AlignEdge, Placement, RotationModel, Similarity, corner_radius, edge_errors, graph_stats,
};
use strehl_core::plane::PlaneGeometry;

pub(crate) const ROTATION_ENV: &str = "STREHL_ALIGN_ROTATION";
pub(crate) const EDGES_OUT_ENV: &str = "STREHL_ALIGN_EDGES_OUT";

/// Parse a rotation model. An unknown value is an error naming the choices,
/// never a quiet fall back to the free solve.
pub(crate) fn parse_rotation_model(s: &str) -> Result<RotationModel> {
    let lower = s.trim().to_ascii_lowercase();
    match lower.as_str() {
        "" | "free" | "off" => return Ok(RotationModel::Free),
        "zero" => return Ok(RotationModel::Zero),
        "linear" => return Ok(RotationModel::Linear),
        _ => {}
    }
    if let Some(v) = lower
        .strip_prefix("drift=")
        .or_else(|| lower.strip_prefix("drift:"))
    {
        match v.trim().parse::<f64>() {
            Ok(w) if w.is_finite() && w >= 0.0 => return Ok(RotationModel::Drift(w)),
            _ => bail!("{ROTATION_ENV}={s:?}: the drift weight must be a finite number >= 0"),
        }
    }
    bail!("{ROTATION_ENV}={s:?}: expected free, zero, linear or drift=<weight>")
}

pub(crate) fn rotation_from_env() -> Result<RotationModel> {
    match std::env::var(ROTATION_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(RotationModel::Free),
        Err(e) => bail!("{ROTATION_ENV}: {e}"),
        Ok(v) => parse_rotation_model(&v),
    }
}

/// Fold the switch into a solve key, only when it is set.
pub(crate) fn hash_into(h: &mut impl Hasher) {
    if let Ok(v) = std::env::var(ROTATION_ENV) {
        ROTATION_ENV.hash(h);
        v.hash(h);
    }
}

pub(crate) fn describe(model: RotationModel) -> String {
    match model {
        RotationModel::Free => "free".into(),
        RotationModel::Zero => "zero".into(),
        RotationModel::Linear => "linear".into(),
        RotationModel::Drift(w) => format!("drift={w}"),
    }
}

/// One line on stderr when a constrained arm runs; silent on the default.
pub(crate) fn banner(model: RotationModel) {
    if model != RotationModel::Free {
        eprintln!(
            "align: rotation constrained ({ROTATION_ENV}={}): research arm, not the default solve",
            describe(model)
        );
    }
}

#[derive(Serialize)]
struct FrameRow {
    frame: usize,
    placed: bool,
    /// Rebased to the reference, as the sidecar stores it.
    scale_ppm: f64,
    rotation_mrad: f64,
    tx_px: f64,
    ty_px: f64,
}

#[derive(Serialize)]
struct EdgeRow {
    i: usize,
    j: usize,
    span: usize,
    used: usize,
    rms_px: f64,
    measured_scale_ppm: f64,
    measured_rotation_mrad: f64,
    measured_tx_px: f64,
    measured_ty_px: f64,
    /// Worst-corner residual against the full solve, and its parts.
    err_px: f64,
    err_scale_px: f64,
    err_trans_px: f64,
    heldout_test: bool,
}

#[derive(Serialize)]
struct HeldRow {
    i: usize,
    j: usize,
    span: usize,
    /// Worst-corner residual against the solve trained without the test set.
    err_px: f64,
    err_scale_px: f64,
    err_trans_px: f64,
}

#[derive(Serialize)]
struct Report<'a> {
    stack: &'a str,
    frames: usize,
    reference: usize,
    rotation: String,
    plane: [usize; 2],
    corner_radius_px: f64,
    component_edges: usize,
    cycle_rank: usize,
    heldout_median_px: Option<f64>,
    placements: Vec<FrameRow>,
    edges: Vec<EdgeRow>,
    heldout: Vec<HeldRow>,
    /// A second, report-only holdout (span >= 32, used >= 12), for stacks
    /// whose span >= 40 test set is empty. NOT M10's protocol and not what the
    /// sidecar carries.
    heldout_span32_median_px: Option<f64>,
    heldout_span32: Vec<HeldRow>,
}

/// The report-only holdout's test set: span >= 32 edges on >= 12 tiles.
pub(crate) fn is_test_span32(e: &AlignEdge) -> bool {
    e.span() >= 32 && e.used >= 12
}

fn held_rows(
    train: Option<&Placement>,
    edges: &[AlignEdge],
    is_test: &dyn Fn(&AlignEdge) -> bool,
    geom: PlaneGeometry,
) -> Vec<HeldRow> {
    let Some(train) = train else {
        return Vec::new();
    };
    let test: Vec<AlignEdge> = edges.iter().filter(|e| is_test(e)).copied().collect();
    edge_errors(train, &test, geom)
        .into_iter()
        .map(|r| HeldRow {
            i: r.i,
            j: r.j,
            span: r.span,
            err_px: r.err,
            err_scale_px: r.err_scale,
            err_trans_px: r.err_trans,
        })
        .collect()
}

fn median_err(rows: &[HeldRow]) -> Option<f64> {
    let mut e: Vec<f64> = rows.iter().map(|r| r.err_px).collect();
    e.sort_by(f64::total_cmp);
    e.get(e.len() / 2).copied()
}

fn params(t: Similarity) -> (f64, f64, f64, f64) {
    ((t.scale() - 1.0) * 1e6, t.rotation() * 1e3, t.b.re, t.b.im)
}

/// The inputs of one report: the solve, its training solve and the split.
pub(crate) struct EdgeReport<'a> {
    pub stack: &'a str,
    pub n: usize,
    pub reference: usize,
    pub rotation: RotationModel,
    pub geom: PlaneGeometry,
    pub component_edges: &'a [AlignEdge],
    pub placements: &'a Placement,
    pub train_placements: Option<&'a Placement>,
    pub is_test: &'a dyn Fn(&AlignEdge) -> bool,
    pub heldout: Option<f64>,
    /// The solve trained without [`is_test_span32`]'s test set.
    pub train_span32_placements: Option<&'a Placement>,
}

impl EdgeReport<'_> {
    fn build(&self) -> Report<'_> {
        let inverse = self
            .placements
            .get(self.reference)
            .copied()
            .flatten()
            .and_then(|t| t.invert());
        let placements = self
            .placements
            .iter()
            .enumerate()
            .map(|(frame, t)| match (t, inverse) {
                (Some(t), Some(inv)) => {
                    let (scale_ppm, rotation_mrad, tx_px, ty_px) = params(inv.then(*t));
                    FrameRow {
                        frame,
                        placed: true,
                        scale_ppm,
                        rotation_mrad,
                        tx_px,
                        ty_px,
                    }
                }
                _ => FrameRow {
                    frame,
                    placed: false,
                    scale_ppm: f64::NAN,
                    rotation_mrad: f64::NAN,
                    tx_px: f64::NAN,
                    ty_px: f64::NAN,
                },
            })
            .collect();
        let errs = edge_errors(self.placements, self.component_edges, self.geom);
        let mut edges = Vec::with_capacity(self.component_edges.len());
        for e in self.component_edges {
            let Some(r) = errs.iter().find(|r| r.i == e.i && r.j == e.j) else {
                continue;
            };
            let (s, rot, tx, ty) = params(e.t);
            edges.push(EdgeRow {
                i: e.i,
                j: e.j,
                span: e.span(),
                used: e.used,
                rms_px: e.rms,
                measured_scale_ppm: s,
                measured_rotation_mrad: rot,
                measured_tx_px: tx,
                measured_ty_px: ty,
                err_px: r.err,
                err_scale_px: r.err_scale,
                err_trans_px: r.err_trans,
                heldout_test: (self.is_test)(e),
            });
        }
        let heldout = held_rows(
            self.train_placements,
            self.component_edges,
            self.is_test,
            self.geom,
        );
        let heldout_span32 = held_rows(
            self.train_span32_placements,
            self.component_edges,
            &is_test_span32,
            self.geom,
        );
        let stats = graph_stats(self.component_edges, self.n);
        Report {
            stack: self.stack,
            frames: self.n,
            reference: self.reference,
            rotation: describe(self.rotation),
            plane: [self.geom.width, self.geom.height],
            corner_radius_px: corner_radius(self.geom),
            component_edges: stats.n_edges,
            cycle_rank: stats.cycle_rank,
            heldout_median_px: self.heldout,
            placements,
            edges,
            heldout,
            heldout_span32_median_px: median_err(&heldout_span32),
            heldout_span32,
        }
    }

    pub(crate) fn write(&self, path: &Path) -> Result<()> {
        let json = serde_json::to_string_pretty(&self.build()).context("edge report")?;
        std::fs::write(path, json).with_context(|| format!("writing {}", path.display()))?;
        println!("  wrote edge report {}", path.display());
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_every_arm_and_refuses_the_rest() {
        assert_eq!(parse_rotation_model("").unwrap(), RotationModel::Free);
        assert_eq!(parse_rotation_model(" Free ").unwrap(), RotationModel::Free);
        assert_eq!(parse_rotation_model("off").unwrap(), RotationModel::Free);
        assert_eq!(parse_rotation_model("zero").unwrap(), RotationModel::Zero);
        assert_eq!(
            parse_rotation_model("LINEAR").unwrap(),
            RotationModel::Linear
        );
        assert_eq!(
            parse_rotation_model("drift=2.5").unwrap(),
            RotationModel::Drift(2.5)
        );
        assert_eq!(
            parse_rotation_model("drift:0").unwrap(),
            RotationModel::Drift(0.0)
        );
        for bad in [
            "0",
            "zeroo",
            "drift",
            "drift=",
            "drift=-1",
            "drift=nan",
            "drift=inf",
        ] {
            let e = parse_rotation_model(bad).unwrap_err().to_string();
            assert!(e.contains(ROTATION_ENV), "{bad}: {e}");
        }
    }

    #[test]
    fn describe_round_trips() {
        for m in [
            RotationModel::Free,
            RotationModel::Zero,
            RotationModel::Linear,
            RotationModel::Drift(3.0),
        ] {
            assert_eq!(parse_rotation_model(&describe(m)).unwrap(), m);
        }
    }
}
