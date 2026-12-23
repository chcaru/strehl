//! A desktop package builds `strehl` and `strehl-ui` in one cargo call, so both
//! programs get the features this crate asks of `strehl-cli`, among them
//! `temporal-energy`. This crate's tests are built with them too: what a
//! package must be able to do is asked here. `-p strehl-cli` does not show it.
use strehl_core::pyramid::{BandMerge, MergeConfig, RelativeEvidence};

#[test]
fn a_package_can_fold_with_relative_evidence() {
    let cfg = MergeConfig {
        relative_evidence: Some(RelativeEvidence::reviewed()),
        ..Default::default()
    };
    assert_eq!(BandMerge::relative_evidence_refusal(cfg, 12, 7), None);
    assert_eq!(BandMerge::new_released_refusal(cfg), None);
}
