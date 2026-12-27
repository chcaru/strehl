//! Shared, versioned development recipes. Image data remains linear f32 until export.
//! These controls are Strehl's rendering operators, not Adobe's proprietary process.

mod adaptive;
mod avif;
#[path = "avif-gainmap.rs"]
mod avif_gainmap;
mod color;
#[path = "display-region.rs"]
mod display_region;
mod dither;
mod export;
#[path = "export-pipeline.rs"]
mod export_pipeline;
#[path = "export-preset.rs"]
mod export_preset;
#[path = "export-preview.rs"]
mod export_preview;
#[path = "finish-switches.rs"]
pub mod finish_switches;
mod gamut;
#[path = "gamut-limit.rs"]
mod gamut_limit;
#[path = "ground-key.rs"]
mod ground_key;
#[path = "ground-spots.rs"]
mod ground_spots;
pub mod history;
mod icc;
mod image;
#[path = "key-areas.rs"]
mod key_areas;
mod layers;
#[path = "learned-asset.rs"]
pub mod learned_asset;
#[path = "learned-development.rs"]
pub mod learned_development;
#[path = "learned-profile.rs"]
pub mod learned_profile;
#[path = "learned-scene.rs"]
pub mod learned_scene;
#[path = "learned-scene-asset.rs"]
pub mod learned_scene_asset;
#[path = "learned-store.rs"]
pub mod learned_store;
#[path = "library-keeps.rs"]
mod library_keeps;
mod metadata;
mod neighbourhood;
mod plate;
#[path = "plate-outline.rs"]
mod plate_outline;
mod publish;
mod recipe;
mod relief;
mod resample;
#[path = "scalar-tiff.rs"]
mod scalar_tiff;
#[path = "scale-bar.rs"]
mod scale_bar;
mod sharpen;
#[path = "white-balance.rs"]
mod white_balance;
mod xmp;

#[cfg(test)]
#[path = "d1-census-tests.rs"]
mod d1_census_tests;

pub(crate) use recipe::bounded as recipe_bounded;

pub use adaptive::{
    AdaptiveChange, AdaptiveIntent, AdaptiveStatistics, AdaptiveSuggestion, HighlightDiagnosis,
    analyze_adaptive, analyze_adaptive_region, analyze_adaptive_with_parameters,
};
pub use avif::{HdrExportReport, export_hdr_avif};
pub use avif_gainmap::{GainMapDesign, GainMapReport};
pub use color::OutputColorSpace;
pub use display_region::{DisplayRegion, DisplayRegionRequest};
pub use export::{
    ExportExtras, ExportFormat, ExportReport, ExportSettings, export_image, export_image_with,
    export_image_with_coverage, export_image_with_gain_map_design, gain_map_renditions,
    png_with_marks,
};
pub use export_preset::ImagePreset;
pub use export_preview::{ExportPreview, render_export_preview};
pub use gamut::{
    GamutCensus, GamutKnee, KNEE_THRESHOLD, gamut_census, gamut_crops, gamut_lattice_step, hue_deg,
    lattice_limit,
};
pub use ground_key::{
    GROUND_SOFT_STOPS, GroundKey, ROBUST_MIN_SHARE, measure_ground_key, measure_ground_key_with,
    robust_region, seed_ground_key,
};
pub use ground_spots::{
    GROUND_SPOT_LIMIT_FRACTION, GROUND_SPOTS_FORMAT, GroundSpot, GroundSpotsFile, MAX_GROUND_SPOTS,
    SpotFinding, find_ground_spot, ground_spot_limit_px, ground_spots_path,
};
pub use image::{
    DisplayBaseline, ImageOrigin, LinearImage, highlight_shoulder, load_tiff, load_tiff_thumbnail,
    save_linear_tiff, save_sdr_tiff,
};
pub use key_areas::{
    KEY_AREA_EDGE_FRACTION, KEY_AREAS_FORMAT, KeyArea, KeyAreasFile, KeyChoice, MAX_KEY_AREAS,
    key_area_shares, key_areas_path, lost_key_choice_words,
};
pub use layers::{
    FileLight, Held, LAYER_TILE, Layer, LayerPixels, LayerPlace, MAX_LAYERS, RUN_MARKS,
    SETTINGS_WITH_DEBTS, SETTINGS_WITH_LAYERS, read_layer, run_marks, with_marks,
};
pub use library_keeps::{
    LIBRARY_KEEPS, MADE_BY_THE_BENCH, allow_layers, refuse_unless_kept, whose_word_counts,
};
pub use metadata::{CREATOR_TOOL, ExportDateTime, ExportMetadata};
pub use neighbourhood::Neighbourhood;
pub use plate::{
    PLATE_FILL, PLATE_FILL_RANGE, PLATE_FORMAT, PLATE_MAX_AREA, PLATE_MAX_SIDE, Plate, PlateFile,
    lowest_terms, plate_path, plate_size,
};
pub use plate_outline::{OutlineSource, SubjectOutline, outline_from_polygon, subject_outline};
pub use recipe::{
    AdaptiveParameters, AdaptiveToneRange, Adjustments, Backdrop, BackdropKey, Crop,
    DevelopmentRecipe, GLINT_BODY_CAP, GLINTS_RANGE, HdrSettings, Heal, MAX_HEALS,
    MAX_RECIPE_STROKE_POINTS, MAX_SPATIAL_TREATMENTS, MAX_STROKE_POINTS, PreparedRecipe,
    PreparedShape, RegionAdjustment, RegionShape, ScaleBar, ScaleBarCorner, ScaleBarStyle,
    SourceRange, SpatialTreatment,
};
pub use relief::{
    EDGE_STOPS, HOLD_FROM, HOLD_TOLERANCE, MATTE_LIGHT, RELIEF_FORMAT, RELIEF_MAX, RELIEF_RANGE,
    RELIEF_REFERENCE, ReliefFile, ReliefReport, relief_beta, relief_builds, relief_content_hash,
    relief_gain, relief_llf, relief_path, relief_set_hold_from_for_evidence, relief_want,
};
pub use resample::{Resize, ResizeFilter};
pub use scalar_tiff::{ScalarImage, ScalarSamples, read_scalar_tiff};
pub use scale_bar::{ScaleBarReport, scale_bar_font};
pub use sharpen::OutputSharpening;
pub use white_balance::{WhiteBalancePick, white_balance_from_neutral};
pub use xmp::{XmpImport, import_xmp};
