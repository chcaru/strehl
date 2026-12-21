"""Candidate 23: declare the 14 undeclared switches in scripts/check-defaults.py with the defaults the code
gives (read at the cited symbols on impl/qf-c23), and file the two `experiment` rows under `control`, the kind
the script counts (the partition did not sum because it has no `experiment` bucket). No code changes."""
import pathlib

P = pathlib.Path(r'C:\strehl-scratch\impl\wt\qf-c23\scripts\check-defaults.py')
s = P.read_bytes().decode('utf-8').replace('\r\n', '\n')

old_kind = 'kind="experiment",'
assert s.count(old_kind) == 2
s = s.replace(old_kind, 'kind="control",')

ENTRIES = '''
    # Declared by the integrator of candidate 23 (2026-12-20): the 14 switches the check found undeclared on
    # main of 2026-12-20, each at the default its resolving code gives. No behaviour changed.
    "STREHL_ALIGN_INFOCUS_MASK": Declared(
        kind="control",
        default="shifted (frame j's mask read where its band is; on since survey 2, A6)",
        verified="code",
        backend="pyramid",
        evidence=(
            "align-infocus.rs, the settings reader: `match var(MASK_ENV)?` -> `None | Some(\\"shifted\\") => "
            "true`, `Some(\\"same\\") => false`, anything else refused."
        ),
        note="`same` is the first build's reading, kept as a control arm (experiments/opportunities-impl-2026-12-05).",
    ),
    "STREHL_ALIGN_INFOCUS_PASSES": Declared(
        kind="control",
        default="1 (one in-focus solve)",
        verified="code",
        backend="pyramid",
        evidence=(
            "align-infocus.rs, the settings reader: `match var(PASSES_ENV)?` -> `None | Some(\\"1\\") => 1`, "
            "`Some(\\"2\\") => 2`, anything else refused."
        ),
        note="Survey 2, A5: a second solve tied the census and was not kept, for 11.6 s more. Not the default.",
    ),
    "STREHL_BAND_NOISE_SCALE": Declared(
        kind="control",
        default="off (every band keeps the noise model)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs band_noise_scale_from(): `None | Some(\\"\\" | \\"off\\") => Vec::new()`; "
            "a list multiplies band k's model by its k-th factor. CPU fold only."
        ),
        note="Survey 2, E3 apply half: refused, it raises the ground's noise power 1.29-2.46x (the ground stays black).",
    ),
    "STREHL_ENERGY_LOO": Declared(
        kind="control",
        default="off (the 5 x 5 energy keeps its centre tap)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs energy_leave_one_out(): `None | Some(\\"\\" | \\"off\\" | \\"0\\") => false`, "
            "`on` or `1` true, anything else panics. CPU fold only."
        ),
        note="Survey 2, E5: measured both ways; the subject's cross power falls with the noise. Not the default.",
    ),
    "STREHL_ENSEMBLE_N_REF": Declared(
        kind="quality",
        default="17 (on since 2026-12-05; `off` restores fixed coherence thresholds)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs ensemble_n_ref_from() with ENSEMBLE_N_REF_DEFAULT = 17.0: unset, empty or "
            "`on` gives Some(17), `off` or `0` gives None (fixed thresholds), a number sets the depth."
        ),
        note="Survey 2, E2: ground noise power 35-65 % lower in the coarse bands, subject unchanged (measured).",
    ),
    "STREHL_GROUP_CHECK_DEVICE": Declared(
        kind="control",
        default="auto (the four-shot group check runs on the device when eligible; on since 2026-12-07)",
        verified="code",
        backend="any",
        evidence=(
            "pixel-shift-cmd.rs group_check_device_from(): `None | Some(\\"\\") => "
            "Ok(GROUP_CHECK_DEVICE_DEFAULT)` (true), `auto` true, `off` false, anything else refused. "
            "Device and CPU give the same numbers bit for bit."
        ),
        note="Plan stage Q13: first renders 16-30 % faster on the GPU fold, masters identical (experiments/night-2026-12-07/q13.md).",
    ),
    "STREHL_GROUP_CHECK_PROFILE": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        evidence=(
            "strehl-gpu group-check.rs: `std::env::var_os(PROFILE_ENV).is_some()` gates the step-time lines; "
            "unset prints nothing."
        ),
        note="Prints when each device group check's steps ended.",
    ),
    "STREHL_GROUP_CHECK_VERIFY": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        evidence=(
            "pixel-shift-cmd.rs: set to 1, every device group check is also made on the CPU and compared bit for "
            "bit; a difference is fatal. Unset, no CPU check."
        ),
        note="A self-check of the device group check.",
    ),
    "STREHL_HALVES_DUMP": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd.rs dump_halves(): `let Ok(dir) = std::env::var(\\"STREHL_HALVES_DUMP\\") else { return "
            "Ok(()) }`; unset writes nothing."
        ),
        note="Writes the even and odd half-stacks for the gate's noise measurements (survey 2, E1 to E3).",
    ),
    "STREHL_NOISE_UNIT_MIN": Declared(
        kind="control",
        default="1.0 DN^2 (every render before survey 2, E1)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs noise_unit_min_from(): `None | Some(\\"\\" | \\"off\\") => "
            "NOISE_UNIT_MIN_DEFAULT` (1.0); `on` gives 1e-6; a positive number sets it."
        ),
        note="Survey 2, E1: `on` lowers coarse ground noise but narrow bright detail loses level. Not the default.",
    ),
    "STREHL_PERF_OUT": Declared(
        kind="control",
        default="unset (read by no engine code)",
        verified="code",
        evidence=(
            "Appears only in highlight-plan-journal.rs's IGNORED list, the names that do not enter the "
            "journal's fingerprint. No read site in crates/."
        ),
        note="Listed so that setting it for a measurement does not invalidate a plan journal.",
    ),
    "STREHL_THUMB_TIMING": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        evidence=(
            "strehl-edit image-thumbnail-tests.rs: an #[ignore] timing test reads it as a list of photographs; "
            "unset, the test prints that it is not set and returns. Not in a shipped binary."
        ),
        note="Times the explorer's thumbnail decode.",
    ),
    "STREHL_TIFF_COMPRESS": Declared(
        kind="control",
        default="off on the command line (uncompressed); the desktop sets `deflate` for the library",
        verified="code",
        evidence=(
            "image_out.rs compress_wanted(): NotPresent -> None, and compress_from() gives false for unset, "
            "empty or `off`, true for `deflate`, refuses anything else."
        ),
        note="Survey 2, E12: about 38 % smaller files; pixels unchanged.",
    ),
    "STREHL_UI": Declared(
        kind="control",
        default="not a switch (a line prefix)",
        verified="code",
        evidence=(
            "strehl-ui pipeline.rs: `trimmed.starts_with(\\"STREHL_UI\\")` skips such lines when parsing a "
            "child's output. No environment read."
        ),
        note="The literal is a prefix match, found by the scan's pattern.",
    ),
}
'''

end = '\n}\n\n'
i = s.index('REGISTRY: dict[str, Declared] = {')
j = s.index(end, i)
s = s[:j] + '\n' + ENTRIES.lstrip('\n').rstrip('\n').removesuffix('}').rstrip('\n') + '\n}\n\n' + s[j + len(end):]
P.write_bytes(s.replace('\n', '\r\n').encode('utf-8'))
print('declared')
