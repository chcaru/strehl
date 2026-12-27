//! `STREHL_RESTORE_FROM`: a whole render, or a finished window, takes the
//! restoration that another render of the same stack designed, in place of
//! designing its own. Off by default; not timed.
//!
//! # Why
//!
//! A whole render designs its kernels from its own merge (`optical_restore::restore`),
//! so two renders of one stack under different merge switches get two sets. Then
//! they differ also where their merges do not. On the green scarab the set of the
//! second render moved 99 % of a window's px by up to 0.0009 of white
//! (`experiments/quality-fixes-2026-12-18/qf-scarabglints.md`, parts 8 to 10).
//!
//! With one set for both, two whole renders still differ a little everywhere: each
//! measures the subject's level for its own glint layer. On that beetle it was 83.9 and
//! 80.0, which moves 1.9 % of the px, by at most 0.0016 of white.
//!
//! # The file
//!
//! The record that a fill leaves beside its window, `finish.json`, or the one that a
//! whole render leaves beside its linear master, `<master>.finish.json`: both are
//! `window-finish.rs`'s `Record`. Only its kernels are taken. The noise gate, the
//! glints and the subject's level stay those of the render that runs.
//!
//! # What it does not do
//!
//! The render still measures: the depth map, the half-stacks and the reference
//! tiles are made as ever and not used, so that its merge keeps its bytes. That
//! work is what a timing would have to take out first (rule 51).
use super::*;
use optical_restore::{KernelSet, Outcome};
use std::sync::OnceLock;

pub(crate) const ENV: &str = "STREHL_RESTORE_FROM";

/// A restoration read from a file.
#[derive(Clone)]
pub(super) struct Taken {
    pub kernels: KernelSet,
    pub file: PathBuf,
    /// SHA-256 of the file.
    pub sha: String,
    /// Whose numbers they are, in the file's own words.
    pub from: String,
    /// The stack that they were measured on (`recipe_run::identity`). A file that an
    /// older build wrote does not say.
    pub files: Option<String>,
    /// The kept window whose own record it is.
    pub key: Option<String>,
}

fn named() -> Option<PathBuf> {
    let file = std::env::var_os(ENV)?;
    (!file.to_string_lossy().trim().is_empty()).then(|| file.into())
}

/// The restoration that this process was told to take, if any. The file is read once,
/// before a shot is, so that a change of it during the render changes nothing.
pub(super) fn taken() -> Result<Option<Taken>> {
    static TAKEN: OnceLock<Option<Taken>> = OnceLock::new();
    if let Some(taken) = TAKEN.get() {
        return Ok(taken.clone());
    }
    let taken = named().map(|file| read(&file)).transpose()?;
    Ok(TAKEN.get_or_init(|| taken).clone())
}

/// The SHA-256 of the file that this process took its restoration from. The path may
/// hold something else by the end: the render's own new record, for one.
pub(crate) fn sha() -> Option<String> {
    taken().ok().flatten().map(|taken| taken.sha)
}

fn read(file: &Path) -> Result<Taken> {
    let none =
        || format!("{ENV}: no restoration can be taken from this file, so nothing was rendered");
    let window::Finishing {
        restoration,
        from,
        files,
        key,
        sha,
    } = window::restoration_of(file).with_context(none)?;
    match restoration {
        Outcome::Kernels(kernels) => {
            optical_restore::ensure_designed(&kernels)
                .with_context(|| file.display().to_string())
                .with_context(none)?;
            Ok(Taken {
                kernels,
                file: file.to_owned(),
                sha,
                from,
                files,
                key,
            })
        }
        Outcome::Off | Outcome::NotApplied => bail!(
            "{ENV}: {} holds no restoration, for its render wrote the picture unrestored.\n  what \
             to do  : name the file of a render that restored; or, for a picture without it, leave \
             this out and set {}=off",
            file.display(),
            optical_restore::ENV
        ),
    }
}

/// Before a shot is read: whether the file can be used, is of this stack, and has
/// no switch beside it that it would leave without effect.
pub(crate) fn preflight(stack: &Path) -> Result<()> {
    let Some(taken) = taken()? else {
        return Ok(());
    };
    refuse_idle()?;
    let here = crate::recipe_run::identity(stack)?;
    ensure_same_stack(taken.files.as_deref(), &here)?;
    eprintln!(
        "optical restore : taken from a file ({ENV}), sha256 {}: {}",
        taken.sha, taken.from
    );
    Ok(())
}

/// Each lens blurs in its own way at each distance: another stack's kernels would
/// give a picture that looks restored and is not. A file that does not say whose it is
/// could be another's.
pub(super) fn ensure_same_stack(theirs: Option<&str>, here: &str) -> Result<()> {
    let copy = format!(
        "write in a copy of the file \"files\": \"{here}\", and name the copy. Not in the file \
         itself: a kept window refuses its own record once a hand has changed it"
    );
    match theirs {
        Some(theirs) => ensure!(
            theirs == here,
            "{ENV}: that restoration was measured on another stack (files {}); this one holds files \
             {}.\n  what to do  : name the file of a render of this stack. If this is that stack, \
             compacted or archived since, {copy}",
            theirs.get(..12).unwrap_or(theirs),
            here.get(..12).unwrap_or(here),
        ),
        None => bail!(
            "{ENV}: the file does not say which stack it was measured on, for an older build wrote \
             it, so nothing here can tell whether it is this one.\n  what to do  : name the file of \
             a render by this build. If you know that it is of this stack, {copy}"
        ),
    }
    Ok(())
}

/// The same for a kept window, by the two records. Its own record, or one with new
/// kernels in it, needs no name: the window's key stands in it.
pub(super) fn ensure_of_window(taken: &Taken, here: Option<&str>, key: Option<&str>) -> Result<()> {
    let theirs = taken.files.as_deref();
    if (theirs.is_none() || here.is_none()) && key.is_some() && taken.key.as_deref() == key {
        return Ok(());
    }
    let Some(here) = here else {
        bail!(
            "{ENV}: this window's record does not say which stack it is of, for an older build \
             filled it, so nothing here can tell whether the restoration is of the same.\n  what to \
             do  : fill the window again. If you know that it is of the same stack, write in a copy \
             of its finish.json \"files\": \"{}\", and hand that copy in with --measured FILE",
            theirs.unwrap_or("a name for the stack, the same in a copy of either file")
        );
    };
    ensure_same_stack(theirs, here)
}

/// The switches that act in the measurement, which is not used.
fn refuse_idle() -> Result<()> {
    if optical_restore::setting()? == Some(false) {
        bail!(
            "{ENV} takes a restoration, and {}=off leaves it out.\n  what to do  : set one of the \
             two",
            optical_restore::ENV
        );
    }
    let idle: Vec<&str> = optical_restore::DESIGNS
        .into_iter()
        .filter(|name| {
            let value = std::env::var(name).unwrap_or_default();
            let value = value.trim();
            // Not `is_plain`: another budget of `--detail` is the desktop's own, and it acts.
            let same = |s: &crate::switches::Switch| s.default == value || s.is_off(value);
            !value.is_empty() && !crate::switches::find(name).is_some_and(same)
        })
        .collect();
    ensure!(
        idle.is_empty(),
        "{ENV} takes a restoration that is designed already, so {} would do nothing.\n  what to do  \
         : leave the one or the other out",
        idle.join(", ")
    );
    Ok(())
}

/// Whether this render will restore at all, asked before it aligns.
pub(super) fn ensure_it_acts(opts: &MergeOptions) -> Result<()> {
    if named().is_none() {
        return Ok(());
    }
    // Once more, for the options of the command have reached the environment.
    refuse_idle()?;
    ensure!(
        opts.backend == MergeBackend::Pyramid && opts.region_only.is_none(),
        "{ENV} needs a whole render by --merge pyramid: nothing else restores"
    );
    ensure!(
        optical_restore::would_activate(opts, false),
        "{ENV}: this render does not restore, so there is nothing to take one for. It restores a \
         stack of four shots a plane ({}=remosaic) at full size (--srgb or --demosaic), without \
         region repair and without STREHL_RESTORE; or any stack at full size under {}=on",
        crate::pixel_shift_cmd::PIXEL_SHIFT_ENV,
        optical_restore::ENV
    );
    Ok(())
}

/// Where the restoration of the render that writes `master` goes. None for the name
/// that the desktop gives a file until its render has ended: it renames the master
/// and would leave this one behind.
pub(super) fn beside(master: &Path) -> Option<PathBuf> {
    let stem = master.file_stem()?.to_string_lossy();
    if stem.ends_with(".partial") {
        return None;
    }
    let mut name = master.file_name()?.to_owned();
    name.push(".finish.json");
    Some(master.with_file_name(name))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn another_stack_is_refused_and_the_advice_harms_no_window() {
        let said = ensure_same_stack(Some("aaaaaaaaaaaaaaaa"), "bbbbbbbbbbbbbbbb").unwrap_err();
        let said = format!("{said:#}");
        assert!(
            said.contains("another stack (files aaaaaaaaaaaa)"),
            "{said}"
        );
        // A window refuses its own record from the moment that a hand changed it.
        assert!(
            said.contains("in a copy of the file \"files\": \"bbbbbbbbbbbbbbbb\""),
            "{said}"
        );
        ensure_same_stack(Some("bbbb"), "bbbb").unwrap();
    }

    #[test]
    fn a_file_that_names_no_stack_is_refused() {
        let said = format!("{:#}", ensure_same_stack(None, "bbbb").unwrap_err());
        assert!(said.contains("does not say which stack"), "{said}");
        assert!(said.contains("in a copy of the file"), "{said}");
    }

    #[test]
    fn the_desktops_unfinished_master_gets_no_file_beside_it() {
        let of = |p: &str| beside(Path::new(p)).map(|p| p.to_string_lossy().replace('\\', "/"));
        assert_eq!(of("a/master.tiff").unwrap(), "a/master.tiff.finish.json");
        assert_eq!(of("a/master.partial.tiff"), None);
    }
}
