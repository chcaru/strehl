//! The plate's file beside a photograph's edits (lane qf-plate, engineering
//! rule 56), saved as Relief's is: a file this session did not read is never
//! deleted or written over, and fields a later build wrote are kept.
use super::{SideSave, SpotsBasis, SpotsLoad, read_bounded, sha256_hex, write_json_atomic};
use std::path::Path;
use strehl_edit::{DevelopmentRecipe, Plate, PlateFile, plate_path};

const LIMIT: usize = 64 * 1024;

/// The load warning when the plate's file cannot be used here.
pub(crate) const UNREAD_PLATE_WARNING: &str = "The plate's file beside this photograph could not be \
     used (a damaged file, one from a newer build, or one made for a picture of another shape). The \
     photograph opens without its plate; the file is kept as it was, and no plate can be set here \
     until a build that reads it opens it.";

/// The tool's words while the plate's file cannot be used.
pub(crate) const UNREAD_PLATE_STATUS: &str = "This photograph's plate file could not be used and is kept as it was. A frame inside the \
     photograph still works; a plate does not.";

/// The load warning when the plate's file has no readable edits beside it.
pub(crate) const ORPHAN_PLATE_WARNING: &str = "A plate was found beside this photograph without its \
     edits file (removed, or unreadable). It is kept on disk as it is and not applied; put the edits \
     file back to use it.";

/// The tool's words while the plate's file has no edits file.
pub(crate) const ORPHAN_PLATE_STATUS: &str = "A plate file lies beside this photograph without its edits file. It is kept and not applied. A \
     frame inside the photograph still works; a plate does not.";

/// The words when an older build cropped a photograph that has a plate.
pub(crate) const CROP_BESIDE_PLATE_WARNING: &str = "This photograph has a plate and also a crop, made by \
     a build that does not know plates. The plate is shown. Reset in Crop removes the plate and \
     brings the crop back.";

/// The words when another program changed the plate's file while the
/// photograph was open.
pub(crate) const PLATE_CHANGED_ELSEWHERE: &str = "The plate's file beside this photograph was changed by \
     another program after the photograph was opened. Nothing was saved and that file is kept as it \
     is; your edits are kept for recovery. Open another photograph and then this one again: your \
     edits come back and are saved, with your plate, over the other program's file.";

fn parse(bytes: &[u8]) -> anyhow::Result<PlateFile> {
    let file: PlateFile = serde_json::from_slice(bytes)?;
    file.validate()?;
    Ok(file)
}

fn plate_bytes(plate: Plate) -> anyhow::Result<Vec<u8>> {
    let file = PlateFile::new(plate);
    file.validate()?;
    Ok(serde_json::to_vec_pretty(&file)?)
}

/// The plate's file at opening: applied with readable edits; held (kept, not
/// applied) when it cannot be used or its edits file is missing.
pub(super) fn open_plate(
    edits: &Path,
    edits_read: bool,
    photo: Option<[u32; 2]>,
    recipe: &mut DevelopmentRecipe,
    warnings: &mut Vec<String>,
) -> SpotsLoad {
    let path = plate_path(edits);
    recipe.plate = None;
    if !path.exists() {
        return SpotsLoad {
            basis: SpotsBasis::Absent,
            ..Default::default()
        };
    }
    let read = read_bounded(&path, LIMIT).and_then(|bytes| {
        let file = parse(&bytes)?;
        if let (Some([w, h]), Some(plate)) = (photo, &file.plate) {
            plate.check(w, h)?;
        }
        Ok((file.plate, sha256_hex(&bytes)))
    });
    let held = |status: &str| SpotsLoad {
        basis: SpotsBasis::Held,
        held: Some(status.into()),
        ..Default::default()
    };
    match read {
        Err(_) => {
            warnings.push(UNREAD_PLATE_WARNING.into());
            held(UNREAD_PLATE_STATUS)
        }
        Ok(_) if !edits_read => {
            warnings.push(ORPHAN_PLATE_WARNING.into());
            held(ORPHAN_PLATE_STATUS)
        }
        Ok((plate, hash)) => {
            if plate.is_some() && recipe.crop.is_some() {
                warnings.push(CROP_BESIDE_PLATE_WARNING.into());
            }
            recipe.plate = plate;
            SpotsLoad {
                basis: SpotsBasis::Read(hash),
                ..Default::default()
            }
        }
    }
}

/// Write, replace or remove the plate's file beside `recipe_file` only when
/// it is the file `basis` knows (or holds what is written). Planned only, as
/// [`super::plan_relief`]. A file with a later build's fields is rewritten
/// with them, and kept without a plate when the plate goes.
pub(super) fn plan_plate(
    recipe_file: &Path,
    plate: Option<Plate>,
    basis: &SpotsBasis,
) -> anyhow::Result<SideSave> {
    let path = plate_path(recipe_file);
    let current = match read_bounded(&path, LIMIT) {
        Ok(bytes) => Some(Some(bytes)),
        Err(_) if !path.exists() => None,
        Err(_) => Some(None),
    };
    let read = match &current {
        Some(Some(bytes)) => parse(bytes).ok(),
        _ => None,
    };
    if !matches!(basis, SpotsBasis::Held)
        && let (Some(Some(bytes)), Some(file)) = (&current, &read)
        && file.plate == plate
    {
        return Ok(SideSave::adopt(path, SpotsBasis::Read(sha256_hex(bytes))));
    }
    let plain = plate.map(plate_bytes).transpose()?;
    let ours = match (basis, &current) {
        (SpotsBasis::Held, _) => false,
        (_, None) => true,
        (_, Some(None)) => false,
        (SpotsBasis::Read(hash), Some(Some(bytes))) => {
            *hash == sha256_hex(bytes) || plain.as_ref() == Some(bytes)
        }
        (_, Some(Some(bytes))) => plain.as_ref() == Some(bytes),
    };
    if !ours {
        anyhow::ensure!(plain.is_none(), "{PLATE_CHANGED_ELSEWHERE}");
        return Ok(SideSave::none(path));
    }
    let want = match read.filter(|file| !file.extra.is_empty()) {
        Some(mut file) => {
            file.plate = plate;
            file.validate()?;
            Some(serde_json::to_vec_pretty(&file)?)
        }
        None => plain,
    };
    Ok(SideSave::write(path, current, want))
}

/// Replace the plate's file beside `recipe_file` (a recovery record), or
/// remove it without a plate; a file this build cannot read is kept.
pub(crate) fn save_plate(recipe_file: &Path, plate: Option<Plate>) -> anyhow::Result<()> {
    let path = plate_path(recipe_file);
    if path.exists() && load_plate(recipe_file).is_err() {
        anyhow::ensure!(plate.is_none(), "{UNREAD_PLATE_STATUS}");
        return Ok(());
    }
    let Some(plate) = plate else {
        return match std::fs::remove_file(&path) {
            Err(error) if error.kind() != std::io::ErrorKind::NotFound => Err(error.into()),
            _ => Ok(()),
        };
    };
    write_json_atomic(&path, &plate_bytes(plate)?)
}

/// Write the plate's file beside a newly written recipe file (a copy: never
/// replaces a file). Nothing without a plate.
pub(crate) fn write_new_plate(recipe_file: &Path, plate: Option<Plate>) -> anyhow::Result<()> {
    let Some(plate) = plate else {
        return Ok(());
    };
    let bytes = plate_bytes(plate)?;
    let mut file = std::fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(plate_path(recipe_file))?;
    std::io::Write::write_all(&mut file, &bytes)?;
    file.sync_all()?;
    Ok(())
}

/// The plate saved beside `recipe_file`; none when there is no file.
pub(crate) fn load_plate(recipe_file: &Path) -> anyhow::Result<Option<Plate>> {
    let path = plate_path(recipe_file);
    if !path.exists() {
        return Ok(None);
    }
    Ok(parse(&read_bounded(&path, LIMIT)?)?.plate)
}

#[cfg(test)]
#[path = "edit-plate-tests.rs"]
mod tests;
