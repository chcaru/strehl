use crate::{
    jobs::{Detail, MachineResources, RenderSettings, Resampler},
    theme::{ACCENT, INK, LINE, MUTED},
};
use eframe::egui::{self, RichText};

#[path = "run-review.rs"]
mod run_review;
pub(crate) use run_review::{ReviewFocus, show as show_review};

pub struct Controls {
    pub settings: RenderSettings,
    pub exposure: Option<f32>,
    pub gate: Option<f32>,
    pub workers: usize,
    /// The open capture has guide frames (`guide/guide.json`): their
    /// options are offered.
    pub guide_frames: bool,
    /// The open capture records four-shot groups: N11's option is offered.
    pub four_shot: bool,
    /// The open capture was planned with highlight groups: GH1's option is
    /// offered.
    pub highlight_groups: bool,
    machine: MachineResources,
}
impl Default for Controls {
    fn default() -> Self {
        Self::for_machine(MachineResources::detect())
    }
}
/// The black ground's region rule (fix round 2026-12-09), as the render
/// settings and Develop's Backdrop tool both show it.
pub(crate) const GROUND_POCKETS_LABEL: &str = "Find the ground in every pocket";
pub(crate) const GROUND_POCKETS_TIP: &str = "On by default. The black ground is measured over every pocket of dark backdrop around the subject, not only the largest one, so a subject that splits the backdrop (open wings, legs, a subject touching the frame's edges) gets a black ground too. Under the earlier rule the butterfly, the striped scarab and the life-size weevil kept a grey ground.\n\nWarning: the key can also take very faint subject light that touches the ground, about 1 to 3 levels out of 255: a dim hair can break into dashes and faint specks in dark bands can vanish. A dark patch inside the subject as dark as the backdrop is counted as ground and goes black with it. This is invisible at normal brightness; brighten the shadows to check before you publish.\n\nOff measures the largest region alone, as before 2026-12-09; some subjects then get no key.";

impl Controls {
    fn for_machine(machine: MachineResources) -> Self {
        Self {
            settings: RenderSettings::default(),
            exposure: None,
            gate: None,
            workers: machine.maximum_workers(),
            guide_frames: false,
            four_shot: false,
            highlight_groups: false,
            machine,
        }
    }
    pub(crate) fn machine_summary(&self) -> String {
        let memory = self
            .machine
            .physical_memory_bytes
            .map_or_else(String::new, |bytes| {
                format!(
                    " · {:.1} GiB RAM",
                    bytes as f64 / (1024.0 * 1024.0 * 1024.0)
                )
            });
        format!(
            "{}/{} CPU threads{memory}",
            self.workers, self.machine.logical_processors
        )
    }

    pub(crate) fn quality_summary(&self) -> &'static str {
        if self.settings.binned {
            "Half-size · 16-bit RGB"
        } else {
            "Full resolution · 16-bit RGB"
        }
    }

    pub fn show(&mut self, ui: &mut egui::Ui, enabled: bool) {
        if self.settings.session.is_some() {
            self.show_session_controls(ui, enabled);
            return;
        }
        ui.add_enabled_ui(enabled, |ui| {
            ui.horizontal(|ui| {
                ui.label(RichText::new("RENDER SETTINGS").monospace().size(9.0).color(MUTED));
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                    if ui.add(egui::Button::new(RichText::new("Reset").size(10.0).color(MUTED)).frame(false)).clicked() { let (guide,four,high)=(self.guide_frames,self.four_shot,self.highlight_groups); *self=Self::default(); (self.guide_frames,self.four_shot,self.highlight_groups)=(guide,four,high); }
                });
            });
            section(ui, "01", "Merge", |ui| {
                ui.horizontal(|ui| { ui.label("Method"); right(ui,"Laplacian pyramid"); });
                optional_float(ui,"Noise gate",&mut self.gate,2.0,0.0..=8.0,
                    "A noise/detail tradeoff. Higher values average more coefficients below the sensor noise gate. Click Default to override; drag a number or click to type.");
                ui.checkbox(&mut self.settings.temporal_energy, "Temporal detail smoothing")
                    .on_hover_text("Uses adjacent captures to guide the finest detail layers on the next stack. Compare with this off; this is experimental and is not a post-process filter.");
                note(ui, "Experimental. May remove faint detail visible in only one capture.");
                if self.four_shot {
                    ui.checkbox(&mut self.settings.rebuild_refused_groups, "Rebuild refused four-shot groups")
                        .on_hover_text("On by default. A four-shot group whose members slipped or swayed is rebuilt from where each member was measured, instead of falling back to its first exposure alone. On the 2026-11-29 wing (106 of 216 groups refused, error correction off) it about halved plain-ground noise and doubled the finest detail's signal-to-noise; on a stack whose groups all pass it changes nothing and costs nothing. It costs about 0.3 s of render time per refused group on the GPU fold (that wing 34 s to about 65 s; the 2026-11-28 wing with 10 refused groups about 3 s more). Refused highlight groups are rebuilt the same way (the glints from four shots, not the first shot's demosaic), at about 0.4-0.5 s each (the 2026-11-28 wing, 43 of them, about 16 s more). With it on, a capture's checker does not retake a group that only slipped, since it is rebuilt. Turn it off to see the first exposures alone.");
                }
                if self.highlight_groups {
                    ui.checkbox(&mut self.settings.highlight_shift_fallback, "Fuse highlight groups that fail the shift test")
                        .on_hover_text("On by default. A highlight group whose shift against its plane fails the structure test is fused with the measured shift when that shift is precise (standard error at most 0.15 photosite), else at zero, instead of leaving the plane's clipped light on the base exposure alone. The Stack checks say how many planes fused. Turn it off to refuse those groups, as before 2026-12-04.");
                }
                egui::CollapsingHeader::new("Scale controls").id_salt("pyramid").show(ui, |ui| {
                    ui.horizontal(|ui| {
                        ui.label("Scales");
                        ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                            if let Some(value) = &mut self.settings.pyramid_bands {
                                let clear=ui.small_button("Reset").clicked();
                                ui.add(egui::DragValue::new(value).range(1..=12).speed(0.05));
                                if clear { self.settings.pyramid_bands=None; }
                            } else if ui.small_button("Default").on_hover_text("Override the engine's pyramid scale count.").clicked() { self.settings.pyramid_bands=Some(7); }
                        });
                    });
                    optional_float(ui,"Coarse power",&mut self.settings.pyramid_exponent,strehl_core::pyramid::DEFAULT_EXPONENT,0.5..=8.0,
                        "Exponent applied to band weights. Increasing it concentrates selection; it does not promise better detail.");
                    optional_float(ui,"Fine-scale ramp",&mut self.settings.pyramid_sharpen,1.4,1.0..=2.0,
                        "Increase selection exponents toward finer bands. This is not post-process sharpening.");
                });
            });
            section(ui,"02","Develop", |ui| {
                if ui.checkbox(&mut self.settings.auto_exposure,"Automatic exposure").on_hover_text("Place the merged image's 99.9th-percentile linear luminance at 0.90, within ±6 EV. The chosen exposure is recorded in the run. This cannot recover clipped capture detail.").changed() && self.settings.auto_exposure {
                    self.exposure = None;
                }
                ui.add_enabled_ui(!self.settings.auto_exposure, |ui| {
                    optional_float(ui,"Exposure",&mut self.exposure,0.0,-12.0..=12.0,
                        "Exposure in stops for the next TIFF. Click Default to override. Camera JPEG previews retain camera processing.");
                });
                ui.checkbox(&mut self.settings.correct_lateral_ca,"Correct colour fringing").on_hover_text("Use the engine's supported optical profile; unknown profiles follow its normal guard.");
                ui.add_enabled(self.settings.correct_lateral_ca, egui::Checkbox::new(&mut self.settings.refine_lateral_ca,"Refine fringing per stack"))
                    .on_hover_text("Measure the red and blue fringing the profile leaves on a quick preview of every 8th frame, then render with the correction fitted to this stack. About 18% more time; skipped for half-size TIFFs.");
                self.detail_row(ui);
                if self.four_shot {
                    ui.checkbox(&mut self.settings.carry_glints, "Carry glints around the restoration")
                        .on_hover_text("On by default. Each channel is split, in the square-root domain, at four times its local body level: the body is restored and the glints above it are added back unfiltered, so they do not ring dark around their edges and the body beside them is restored too. Off keeps the earlier highlight guard, which leaves the area around clipped light unrestored.");
                }
                ui.checkbox(&mut self.settings.ground_key, "Key the dark ground to black")
                    .on_hover_text("On by default. The engine measures the dark ground around the subject and keys it to exactly black, keeping lit setae and claws, in the photograph it writes. Develop has its own key (Backdrop: Measured), saved with the edit. Off writes the ground as captured.\n\nWarning: the key can take very faint subject light that touches the ground with it; see Find the ground in every pocket.");
                ui.horizontal(|ui| {
                    ui.add_space(18.0);
                    ui.add_enabled(self.settings.ground_key, egui::Checkbox::new(&mut self.settings.ground_robust, GROUND_POCKETS_LABEL))
                        .on_hover_text(GROUND_POCKETS_TIP)
                        .on_disabled_hover_text(GROUND_POCKETS_TIP);
                });
                note(ui,"As-shot WB / sRGB tone");
            });
            section(ui,"03","Geometry", |ui| {
                ui.checkbox(&mut self.settings.crop_to_coverage,"Shared coverage crop").on_hover_text("Use the area covered by placed frames instead of the engine's normal canvas policy.");
                ui.checkbox(&mut self.settings.infocus_alignment,"In-focus alignment").on_hover_text("On by default. Planes are registered on tiles in focus in both planes, with glints masked, and a held-out census of the in-focus pairs keeps this map or the ordinary one, whichever fits better; the Stack checks show both figures. Off uses the ordinary map alone.");
                if self.guide_frames {
                    ui.checkbox(&mut self.settings.guide_align,"Align to guide frames").on_hover_text("Each plane is also registered directly to the capture's f/22 guide frames near its focus, a fixed reference with no chain. On the 2026-11-29 wing it placed planes closer to guide frames the solve never saw (2.95 to 1.84 px) but agreed less with long ladder spans (3.6 to 5.4 px), and the render changed little. A per-stack choice; compare with it off.");
                }
                ui.checkbox(&mut self.settings.binned,"Half-size TIFF").on_hover_text("One pixel per 2x2 CFA quad. Changes output sampling; all selected captures still participate.");
                ui.horizontal(|ui| {
                    ui.label("Sampling");
                    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                        crate::theme::Dropdown::from_id_salt("sampler").width(137.0).selected_text(self.settings.resampler.label()).show_ui(ui, |ui| {
                            for item in Resampler::ALL { ui.selectable_value(&mut self.settings.resampler,item,item.label()); }
                        });
                    });
                });
                note(ui,self.quality_summary());
            });
            egui::CollapsingHeader::new("Capture range & evidence").id_salt("capture-evidence").show(ui, |ui| {
                optional_usize(ui,"First captures",&mut self.settings.frame_limit,12,1..=65_536,
                    "Use the first N captures in filename order. All captures remain browsable. Reset includes the entire bracket.");
                ui.checkbox(&mut self.settings.confidence_map,"Save confidence map").on_hover_text("Adds a second decode and warp pass. Saves confidence.tiff beside the photograph: an aligned-observation centrality rank on the plane grid, not a probability or a defect detector. 0–1000 encodes extreme-to-central; 65535 means no observation.");
                if self.settings.confidence_map {
                    note(ui,"Extra pass · confidence.tiff beside the photograph");
                }
                note(ui,"Pyramid uses soft weighting and an averaged tone base.");
                ui.label(RichText::new("Why no focus-operator or photometric controls?").size(9.5).color(MUTED)).on_hover_text("Those controls belong to the alternative estimator backend. The pyramid engine explicitly refuses them. Hard-max selection, weighted tone base, linear measurement output, and research diagnostics remain available through the CLI; they are not hidden desktop settings.");
            });
            egui::CollapsingHeader::new("Execution").id_salt("performance").show(ui, |ui| {
                note(ui, &self.machine_summary());
                ui.horizontal(|ui| {
                    ui.label("CPU thread limit");
                    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center),|ui| {
                        ui.add(egui::DragValue::new(&mut self.workers).range(1..=self.machine.maximum_workers()).speed(0.05));
                    });
                });
                note(ui,"All available CPU threads by default.");
                note(ui,"GPU fold when available · CPU otherwise");
                ui.label(RichText::new("Engine manages memory and task routing.").size(9.5).color(MUTED)).on_hover_text("The desktop runs the engine with its GPU fold on automatic: the merge folds on the graphics card when one is available and on the CPU otherwise. The graphics card also draws this workspace. Thread limits do not change the image settings or canonical merge reduction order; actual active threads depend on the current stage and bracket.");
            });
        });
    }

    /// The restoration's Detail (plan D2): a ruled three-way choice, the
    /// chosen strength's meaning in words beneath it.
    fn detail_row(&mut self, ui: &mut egui::Ui) {
        use crate::develop_station::style;
        ui.horizontal(|ui| {
            ui.label("Detail").on_hover_text(
                "How crisp the optical restoration of four-shot stacks makes the finest detail. A filter cannot separate detail from grain: the engine measures this stack's own signal-to-noise and takes the sharpest restoration whose finest grain stays inside the limit. Re-render to compare; alignment is reused.",
            );
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                let pal = style::StudioPalette::of(ui.ctx());
                let names = Detail::ALL.map(Detail::label);
                let selected = Detail::ALL.iter().position(|d| *d == self.settings.detail);
                if let Some(i) = style::seg(ui, &pal, &names, selected) {
                    self.settings.detail = Detail::ALL[i];
                }
            });
        });
        note(ui, self.settings.detail.description());
    }

    fn show_session_controls(&mut self, ui: &mut egui::Ui, enabled: bool) {
        ui.add_enabled_ui(enabled, |ui| {
            section(ui, "01", "Session merge", |ui| {
                optional_float(ui, "Noise gate", &mut self.gate, 2.0, 0.0..=8.0, "Higher values average more coefficients below the calibrated noise gate.");
                optional_usize(ui, "Detail scales", &mut self.settings.pyramid_bands, 7, 1..=12, "Pyramid scale count for this session.");
                optional_float(ui, "Coarse power", &mut self.settings.pyramid_exponent, 2.0, 0.5..=8.0, "Band-weight exponent.");
                optional_float(ui, "Fine-scale ramp", &mut self.settings.pyramid_sharpen, 1.4, 1.0..=2.0, "Selection exponent increase toward finer bands.");
                optional_float(ui, "Exposure", &mut self.exposure, 0.0, -12.0..=12.0, "Manual output exposure in stops; camera previews keep camera processing.");
                let session = self.settings.session.as_mut().expect("session controls");
                let mode = session.manifest.mode;
                let passes = session.manifest.passes.len();
                if mode == crate::session_workspace::SessionMode::Auto {
                    let mut layers = !session.anchor_lighting_only;
                    ui.checkbox(&mut layers, "Combine other lighting and moved poses")
                        .on_hover_text("Passes lit differently from the primary are aligned to it and averaged as if every lamp were on at once, lowering noise. Passes where the subject moved are used only where they still match. Out-of-focus areas of any pass are not used.");
                    session.anchor_lighting_only = !layers;
                    if layers && (session.contribution_maps || session.focus_evidence || session.reproducibility || session.original_cfa_reconstruction) {
                        note(ui, "Evidence outputs below do not yet combine with other lighting or poses; those passes will be set aside.");
                    }
                }
                ui.add_enabled(crate::session_workspace::precision_available(mode, passes),
                    egui::Checkbox::new(&mut session.precision_weights, "Weight repeats by predicted noise"))
                    .on_hover_text("Available for repeated captures and exposure range. Compatible observations use a separate source to predict their relative noise; unsupported predictions keep equal averaging.");
                if crate::session_workspace::managed_evidence(mode) {
                    note(ui, if mode == crate::session_workspace::SessionMode::IndependentViews { "Each view includes its own focus evidence and coordinates." } else { "Mosaic includes focus evidence and transparent coverage." });
                } else {
                    ui.checkbox(&mut session.contribution_maps, "Save contribution maps")
                        .on_hover_text("Retain the source and pass contributions used at each detail scale. These maps describe coefficients, not final-image uncertainty.");
                    ui.checkbox(&mut session.focus_evidence, "Save focus evidence")
                        .on_hover_text("Retain measured focus position, support and ambiguity for each pass. Focus position is a capture ordinal, not physical depth.");
                }
                ui.add_enabled(crate::session_workspace::reproducibility_available(mode, passes),
                    egui::Checkbox::new(&mut session.reproducibility, "Compare the first two passes"))
                    .on_hover_text("Compare independent output detail from the first two declared passes. Save correlations, differences and qualification; this is not a measured resolution cutoff. Available for combine, interleaved, repeated and layer passes.");
                ui.add_enabled(crate::session_workspace::reconstruction_available(mode),
                    egui::Checkbox::new(&mut session.original_cfa_reconstruction, "Original-CFA reconstruction (experimental)"))
                    .on_hover_text("Uses original sensor samples where registration and local support qualify. Unsupported pixels retain the native result. Keeps the same output dimensions; no resolution improvement is promised. Saves coherent RGB support and fallback reasons.");
                note(ui, "Full resolution · 16-bit photograph + linear master");
                note(ui, "Each pass is calibrated independently. Source repairs and temporal smoothing are unavailable in a session.");
                note(ui, "New session renders start from these merge settings. Develop each saved photograph afterwards; previous edits stay with their saved result.");
            });
            section(ui, "02", "Session resources", |ui| {
                note(ui, &self.machine_summary());
                let maximum = self.machine.physical_memory_bytes.map_or(4096.0, |bytes| (bytes as f64 / (1u64 << 30) as f64).max(1.0));
                ui.horizontal(|ui| {
                    ui.label("RAM budget").on_hover_text("Working-memory reservation for the session engine, including cached CFA, guides, direct native pairs and reconstruction. It refuses a budget too small for the required workspace.");
                    let session = self.settings.session.as_mut().expect("session controls");
                    ui.add(egui::DragValue::new(&mut session.memory_limit_gib).range(1.0..=maximum).speed(0.25).suffix(" GiB"));
                });
                ui.horizontal(|ui| { ui.label("CPU thread limit"); ui.add(egui::DragValue::new(&mut self.workers).range(1..=self.machine.maximum_workers()).speed(0.1)); });
                note(ui, "The engine bounds active workers to the RAM reservation. GPU draws this workspace.");
            });
        });
    }
}
fn section(ui: &mut egui::Ui, index: &str, name: &str, contents: impl FnOnce(&mut egui::Ui)) {
    ui.add_space(8.0);
    ui.horizontal(|ui| {
        ui.label(RichText::new(index).monospace().size(8.5).color(MUTED));
        ui.label(RichText::new(name).size(11.5).color(INK));
    });
    let (rule, _) =
        ui.allocate_exact_size(egui::vec2(ui.available_width(), 1.0), egui::Sense::hover());
    crate::theme::rule(ui.painter(), rule.left_center(), rule.right_center(), LINE);
    ui.add_space(3.0);
    contents(ui);
    ui.add_space(5.0);
}
fn optional_float(
    ui: &mut egui::Ui,
    label: &str,
    value: &mut Option<f32>,
    initial: f32,
    range: std::ops::RangeInclusive<f32>,
    help: &str,
) {
    ui.horizontal(|ui| {
        ui.label(label).on_hover_text(help);
        ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
            if let Some(number) = value {
                let clear = ui
                    .add(
                        egui::Button::new(RichText::new("Reset").size(9.0).color(MUTED))
                            .frame(false),
                    )
                    .clicked();
                ui.add(
                    egui::DragValue::new(number)
                        .range(range)
                        .speed(0.02)
                        .max_decimals(2)
                        .suffix(if label == "Exposure" { " EV" } else { "" }),
                )
                .on_hover_text(help);
                if clear {
                    *value = None;
                }
            } else if ui
                .add(
                    egui::Button::new(RichText::new("Default").size(10.0).color(MUTED))
                        .frame(false),
                )
                .on_hover_text(help)
                .clicked()
            {
                *value = Some(initial);
            }
        });
    });
}
fn optional_usize(
    ui: &mut egui::Ui,
    label: &str,
    value: &mut Option<usize>,
    initial: usize,
    range: std::ops::RangeInclusive<usize>,
    help: &str,
) {
    ui.horizontal(|ui| {
        ui.label(label).on_hover_text(help);
        ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
            if let Some(number) = value {
                let reset = ui
                    .small_button("All")
                    .on_hover_text("Use every capture")
                    .clicked();
                ui.add(egui::DragValue::new(number).range(range).speed(0.2))
                    .on_hover_text(help);
                if reset {
                    *value = None;
                }
            } else if ui.small_button("All").on_hover_text(help).clicked() {
                *value = Some(initial);
            }
        });
    });
}
fn note(ui: &mut egui::Ui, text: &str) {
    ui.label(RichText::new(text).size(9.5).color(MUTED));
}
fn right(ui: &mut egui::Ui, text: &str) {
    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
        ui.label(RichText::new(text).size(11.0).color(ACCENT));
    });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn execution_defaults_use_available_capacity_without_changing_image_settings() {
        // A 32-thread machine rejects the retired four-thread desktop default;
        // single-CPU and API-limit cases independently exercise both bounds.
        for (available, expected) in [(0, 1), (1, 1), (4, 4), (32, 32), (64, 64), (2048, 1024)] {
            let controls = Controls::for_machine(MachineResources {
                logical_processors: available,
                physical_memory_bytes: None,
            });
            assert_eq!(controls.workers, expected);
            assert_eq!(controls.settings, RenderSettings::default());
            assert!(!controls.settings.binned);
            assert_eq!(controls.settings.resampler, Resampler::CatmullRom);
            assert!(controls.settings.correct_lateral_ca);
            assert!(controls.settings.refine_lateral_ca);
            assert!(controls.exposure.is_none() && controls.gate.is_none());
        }
    }

    #[test]
    fn action_summaries_follow_manual_limits_and_output_sampling_truthfully() {
        let mut controls = Controls::for_machine(MachineResources {
            logical_processors: 32,
            physical_memory_bytes: Some(64 * 1024 * 1024 * 1024),
        });
        assert_eq!(
            controls.machine_summary(),
            "32/32 CPU threads · 64.0 GiB RAM"
        );
        assert_eq!(controls.quality_summary(), "Full resolution · 16-bit RGB");
        controls.workers = 8;
        controls.settings.binned = true;
        assert_eq!(
            controls.machine_summary(),
            "8/32 CPU threads · 64.0 GiB RAM"
        );
        assert_eq!(controls.quality_summary(), "Half-size · 16-bit RGB");
        controls.machine.physical_memory_bytes = None;
        assert_eq!(
            controls.machine_summary(),
            "8/32 CPU threads",
            "Unavailable RAM must not masquerade as zero capacity"
        );
    }

    #[test]
    fn temporal_energy_checkbox_and_reset_use_the_real_adjust_controls() {
        fn paint(
            controls: &mut Controls,
            ctx: &egui::Context,
            enabled: bool,
            time: f64,
            events: Vec<egui::Event>,
        ) -> egui::FullOutput {
            ctx.run(
                egui::RawInput {
                    screen_rect: Some(egui::Rect::from_min_size(
                        egui::Pos2::ZERO,
                        egui::vec2(300.0, 720.0),
                    )),
                    time: Some(time),
                    events,
                    ..Default::default()
                },
                |ctx| {
                    egui::CentralPanel::default().show(ctx, |ui| controls.show(ui, enabled));
                },
            )
        }
        fn label(output: &egui::FullOutput, name: &str) -> egui::Pos2 {
            output
                .shapes
                .iter()
                .find_map(|shape| match &shape.shape {
                    egui::Shape::Text(text) if text.galley.text() == name => {
                        Some(text.visual_bounding_rect().center())
                    }
                    _ => None,
                })
                .unwrap_or_else(|| panic!("missing rendered control: {name}"))
        }
        fn click(
            controls: &mut Controls,
            ctx: &egui::Context,
            enabled: bool,
            at: egui::Pos2,
            time: f64,
        ) {
            for (offset, pressed) in [(0.0, true), (0.02, false)] {
                paint(
                    controls,
                    ctx,
                    enabled,
                    time + offset,
                    vec![
                        egui::Event::PointerMoved(at),
                        egui::Event::PointerButton {
                            pos: at,
                            button: egui::PointerButton::Primary,
                            pressed,
                            modifiers: egui::Modifiers::NONE,
                        },
                    ],
                );
            }
        }
        let ctx = egui::Context::default();
        crate::theme::install(&ctx);
        let mut controls = Controls::default();
        let first = paint(&mut controls, &ctx, true, 0.0, vec![]);
        assert!(!controls.settings.temporal_energy);
        let toggle = label(&first, "Temporal detail smoothing");
        label(
            &first,
            "Experimental. May remove faint detail visible in only one capture.",
        );
        click(&mut controls, &ctx, true, toggle, 0.1);
        assert!(controls.settings.temporal_energy);
        paint(&mut controls, &ctx, false, 0.2, vec![]);
        click(&mut controls, &ctx, false, toggle, 0.3);
        assert!(
            controls.settings.temporal_energy,
            "disabled controls must not alter a running recipe"
        );
        let enabled = paint(&mut controls, &ctx, true, 0.4, vec![]);
        click(&mut controls, &ctx, true, label(&enabled, "Reset"), 0.5);
        assert_eq!(controls.settings, RenderSettings::default());
        assert!(!controls.settings.temporal_energy);
    }
}
