import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(1)
"""patch.py [noalone]: my attacks beside mends 2 to 5 put into the author's made stack (glint-spare.rs of my own worktree); `noalone` also switches the stand-alone test off."""
import pathlib, sys
F = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-glintlines/crates/strehl-cli/src/merge_cmd/glint-spare.rs'); s = F.read_text(encoding='utf8')
def sub(a, b, n=1):
    global s
    assert s.count(a) == n, (a, s.count(a)); s = s.replace(a, b)
sub("        Forgotten,\n    }", "        Forgotten,\n        Cyan,\n        Red14,\n        Blue,\n        Hole,\n        Shifted,\n        Slope,\n        SlopeLess,\n    }")
sub("            if wrong == Wrong::Glow && k == 6 {", """            if wrong == Wrong::Shifted && k == NEAR {
                let two = |i: usize| i / W < 60 && (LINE + 2..LINE + 4).contains(&(i % W));
                l = (0..n).map(|i| if two(i) { 2700.0 } else { 0.0 }).collect();
            }
            if matches!(wrong, Wrong::Slope | Wrong::SlopeLess) {
                let s = axial_colour::blur(&(0..n).map(|i| slope(i, wrong)).collect::<Vec<_>>(), W, H, at(FAR));
                l.iter_mut().zip(&s).for_each(|(l, s)| *l += s);
            }
            if wrong == Wrong::Glow && k == 6 {""")
sub("            if wrong == Wrong::Crumb && crumb(i) {", """            let online = (LINE..LINE + 2).contains(&(i % W)) && i / W < 60;
            let times = match wrong { Wrong::Cyan => Some((0, 0.2)), Wrong::Red14 => Some((0, 1.45)), Wrong::Blue => Some((3, 3.0)), _ => None };
            if let (Some((c, t)), true) = (times, online) {
                let of = if c == 0 { [0, 6, 8, 10] } else { [3, 5, 7, 9] };
                of.iter().for_each(|p| raw[*p][i] *= t);
            }
            if wrong == Wrong::Hole && crumb(i) {
                raw.iter_mut().for_each(|p| p[i] = 5.0);
            }
            if matches!(wrong, Wrong::Slope | Wrong::SlopeLess) {
                raw.iter_mut().for_each(|p| p[i] += slope(i, wrong));
            }
            if wrong == Wrong::Crumb && crumb(i) {""")
sub("    fn drawn(lines: bool", """    /// The line's own thing: it lies on a wide lit back, sharp in the line's shot.
    fn slope(i: usize, wrong: Wrong) -> f32 {
        let top = if wrong == Wrong::Slope { 1500.0 } else { 700.0 };
        if i / W < 60 { top * (-(((i % W) as f32 - 46.5).powi(2)) / 12.5).exp() } else { 0.0 }
    }

    #[test]
    fn attack() {
        for w in [Wrong::Cyan, Wrong::Red14, Wrong::Blue, Wrong::Hole, Wrong::Shifted, Wrong::Slope, Wrong::SlopeLess, Wrong::Red, Wrong::Crumb, Wrong::Glow, Wrong::Doubled, Wrong::Nothing] {
            both("attack", w, |_, _| ());
        }
    }

    fn drawn(lines: bool""")
sub("        ([left, small, ring], red, lump.fold(0.0, f32::max))", """        let tone = |c: usize| (0..n).filter(|i| i % W == LINE && (26..=38).contains(&(i / W))).map(|i| at(i, c) / at(i, 1)).fold((f32::MAX, 0f32), |(a, b), v| (a.min(v), b.max(v)));
        let least = (0..n).filter(|i| crumb(*i)).map(|i| at(i, 1)).fold(f32::MAX, f32::min);
        let beside = (0..n).filter(|i| i % W == LINE + 3 && (26..=38).contains(&(i / W))).map(|i| at(i, 1)).fold(0f32, f32::max);
        println!("  ATTACK {wrong:?} guard {lines}: line left {left:.2}, red/green {:.2?}, blue/green {:.2?}, least light in the crumb's place {least:.0}, most beside {beside:.0}", tone(0), tone(2));
        ([left, small, ring], red, lump.fold(0.0, f32::max))""")
if 'noalone' in sys.argv: sub("const ALONE: [f32; 2] = [0.8, 0.9];", "const ALONE: [f32; 2] = [-2.0, -1.0];")
F.write_text(s, encoding='utf8', newline='\n')
