//! Native, event-driven desktop shell. The existing CLI owns all RAW processing.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

// The engine's allocator (this executable re-runs itself as the engine).
#[global_allocator]
static GLOBAL: strehl_cli::EngineAllocator = strehl_cli::ENGINE_ALLOCATOR;

mod activity;
#[path = "activity-queue.rs"]
mod activity_queue;
#[path = "activity-tray.rs"]
mod activity_tray;
#[path = "agent-interface.rs"]
mod agent_interface;
mod app;
mod attention;
#[path = "bracket-browser.rs"]
mod bracket_browser;
#[path = "camera-metadata.rs"]
mod camera_metadata;
#[path = "capture-aids.rs"]
mod capture_aids;
#[path = "capture-axis.rs"]
#[cfg(test)]
mod capture_axis;
#[path = "capture-checks.rs"]
mod capture_checks;
#[path = "capture-client.rs"]
mod capture_client;
#[path = "capture-workspace.rs"]
mod capture_workspace;
#[path = "command-palette.rs"]
mod command_palette;
mod controls;
#[path = "core-sample.rs"]
mod core_sample;
#[path = "depth-rail.rs"]
mod depth_rail;
#[path = "depth-signature.rs"]
mod depth_signature;
#[path = "develop-presets.rs"]
mod develop_presets;
#[path = "develop-station.rs"]
mod develop_station;
#[path = "development-job.rs"]
mod development_job;
#[path = "display-path.rs"]
mod display_path;
#[path = "draft-preview.rs"]
mod draft_preview;
#[path = "edit-workspace.rs"]
mod edit_workspace;
mod engine;
#[path = "evidence-file.rs"]
mod evidence_file;
#[path = "export-presets.rs"]
mod export_presets;
#[path = "export-station.rs"]
mod export_station;
#[path = "filmstrip.rs"]
mod filmstrip;
#[path = "frame-trace.rs"]
mod frame_trace;
#[path = "gain-map-marks.rs"]
mod gain_map_marks;
#[path = "hdr-display.rs"]
mod hdr_display;
#[path = "image-gesture.rs"]
mod image_gesture;
mod jobs;
#[path = "library-delete.rs"]
mod library_delete;
#[path = "library-menu.rs"]
mod library_menu;
#[path = "library-paint.rs"]
mod library_paint;
#[path = "library-previews.rs"]
mod library_previews;
#[path = "library-station.rs"]
mod library_station;
mod notices;
#[path = "photo-coverage.rs"]
mod photo_coverage;
#[path = "photo-viewport.rs"]
mod photo_viewport;
mod pipeline;
#[path = "plane-lens.rs"]
mod plane_lens;
mod preview;
#[path = "process-admission-regions.rs"]
mod process_admission_regions;
#[path = "process-balance.rs"]
mod process_balance;
#[path = "process-contribution.rs"]
mod process_contribution;
#[path = "process-fingerprint.rs"]
mod process_fingerprint;
#[path = "process-journey.rs"]
mod process_journey;
#[path = "process-ledger.rs"]
mod process_ledger;
#[path = "process-navigator.rs"]
mod process_navigator;
#[path = "process-network.rs"]
mod process_network;
#[path = "process-output-space.rs"]
mod process_output_space;
#[path = "process-participation.rs"]
mod process_participation;
#[path = "process-provenance.rs"]
mod process_provenance;
#[path = "process-region-probe.rs"]
mod process_region_probe;
#[path = "process-result.rs"]
mod process_result;
#[path = "process-revision.rs"]
mod process_revision;
#[path = "process-revision-view.rs"]
mod process_revision_view;
#[path = "process-sample-glyphs.rs"]
mod process_sample_glyphs;
#[path = "process-scales.rs"]
mod process_scales;
#[path = "process-space.rs"]
mod process_space;
#[path = "process-theater.rs"]
mod process_theater;
#[path = "processing-view.rs"]
mod processing_view;
#[path = "project-explorer.rs"]
mod project_explorer;
#[path = "region-provenance.rs"]
mod region_provenance;
#[path = "render-eta.rs"]
mod render_eta;
#[path = "render-failure.rs"]
mod render_failure;
#[path = "reveal-path.rs"]
mod reveal_path;
#[path = "rig-log.rs"]
mod rig_log;
#[path = "rig-status.rs"]
mod rig_status;
#[path = "run-events.rs"]
mod run_events;
#[path = "run-record.rs"]
mod run_record;
#[path = "session-diagnostics.rs"]
mod session_diagnostics;
#[path = "session-import.rs"]
mod session_import;
#[path = "session-workspace.rs"]
mod session_workspace;
#[path = "source-browser.rs"]
mod source_browser;
#[path = "source-preview.rs"]
mod source_preview;
#[cfg(test)]
#[path = "stack-flow-tests.rs"]
mod stack_flow_tests;
#[path = "stack-map.rs"]
mod stack_map;
#[cfg(test)]
#[path = "stack-parts-perf-tests.rs"]
mod stack_parts_perf_tests;
#[path = "studio-fonts.rs"]
mod studio_fonts;
#[path = "studio-preferences.rs"]
mod studio_preferences;
#[path = "studio-theme.rs"]
mod studio_theme;
#[path = "studio-widgets.rs"]
mod studio_widgets;
#[path = "subject-page.rs"]
mod subject_page;
mod theme;
#[path = "ui-icon.rs"]
mod ui_icon;
mod viewer;
#[path = "window-chrome.rs"]
mod window_chrome;
#[cfg(windows)]
#[path = "window-native.rs"]
mod window_native;
mod workbench;
#[path = "workspace-history.rs"]
mod workspace_history;
#[path = "workspace-icons.rs"]
mod workspace_icons;
#[path = "workspace-layout.rs"]
mod workspace_layout;

use std::path::PathBuf;

#[derive(Default)]
pub struct LaunchOptions {
    pub source: Option<PathBuf>,
    pub open_run: Option<PathBuf>,
    pub browse: Option<PathBuf>,
    pub preview: Option<PathBuf>,
    pub engine: Option<PathBuf>,
    pub screenshot: Option<PathBuf>,
    pub screenshot_hover: Option<[f32; 2]>,
    pub screenshot_ranges: Option<Vec<[usize; 2]>>,
    pub diagnostic_map: Option<String>,
    pub diagnostic_opacity: Option<f32>,
    pub diagnostic_sample: Option<[f32; 2]>,
    pub photo_zoom: Option<f32>,
    pub photo_center: Option<[f32; 2]>,
    /// Develop/Export: screen pixels per photograph pixel (1 is 100 %).
    pub photo_scale: Option<f32>,
    pub size: Option<[f32; 2]>,
    pub activity_log: Option<PathBuf>,
    pub draft: bool,
    pub reveal_at_ms: Option<f64>,
    pub workbench: Option<workbench::WorkbenchMode>,
    pub probe_at: Option<[f32; 2]>,
    pub process: bool,
    pub edit: bool,
    pub export: bool,
    pub projects: bool,
    pub capture: bool,
    pub capture_settings: Option<PathBuf>,
    pub agent: bool,
    pub headless: bool,
    pub offscreen: bool,
    pub metadata: bool,
    pub agent_session_out: Option<PathBuf>,
    pub agent_grants: Vec<PathBuf>,
    pub catalog: Option<PathBuf>,
    pub output_directory: Option<PathBuf>,
    /// `--route`: the Studio 2 station (and room) to open.
    pub(crate) route: Option<app::studio_route::LaunchRoute>,
    /// `--route subject:<name or id>`: which subject.
    pub(crate) route_subject: Option<String>,
    /// `--overlay projects|activity|agent|palette|preferences|library-*|subject-*`:
    /// open a drawer, the command palette, Preferences, or a Library menu,
    /// selection or delete confirmation over the route (offscreen checks).
    pub(crate) overlay: Option<String>,
    /// `--theme`: Graphite, Instrument or Lightbox for this session only.
    pub(crate) theme: Option<studio_theme::ThemeName>,
    /// `--plane-hold N`: the Stack station holds plane N (from 1) once open.
    pub(crate) plane_hold: Option<usize>,
    /// `--depth-brush`: Develop opens with the depth brush out (offscreen
    /// checks of the rail it shares with the Stack station).
    pub(crate) depth_brush: bool,
    /// `--clear-to-ground`: Develop opens with the Heal tool in its "Clear to
    /// ground" mode, its cleared dust dots ruled (offscreen checks).
    pub(crate) clear_to_ground: bool,
    /// `--crop-tool open|head|other-head|turning=DEG`: Develop opens with crop
    /// and straighten out; with an end of the subject turned up; or as it
    /// looks while the photograph is being turned (offscreen checks: the
    /// screenshot path cannot click or drag).
    pub(crate) crop_tool: Option<develop_station::plate::CropLaunch>,
    /// `--develop-split F`: Develop opens in the before/after split view with
    /// the line at F (0 to 1) of the visible photograph (offscreen checks;
    /// the screenshot path cannot drag).
    pub(crate) develop_split: Option<f32>,
    /// `--capture-fixture plan|flight|glance` (`plan+rig`, `plan+guide`,
    /// `plan+schedule`... with a panel open; `flight+long`, a 6,000-plane
    /// stack; `flight+done`, the review once it ended; `flight+show`, a
    /// try's RAW from the feed; `flight+retakes` and `flight+retakes-done`,
    /// retakes by hand and a run of one-shot planes): the Capture station from a fabricated
    /// state (offscreen checks); nothing reaches a camera.
    pub(crate) capture_fixture: Option<String>,
    /// `--capture-rail-view LO-HI`: the Capture station's depth rail opens
    /// zoomed to focus units LO to HI (offscreen checks of the rail's scale).
    pub(crate) capture_rail_view: Option<(u16, u16)>,
    /// `--input-script JSON` with `--frame-trace OUT.json` (U63): once the
    /// workspace is ready, play the script's scrub, zoom and pan into egui's
    /// input, write per-frame stage times, then take the screenshot.
    pub(crate) input_script: Option<PathBuf>,
    pub(crate) frame_trace: Option<PathBuf>,
}

fn parse_screenshot_ranges(value: &str) -> Option<Vec<[usize; 2]>> {
    let mut ranges = Vec::new();
    for range in value.split(',') {
        if ranges.len() == 8 {
            return None;
        }
        let (start, end) = range.split_once('-')?;
        let start = start.parse::<usize>().ok()?.checked_sub(1)?;
        let end = end.parse::<usize>().ok()?.checked_sub(1)?;
        if start > end {
            return None;
        }
        ranges.push([start, end]);
    }
    Some(ranges)
}

fn main() -> eframe::Result {
    // C8: the hold watchdog, a detached helper the capture desktop starts
    // before it applies a hold; it releases the hold if this process dies.
    if std::env::args_os()
        .nth(1)
        .is_some_and(|a| a == strehl_capture::hold::WATCHDOG_ARG)
    {
        let rest: Vec<_> = std::env::args_os().skip(2).collect();
        std::process::exit(strehl_capture::hold::watchdog_main(&rest));
    }
    if std::env::args_os()
        .nth(1)
        .is_some_and(|a| a == "--capture-receiver")
    {
        let args: Vec<_> = std::env::args_os().skip(2).collect();
        // Session-hold round 2: `--capture-settings PATH` names the desktop's
        // Capture settings, whose hold records the receiver sweeps once it
        // has its port. Round 3 (the review's R2): without it, only the
        // default receiver (its config the default file, as the PC starts it
        // at log-on) sweeps the default desktop's records; any other receiver
        // sweeps nothing ([`capture_client::receiver_sweep_records`]).
        let settings = match args.len() {
            2 => Some(None),
            4 if args[2] == "--capture-settings" => Some(Some(PathBuf::from(&args[3]))),
            _ => None,
        };
        let Some(settings) = settings.filter(|_| args[0] == "--config") else {
            eprintln!(
                "Usage: Strehl --capture-receiver --config receiver.json [--capture-settings capture.json]"
            );
            std::process::exit(2);
        };
        let records = capture_client::receiver_sweep_records(
            std::path::Path::new(&args[1]),
            settings.as_deref(),
            &capture_client::Config::default().receiver_config,
            &capture_client::default_path(),
        );
        if records.is_none() {
            eprintln!(
                "Receiver: not the default receiver and no --capture-settings: no hold records swept"
            );
        }
        if let Err(error) =
            strehl_capture::receiver_service::run_sweeping(PathBuf::from(&args[1]), records)
        {
            eprintln!("Receiver: {error:#}");
            std::process::exit(1);
        }
        return Ok(());
    }
    if let Some(code) = agent_interface::run_control_from_args() {
        std::process::exit(code);
    }
    if let Some(code) = agent_interface::run_mcp_from_args() {
        std::process::exit(code);
    }
    if let Some(code) = engine::run_worker() {
        std::process::exit(code);
    }
    let mut launch = LaunchOptions::default();
    let mut args = std::env::args_os().skip(1);
    while let Some(arg) = args.next() {
        if arg == "--capture" {
            launch.capture = true;
            continue;
        }
        if arg == "--capture-settings" {
            launch.capture_settings = args.next().map(PathBuf::from);
            if launch.capture_settings.is_none() {
                eprintln!("--capture-settings requires a local JSON path");
                std::process::exit(2);
            }
            continue;
        }
        if arg == "--edit" {
            launch.edit = true;
            continue;
        }
        if arg == "--export" {
            launch.export = true;
            continue;
        }
        if arg == "--projects" {
            launch.projects = true;
            continue;
        }
        if arg == "--metadata" {
            launch.metadata = true;
            continue;
        }
        if arg == "--offscreen-screenshot" {
            launch.offscreen = true;
            launch.screenshot = args.next().map(PathBuf::from);
            if launch.screenshot.is_none() {
                eprintln!("--offscreen-screenshot requires a PNG path");
                std::process::exit(2);
            }
            continue;
        }
        if arg == "--headless" {
            launch.headless = true;
            launch.agent = true;
            continue;
        }
        if arg == "--agent-grant" {
            let Some(path) = args.next().map(PathBuf::from) else {
                eprintln!("Missing directory for --agent-grant");
                std::process::exit(2);
            };
            launch.agent_grants.push(path);
            continue;
        }
        if arg == "--agent" {
            launch.agent = true;
            continue;
        }
        if arg == "--process" {
            launch.process = true;
            continue;
        }
        if arg == "--space" {
            eprintln!(
                "The experimental 3D viewer has been retired. Open the process workspace instead."
            );
            std::process::exit(2);
        }
        if arg == "--diagnostic-map" {
            launch.diagnostic_map = args.next().and_then(|v| v.to_str().map(str::to_owned));
            if !launch.diagnostic_map.as_ref().is_some_and(|v| {
                !v.trim().is_empty() && v.len() <= 256 && !v.chars().any(char::is_control)
            }) {
                eprintln!("Use --diagnostic-map with an exact saved diagnostic label");
                std::process::exit(2);
            }
            continue;
        }
        if arg == "--diagnostic-opacity" || arg == "--photo-zoom" {
            let value = args
                .next()
                .and_then(|v| v.to_str().and_then(|v| v.parse::<f32>().ok()));
            let bounds = if arg == "--photo-zoom" {
                1.0..=8.0
            } else {
                0.0..=1.0
            };
            if !value.is_some_and(|v| v.is_finite() && bounds.contains(&v)) {
                eprintln!("Invalid normalized diagnostic opacity or photo zoom (1..8)");
                std::process::exit(2);
            }
            if arg == "--photo-zoom" {
                launch.photo_zoom = value;
            } else {
                launch.diagnostic_opacity = value;
            }
            continue;
        }
        if arg == "--photo-scale" {
            let value = args
                .next()
                .and_then(|v| v.to_str().and_then(|v| v.parse::<f32>().ok()));
            if !value.is_some_and(|v| v.is_finite() && (0.01..=64.0).contains(&v)) {
                eprintln!("Use --photo-scale with screen pixels per photograph pixel (0.01..64)");
                std::process::exit(2);
            }
            launch.photo_scale = value;
            continue;
        }
        if arg == "--diagnostic-sample" || arg == "--photo-center" {
            let point = args.next().and_then(|v| {
                v.to_str()
                    .and_then(|v| v.split_once(','))
                    .and_then(|(x, y)| Some([x.parse::<f32>().ok()?, y.parse::<f32>().ok()?]))
            });
            if !point.is_some_and(|p| p.iter().all(|v| v.is_finite() && (0.0..=1.0).contains(v))) {
                eprintln!("Use normalized X,Y coordinates");
                std::process::exit(2);
            }
            if arg == "--photo-center" {
                launch.photo_center = point;
            } else {
                launch.diagnostic_sample = point;
            }
            continue;
        }
        if arg == "--screenshot-ranges" {
            launch.screenshot_ranges = args
                .next()
                .and_then(|value| value.to_str().and_then(parse_screenshot_ranges));
            if launch.screenshot_ranges.is_none() {
                eprintln!(
                    "Use --screenshot-ranges START-END[,START-END] with 1 to 8 inclusive, one-based capture ranges"
                );
                std::process::exit(2);
            }
            continue;
        }
        if arg == "--probe-at" || arg == "--screenshot-hover" {
            let point = args.next().and_then(|s| {
                s.to_str().and_then(|s| {
                    let (x, y) = s.split_once(',')?;
                    Some([x.parse::<f32>().ok()?, y.parse::<f32>().ok()?])
                })
            });
            if !point.is_some_and(|point| {
                point
                    .iter()
                    .all(|v| v.is_finite() && (0.0..=1.0).contains(v))
            }) {
                eprintln!(
                    "Use {} X,Y with normalized coordinates from 0 to 1",
                    arg.to_string_lossy()
                );
                std::process::exit(2);
            }
            if arg == "--screenshot-hover" {
                launch.screenshot_hover = point;
            } else {
                launch.probe_at = point;
            }
            continue;
        }
        if arg == "--workbench" {
            launch.workbench = match args
                .next()
                .and_then(|s| s.to_str().map(str::to_owned))
                .as_deref()
            {
                Some("probe") => Some(workbench::WorkbenchMode::Probe),
                Some("compare") => Some(workbench::WorkbenchMode::Compare),
                _ => {
                    eprintln!("Use --workbench probe|compare");
                    std::process::exit(2);
                }
            };
            continue;
        }
        if arg == "--reveal-at" {
            launch.reveal_at_ms = args
                .next()
                .and_then(|s| s.to_str().and_then(|s| s.parse::<f64>().ok()));
            if !launch
                .reveal_at_ms
                .is_some_and(|value| value.is_finite() && (0.0..=5000.0).contains(&value))
            {
                eprintln!("Use --reveal-at MILLISECONDS (0 to 5000)");
                std::process::exit(2);
            }
            continue;
        }
        if arg == "--draft" {
            launch.draft = true;
            continue;
        }
        if arg == "--route" {
            let value = args.next().and_then(|v| v.to_str().map(str::to_owned));
            let (name, subject) = match value.as_deref().map(|v| v.split_once(':')) {
                Some(Some((name, subject))) => (Some(name.to_owned()), Some(subject.to_owned())),
                _ => (value, None),
            };
            launch.route = name
                .as_deref()
                .and_then(app::studio_route::LaunchRoute::parse)
                .filter(|route| {
                    subject.is_none() || *route == app::studio_route::LaunchRoute::Subject
                });
            launch.route_subject = subject;
            if launch.route.is_none() {
                eprintln!("Use --route {}", app::studio_route::LaunchRoute::NAMES);
                std::process::exit(2);
            }
            continue;
        }
        if arg == "--overlay" {
            launch.overlay = args.next().and_then(|v| v.to_str().map(str::to_owned));
            if !launch.overlay.as_deref().is_some_and(|v| {
                matches!(
                    v,
                    "projects"
                        | "activity"
                        | "agent"
                        | "palette"
                        | "preferences"
                        | "library-menu"
                        | "library-menu-move"
                        | "library-select"
                        | "library-list"
                        | "library-delete"
                        | "library-delete-sources"
                        | "library-delete-confirm"
                        | "subject-menu"
                        | "subject-menu-move"
                        | "subject-select"
                        | "library-new-menu"
                        | "library-new-subject"
                        | "library-new-subject-taken"
                        | "subject-move"
                        | "subject-new-subject"
                        | "develop-save-version"
                        | "develop-key-area"
                        | "develop-key-marks"
                        | "develop-lasso"
                        | "develop-steps"
                        | "export-hdr"
                        | "export-result"
                        | "export-words"
                        | "export-words-off"
                )
            }) {
                eprintln!(
                    "Use --overlay projects|activity|agent|palette|preferences|library-menu|\
                     library-menu-move|library-select|library-list|library-delete|\
                     library-delete-sources|library-delete-confirm|subject-menu|\
                     subject-menu-move|subject-select|library-new-menu|library-new-subject|\
                     library-new-subject-taken|subject-move|subject-new-subject|\
                     develop-save-version|develop-key-area|develop-key-marks|develop-lasso|\
                     develop-steps|\
                     export-hdr|export-result|export-words|export-words-off"
                );
                std::process::exit(2);
            }
            continue;
        }
        if arg == "--depth-brush" {
            launch.depth_brush = true;
            continue;
        }
        if arg == "--clear-to-ground" {
            launch.clear_to_ground = true;
            continue;
        }
        if arg == "--crop-tool" {
            launch.crop_tool = args.next().and_then(|v| {
                v.to_str()
                    .and_then(develop_station::plate::CropLaunch::parse)
            });
            if launch.crop_tool.is_none() {
                eprintln!("Use --crop-tool open|head|other-head|turning=DEG");
                std::process::exit(2);
            }
            continue;
        }
        if arg == "--develop-split" {
            launch.develop_split = args
                .next()
                .and_then(|v| v.to_str().and_then(|v| v.parse::<f32>().ok()))
                .filter(|v| v.is_finite() && (0.0..=1.0).contains(v));
            if launch.develop_split.is_none() {
                eprintln!("Use --develop-split F (where the line sits, 0 to 1)");
                std::process::exit(2);
            }
            continue;
        }
        if arg == "--plane-hold" {
            launch.plane_hold = args
                .next()
                .and_then(|v| v.to_str().and_then(|v| v.parse().ok()))
                .filter(|&plane: &usize| plane > 0);
            if launch.plane_hold.is_none() {
                eprintln!("Use --plane-hold N (a plane number, from 1)");
                std::process::exit(2);
            }
            continue;
        }
        if arg == "--capture-fixture" {
            launch.capture_fixture = args.next().and_then(|v| v.to_str().map(str::to_owned));
            if !launch
                .capture_fixture
                .as_deref()
                .is_some_and(|v| matches!(v.split('+').next(), Some("plan" | "flight" | "glance")))
            {
                eprintln!("Use --capture-fixture plan|flight|glance");
                std::process::exit(2);
            }
            continue;
        }
        if arg == "--capture-rail-view" {
            launch.capture_rail_view = args
                .next()
                .and_then(|v| v.to_str().map(str::to_owned))
                .and_then(|v| {
                    let (lo, hi) = v.split_once('-')?;
                    Some((lo.parse::<u16>().ok()?, hi.parse::<u16>().ok()?))
                })
                .filter(|(lo, hi)| lo < hi);
            if launch.capture_rail_view.is_none() {
                eprintln!("Use --capture-rail-view LO-HI (focus units, LO below HI)");
                std::process::exit(2);
            }
            continue;
        }
        if arg == "--theme" {
            let value = args.next().and_then(|v| v.to_str().map(str::to_owned));
            launch.theme = value.as_deref().and_then(studio_theme::ThemeName::parse);
            if launch.theme.is_none() {
                eprintln!("Use --theme graphite|instrument|lightbox");
                std::process::exit(2);
            }
            continue;
        }
        if arg == "--size" {
            let value = args.next().and_then(|s| s.to_str().map(str::to_owned));
            launch.size = value.and_then(|s| {
                let (w, h) = s.split_once('x')?;
                Some([w.parse().ok()?, h.parse().ok()?])
            });
            if !launch.size.is_some_and(|s| {
                s.iter()
                    .all(|v| v.is_finite() && *v >= 600.0 && *v <= 4000.0)
            }) {
                eprintln!("Use --size WIDTHxHEIGHT");
                std::process::exit(2);
            }
            continue;
        }
        let value = match arg.to_str() {
            Some("--agent-session-out") => &mut launch.agent_session_out,
            Some("--catalog") => &mut launch.catalog,
            Some("--output-dir") => &mut launch.output_directory,
            Some("--source") => &mut launch.source,
            Some("--open-run") => &mut launch.open_run,
            Some("--browse") => &mut launch.browse,
            Some("--preview") => &mut launch.preview,
            Some("--engine") => &mut launch.engine,
            Some("--screenshot") => &mut launch.screenshot,
            Some("--activity-log") => &mut launch.activity_log,
            Some("--input-script") => &mut launch.input_script,
            Some("--frame-trace") => &mut launch.frame_trace,
            _ => {
                eprintln!(
                    "Usage: Strehl [--source DIR] [--open-run DIR] [--browse DIR] [--preview IMAGE] [--engine EXE] [--process] [--edit | --export | --projects] [--route library|subject|capture|stack|engine|develop|export] [--theme graphite|instrument|lightbox] [--agent | --headless --agent-session-out JSON] [--agent-grant DIR] [--catalog JSON] [--output-dir DIR] [--screenshot PNG [--input-script JSON --frame-trace OUT.json]]\n       Strehl --control --session SESSION_JSON [--request JSON_FILE|-]"
                );
                std::process::exit(2);
            }
        };
        *value = args.next().map(PathBuf::from);
        if value.is_none() {
            eprintln!("Missing value for {}", arg.to_string_lossy());
            std::process::exit(2);
        }
    }
    if launch.reveal_at_ms.is_some() && (launch.screenshot.is_none() || launch.source.is_none()) {
        eprintln!("--reveal-at requires --source and --screenshot for GPU transition inspection");
        std::process::exit(2);
    }
    if launch.screenshot_hover.is_some() && launch.screenshot.is_none() {
        eprintln!("--screenshot-hover requires --screenshot; it never moves the desktop pointer");
        std::process::exit(2);
    }
    if launch.input_script.is_some() != launch.frame_trace.is_some()
        || (launch.frame_trace.is_some() && (launch.screenshot.is_none() || launch.headless))
    {
        eprintln!(
            "--input-script and --frame-trace go together, with --screenshot or --offscreen-screenshot (the trace runs before the capture)"
        );
        std::process::exit(2);
    }
    if launch.screenshot_ranges.is_some() && launch.screenshot.is_none() {
        eprintln!("--screenshot-ranges requires --screenshot");
        std::process::exit(2);
    }
    if let Err(error) = app::validate_automation_launch(&mut launch) {
        eprintln!("{error:#}");
        std::process::exit(2);
    }
    if launch.offscreen {
        match app::run_offscreen(launch) {
            Ok(()) => return Ok(()),
            Err(error) => {
                eprintln!("Strehl offscreen: {error:#}");
                std::process::exit(1);
            }
        }
    }
    if launch.headless {
        match app::run_headless(launch) {
            Ok(()) => return Ok(()),
            Err(error) => {
                eprintln!("Strehl headless: {error:#}");
                std::process::exit(1);
            }
        }
    }
    // Open where the window was last closed (U55), unless the launch asks
    // for a size (automation and screenshots) or that place is on no display.
    let place = launch
        .size
        .is_none()
        .then(|| {
            studio_preferences::startup_window(
                launch
                    .catalog
                    .clone()
                    .or_else(workspace_history::default_path)
                    .as_deref(),
            )
        })
        .flatten();
    let mut viewport = eframe::egui::ViewportBuilder::default()
        .with_inner_size(launch.size.unwrap_or_else(|| {
            place.map_or(studio_preferences::WINDOW_DEFAULT, |p| [p.width, p.height])
        }))
        .with_min_inner_size(studio_preferences::WINDOW_MIN)
        .with_decorations(false)
        .with_icon(ui_icon::application_icon())
        .with_title("Strehl");
    if let Some(place) = place {
        viewport = viewport
            .with_position([place.x, place.y])
            .with_maximized(place.maximized);
    }
    // Keep at most one presentation in flight: camera inspection should
    // follow the newest pointer position without a queue of stale views.
    let mut wgpu_options = hdr_display::configuration();
    if launch.frame_trace.is_some() {
        wgpu_options.paint_observer = Some(frame_trace::painter_observer());
    }
    let options = eframe::NativeOptions {
        viewport,
        renderer: eframe::Renderer::Wgpu,
        wgpu_options,
        ..Default::default()
    };
    eframe::run_native(
        "Strehl",
        options,
        Box::new(move |cc| Ok(Box::new(app::StrehlApp::new(cc, launch)))),
    )
}

#[cfg(test)]
mod launch_tests {
    use super::parse_screenshot_ranges;

    #[test]
    fn screenshot_ranges_are_one_based_inclusive_and_bounded() {
        assert_eq!(
            parse_screenshot_ranges("20-55,80-115"),
            Some(vec![[19, 54], [79, 114]])
        );
        assert_eq!(parse_screenshot_ranges("1-1"), Some(vec![[0, 0]]));
        assert_eq!(
            parse_screenshot_ranges("1-1,2-2,3-3,4-4,5-5,6-6,7-7,8-8")
                .unwrap()
                .len(),
            8
        );
        for invalid in [
            "",
            "0-1",
            "1-0",
            "55-20",
            "1",
            "1-2,",
            "1-2-3",
            "-1-2",
            "1-1,2-2,3-3,4-4,5-5,6-6,7-7,8-8,9-9",
        ] {
            assert!(parse_screenshot_ranges(invalid).is_none(), "{invalid}");
        }
        let overflow = format!("1-{}0", usize::MAX);
        assert!(parse_screenshot_ranges(&overflow).is_none());
    }
}
