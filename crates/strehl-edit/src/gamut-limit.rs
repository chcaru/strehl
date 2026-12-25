//! The edge of pure colour, given from outside (`STREHL_COLOUR_LIMIT`; agent
//! toolbox, step P1). Off unless the variable is set.
//!
//! The knee ([`crate::gamut`]) reads its limit from the whole photograph. A
//! toolbox that runs somebody's code at one place, and develops only that
//! place, has no whole photograph to read it from, so the place would differ
//! from the finished file in very pure colours. It takes the limit of the
//! untouched master instead, for the place and for the whole alike:
//!
//! - `say`: develop as always, and print each limit that was measured, as
//!   `colour limit    : srgb=1.2345678 (3f9e0651)`. The bits are exact.
//! - `srgb=3f9e0651`, several with commas (`srgb=...,rec2020=...`): use these
//!   instead of measuring. A space that is not named is measured.
//!
//! Anything else is refused: a limit that is silently not used would make a
//! crop that lies.
use crate::OutputColorSpace;
use std::sync::OnceLock;

const NAME: &str = "STREHL_COLOUR_LIMIT";

#[derive(Debug, Default, PartialEq)]
struct Given {
    say: bool,
    limits: [Option<f32>; 3],
}

fn index(space: OutputColorSpace) -> usize {
    match space {
        OutputColorSpace::Srgb => 0,
        OutputColorSpace::DisplayP3 => 1,
        OutputColorSpace::Rec2020 => 2,
    }
}

const NAMES: [&str; 3] = ["srgb", "display-p3", "rec2020"];

fn read(text: &str) -> Result<Given, String> {
    let mut given = Given::default();
    if text.trim() == "say" {
        given.say = true;
        return Ok(given);
    }
    for part in text.split(',').filter(|p| !p.trim().is_empty()) {
        let bad = || format!("{NAME}={text}: expected `say` or `srgb=<eight hex digits>`");
        let (name, bits) = part.trim().split_once('=').ok_or_else(bad)?;
        let space = NAMES.iter().position(|n| *n == name).ok_or_else(bad)?;
        let limit = f32::from_bits(u32::from_str_radix(bits, 16).map_err(|_| bad())?);
        if !(limit.is_finite() && (0.0..=1e6).contains(&limit)) {
            return Err(bad());
        }
        given.limits[space] = Some(limit);
    }
    Ok(given)
}

fn given() -> &'static Given {
    static GIVEN: OnceLock<Given> = OnceLock::new();
    GIVEN.get_or_init(|| match std::env::var(NAME) {
        Err(_) => Given::default(),
        Ok(text) => read(&text).unwrap_or_else(|why| panic!("{why}")),
    })
}

/// The limit named for `space`, if one is.
pub(crate) fn named(space: OutputColorSpace) -> Option<f32> {
    given().limits[index(space)]
}

/// Print a limit that was measured, when asked to.
pub(crate) fn say(space: OutputColorSpace, limit: f32) {
    if given().say {
        let name = NAMES[index(space)];
        eprintln!("colour limit    : {name}={limit} ({:08x})", limit.to_bits());
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn unset_changes_nothing() {
        assert_eq!(given(), &Given::default());
        assert_eq!(named(OutputColorSpace::Srgb), None);
    }

    #[test]
    fn a_limit_comes_back_to_the_bit() {
        let limit = 1.234_567_8_f32;
        let read = read(&format!("srgb={:08x},rec2020=3f800000", limit.to_bits())).unwrap();
        assert_eq!(read.limits, [Some(limit), None, Some(1.0)]);
        assert!(!read.say);
    }

    #[test]
    fn a_wrong_word_is_refused() {
        for text in ["1.2", "srgb", "srgb=zz", "adobe=3f800000", "srgb=7fc00000"] {
            assert!(read(text).is_err(), "{text}");
        }
        assert!(read("say").unwrap().say);
    }
}
