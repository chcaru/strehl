"""qf-pinned-auto: the separate last commit that makes `auto` the default of STREHL_HIGHLIGHT_PINNED_HUE.
Run from the worktree root: python -I make-default.py"""
import pathlib

p = pathlib.Path('crates/strehl-cli/src/highlight-fusion.rs')
s = p.read_text(encoding='utf-8')


def rep(a, b):
    global s
    assert s.count(a) == 1, a[:80]
    s = s.replace(a, b)


rep('''pub(crate) enum PinnedHue {
    #[default]
    Off,
    Lift,''', '''pub(crate) enum PinnedHue {
    Off,
    Lift,''')
rep('''    /// [`PINNED_HUE_ENV`]`=auto`: lift on the frames whose companion is
    /// clipped ([`auto_choice`]); a frame's fusion holds `Off` or `Lift`.
    Auto,''', '''    /// [`PINNED_HUE_ENV`]`=auto`, the default (lane qf-pinned-auto, on the
    /// owner's yes): lift on the frames whose companion is clipped
    /// ([`auto_choice`]); a frame's fusion holds `Off` or `Lift`.
    #[default]
    Auto,''')
rep('''        None | Some("") | Some("off") => Ok(PinnedHue::Off),
        Some("lift") => Ok(PinnedHue::Lift),
        Some("auto") => Ok(PinnedHue::Auto),''', '''        // The default is `auto`; `off` gives the render of before.
        None | Some("") | Some("auto") => Ok(PinnedHue::Auto),
        Some("off") => Ok(PinnedHue::Off),
        Some("lift") => Ok(PinnedHue::Lift),''')
rep('''/// colour's own companion sample, as before (byte-identical). `lift`: at a''', '''/// colour's own companion sample, as before (byte-identical); since lane
/// qf-pinned-auto's default commit, unset or empty is `auto`. `lift`: at a''')
# tests
rep('''        assert_eq!(parse_pinned_hue(None), Ok(PinnedHue::Off));
        assert_eq!(parse_pinned_hue(Some("")), Ok(PinnedHue::Off));
        assert_eq!(parse_pinned_hue(Some("off")), Ok(PinnedHue::Off));''', '''        assert_eq!(parse_pinned_hue(None), Ok(PinnedHue::Auto), "the default is auto");
        assert_eq!(parse_pinned_hue(Some("")), Ok(PinnedHue::Auto));
        assert_eq!(parse_pinned_hue(Some("off")), Ok(PinnedHue::Off));''')
rep('''        assert_eq!(PinnedHue::default(), PinnedHue::Off);''', '''        assert_eq!(PinnedHue::default(), PinnedHue::Auto);''')
p.write_text(s, encoding='utf-8')

q = pathlib.Path('scripts/check-defaults.py')
t = q.read_text(encoding='utf-8')
a = '''        default="off (each colour blends its own companion sample, as before)",'''
assert t.count(a) == 1
t = t.replace(a, '''        default="auto (a fused frame lifts only when its companion holds 256 photosites at its pin; "
        "`off` gives the render of before)",''')
a = '''        note="Lane qf-pinned (quality fixes of 2026-12-18, Q17): violet inside white where every rung pins; off.",'''
assert t.count(a) == 1
t = t.replace(a, '''        note="Lane qf-pinned (quality fixes of 2026-12-18, Q17): violet inside white where every rung pins; "
        "default auto since lane qf-pinned-auto's default commit (the owner's yes).",''')
q.write_text(t, encoding='utf-8')
print('ok')
