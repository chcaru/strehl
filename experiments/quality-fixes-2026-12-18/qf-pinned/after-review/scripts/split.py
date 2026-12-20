"""qf-pinned: build the intermediate versions of highlight-fusion.rs for the three fix commits from HEAD's file and
the final file, block by block.

    python -I split.py <head.rs> <final.rs> <out-step-2.rs> <out-step-1.rs>

step 2 (lift, the guard): the switch's doc, enum and parse; the lift value; the accessor; the CPU blend; the
switch and lift tests; the report's two `PinnedHue::White` read as `Lift` (words unchanged).
step 1 (measurements held): plus plan_for's preview rule.
step 3 (the Checks) is the final file.
"""
import sys

head = open(sys.argv[1], encoding='utf-8').read()
final = open(sys.argv[2], encoding='utf-8').read()


def block(s, a, b):
    i = s.index(a)
    j = s.index(b, i)
    return i, j


def swap(s, a, b, a2=None, b2=None):
    """Replace s's block [a, b) by final's block [a2 or a, b2 or b)."""
    i, j = block(s, a, b)
    k, m = block(final, a2 or a, b2 or b)
    return s[:i] + final[k:m] + s[j:]


s = head
s = swap(s, '/// `STREHL_HIGHLIGHT_PINNED_HUE` (lane qf-pinned', '/// The fold planes holding the colours')
s = swap(s, "/// [`PinnedHue::White`]'s value for a colour", '// ---------------------------------------------------------------------------\n// assembled samples',
         "/// [`PinnedHue::Lift`]'s value for a colour", '// ---------------------------------------------------------------------------\n// assembled samples')
s = swap(s, '    /// [`PINNED_HUE_ENV`] is `white`: the device blends', '    /// The frame was staged on the device with counts under `tag`',
         '    /// [`PINNED_HUE_ENV`] is `lift` for this frame', '    /// The frame was staged on the device with counts under `tag`')
s = swap(s, "            // Blend one site's plane from the companion's samples", '            } else if self.carry {')
s = s.replace('Ok(PinnedHue::White)', 'Ok(PinnedHue::Lift)')
s = swap(s, '    /// Lane qf-pinned: the switch reads off, white, or fails.', '    /// Each photosite group is one site',
         '    /// Lane qf-pinned: the switch reads off, lift, or fails.', '    /// Each photosite group is one site')
s = swap(s, '    /// The violet case becomes one white-balanced level in every colour;', '    #[test]\n    fn the_ramp_switches',
         '    /// `lift` on raw samples of one photosite', '    #[test]\n    fn the_ramp_switches')
assert 'PinnedHue::White' not in s and 'pinned_white(' not in s, 'white left'
open(sys.argv[3], 'w', encoding='utf-8', newline='\n').write(s)
s1 = swap(s, '    // A value the switch does not know fails the render, not the frame.', '    // The fold has come this far')
open(sys.argv[4], 'w', encoding='utf-8', newline='\n').write(s1)
# step 3 must equal final
print('step2', len(s), 'step1', len(s1), 'final', len(final))
