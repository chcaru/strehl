
#[cfg(test)]
mod pinned_white_tests {
    use super::*;

    #[test]
    fn a_photosites_colours_are_its_site_and_its_two_carried_planes() {
        assert_eq!(
            pinned_groups(SITES.len() + CARRIED_SITES.len()),
            vec![vec![0, 4, 5], vec![1, 6, 7], vec![2, 8, 9], vec![3, 10, 11]]
        );
        // Each group holds one site's three colours.
        for g in pinned_groups(12) {
            let mut colours: Vec<usize> = g.iter().map(|&s| site_channel_of(s)).collect();
            colours.sort_unstable();
            assert_eq!(colours, vec![0, 1, 2]);
        }
        // Without carried channels, the quad.
        assert_eq!(pinned_groups(4), vec![vec![0, 1, 2, 3]]);
    }

    #[test]
    fn the_shader_with_the_pinned_maximum_compiles_and_names_it() {
        let (_, decorated) = strict::compile(SHADER).expect("fold.wgsl compiles");
        assert!(decorated > 0);
        assert_eq!(
            strict::ENTRY_POINTS[Kernel::HlPinMax.index()],
            "hl_pin_max",
            "the entry point table follows the kernels"
        );
        assert_eq!(strict::ENTRY_POINTS[Kernel::HlBlend.index()], "hl_blend");
    }
}
