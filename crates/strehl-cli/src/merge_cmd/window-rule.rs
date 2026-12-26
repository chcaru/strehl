//! A rule for one kept window (`strehl window --rule`): a few lines of shader
//! text of the caller's, put into this one merge on the card. No promise is made
//! about its speed, it is never on unless named, and what it made says so. What
//! the text may hold is `strehl_gpu::rule`'s to say; this file finds the arrays,
//! says where the window stands in the picture, and writes down what was done.
//! The record is `experiments/agent-toolbox-build/s3/README.md`.
use super::*;
use strehl_gpu::rule::{Rule, engine_text, word_of};
use strehl_gpu::{Did, GpuFold, Handed, RULE_MINUTES, Upright};

/// A rule that was read, with its arrays, before any plane was.
pub(super) struct Ruled {
    rule: Rule,
    arrays: Vec<Handed>,
    sha: Vec<String>,
    upright: Vec<Upright>,
    placebo: Option<usize>,
    minutes: f64,
    turn: usize,
    planes: usize,
}

/// The most minutes that can be asked for.
const MOST_MINUTES: f64 = 180.0;

/// Four whole numbers, `X,Y,W,H`.
fn place_of(text: &str) -> Result<[u32; 4]> {
    let numbers: Option<Vec<u32>> = text.split(',').map(|n| n.trim().parse().ok()).collect();
    match numbers.as_deref() {
        Some(&[x, y, w, h]) if w > 0 && h > 0 => Ok([x, y, w, h]),
        _ => bail!("--field-place {text:?} is not X,Y,W,H in pixels of the upright picture"),
    }
}

/// The rectangle `[x, y, w, h]` of a picture of `size` as it lies, once the picture
/// was turned `turn` quarters to the left.
fn turned([x, y, w, h]: [usize; 4], size: [usize; 2], turn: usize) -> [u32; 4] {
    let [wide, high] = size;
    let to = match turn {
        0 => [x, y, w, h],
        1 => [y, wide - x - w, h, w],
        2 => [wide - x - w, high - y - h, w, h],
        _ => [high - y - h, x, h, w],
    };
    to.map(|v| v as u32)
}

/// Where the samples of a plane lie upright: `site` is its pixel in each 2 x 2 of
/// the grid, `corner` the kept rectangle's in the grid, `size` the lying picture's.
fn stands(site: [usize; 3], corner: [usize; 2], size: [usize; 2], turn: usize) -> Upright {
    // The lying pixel is (x0 + 2 i, y0 + 2 j).
    let [x0, y0] = [0, 1].map(|k| (2 * corner[k] + site[k]) as f32);
    let [right, foot] = size.map(|v| (v - 1) as f32);
    let (x, y) = match turn {
        0 => ([x0, 2.0, 0.0], [y0, 0.0, 2.0]),
        1 => ([y0, 0.0, 2.0], [right - x0, -2.0, 0.0]),
        2 => ([right - x0, -2.0, 0.0], [foot - y0, 0.0, -2.0]),
        _ => ([foot - y0, 0.0, -2.0], [x0, 2.0, 0.0]),
    };
    Upright { x, y }
}

impl Ruled {
    /// The rule that `args` names, read and checked, or `None` without one. Every
    /// refusal is here or in [`Self::enter`]: before any plane is read.
    pub(super) fn read(args: &WindowArgs, head: &Value) -> Result<Option<Self>> {
        let Some(file) = &args.rule else {
            return Ok(None);
        };
        // Before anything asks for the card.
        strehl_gpu::time_rules();
        let minutes = args.rule_minutes.unwrap_or(RULE_MINUTES);
        ensure!(
            minutes > 0.0 && minutes <= MOST_MINUTES,
            "--rule-minutes {minutes}: more than none, and {MOST_MINUTES} at most"
        );
        let two_reads = pits_default();
        let elsewhere =
            strehl_core::pyramid::hull_default() != strehl_core::pyramid::Hull::InputRange;
        let why = [
            (
                args.on != On::Card,
                "a rule is lines for the graphics card, and the processor cannot run them: use --on card",
            ),
            (
                args.without == Some(Stage::Clamp) || elsewhere,
                "`bounds` says which planes the last clamp goes by, and this merge has no such clamp at its end",
            ),
            (
                two_reads,
                "the second read of STREHL_PYRAMID_PITS=two-reads clamps to the range of all planes, and \
                 a rule was never tried beside it",
            ),
            (
                args.finish,
                "a fold by a rule ends at the merged planes. Finish them in a second run, without the \
                 rule: --finish --light, or finish(w, light=a) in the toolbox",
            ),
            (
                args.leave_out.is_some(),
                "--leave-out is a check of the merge without one",
            ),
        ];
        if let Some((_, why)) = why.iter().find(|w| w.0) {
            bail!("--rule is not possible here: {why}");
        }
        let turn = args.turn.unwrap_or(0) % 4;
        let numbers = |name: &str| -> Result<Vec<usize>> {
            let list = head[name].as_array().into_iter().flatten();
            let list: Option<Vec<usize>> = list.map(|v| v.as_u64().map(|v| v as usize)).collect();
            list.filter(|l| l.len() >= 2)
                .with_context(|| format!("window.json lacks its {name}"))
        };
        let size = <[usize; 2]>::try_from(&numbers("grid")?[..2])?.map(|v| 2 * v);
        let rect = numbers("rect")?;
        let rect = <[usize; 4]>::try_from(&rect[..]).context("window.json lacks its rect")?;
        let kept = turned(rect.map(|v| 2 * v), size, turn);
        let place = args.field_place.as_deref().map(place_of).transpose()?;
        if let Some([x, y, w, h]) = place {
            let [kx, ky, kw, kh] = kept;
            let within = |at: u32, long: u32, from: u32, most: u32| {
                at >= from && u64::from(at) + u64::from(long) <= u64::from(from) + u64::from(most)
            };
            let inside = within(x, w, kx, kw) && within(y, h, ky, kh);
            ensure!(
                inside,
                "--field-place {x},{y},{w},{h} reaches past what was kept, {kx},{ky},{kw},{kh} in the \
                 picture turned {turn} quarters to the left (--turn)"
            );
        }

        let mut names = Vec::new();
        let (mut arrays, mut sha) = (Vec::new(), Vec::new());
        for pair in &args.field {
            let (name, file) = pair
                .split_once('=')
                .with_context(|| format!("--field {pair:?} is not NAME=FILE"))?;
            let bytes = std::fs::read(file).with_context(|| format!("--field {name}"))?;
            let of = |[_, _, w, h]: [u32; 4]| w as usize * h as usize * 4;
            let place = place
                .into_iter()
                .chain([kept])
                .find(|p| of(*p) == bytes.len())
                .with_context(|| {
                    let [_, _, kw, kh] = kept;
                    let or = place.map_or(String::new(), |[_, _, w, h]| {
                        format!(", or {w} x {h} for --field-place")
                    });
                    format!(
                        "--field {name}: {} bytes are not an array of 32-bit floats with a value for \
                         each pixel that was kept, {kw} x {kh}{or}",
                        bytes.len()
                    )
                })?;
            names.push(name.to_owned());
            sha.push(sha256(&bytes));
            let values = bytes.as_chunks::<4>().0.iter();
            let values = values.map(|b| f32::from_le_bytes(*b)).collect();
            arrays.push(Handed { place, values });
        }
        let text = std::fs::read_to_string(file)
            .with_context(|| format!("--rule {}: not a text", file.display()))?;
        let rule = Rule::read(&text, &names)
            .map_err(|why| anyhow::anyhow!("--rule {}: {why}", file.display()))?;
        let planes = head["frames"].as_array().map_or(0, Vec::len);
        if let Some(on) = args.placebo {
            ensure!(
                rule.reads_plane,
                "--placebo {on}: this rule never asks for h.plane, so a rule that is shown the wrong \
                 planes would be the rule itself"
            );
            ensure!(
                planes > 0 && !on.is_multiple_of(planes),
                "--placebo {on}: with {planes} planes that shows every plane as itself"
            );
        }
        let sites = head["sites"].as_array().into_iter().flatten();
        let sites: Option<Vec<[usize; 3]>> = sites
            .map(|s| serde_json::from_value(s.clone()).ok())
            .collect();
        let sites = sites.context("window.json lacks its sites")?;
        let corner = [rect[0], rect[1]];
        Ok(Some(Self {
            rule,
            arrays,
            sha,
            upright: sites
                .into_iter()
                .map(|s| stands(s, corner, size, turn))
                .collect(),
            placebo: args.placebo,
            minutes,
            turn,
            planes,
        }))
    }

    /// Into a fold that has no plane yet. Gives back the lines that say so.
    pub(super) fn enter(&self, gpu: &mut GpuFold) -> Result<()> {
        let bytes = gpu.rule_bytes(&self.arrays);
        gpu_lost::room_refusal(bytes).map_err(anyhow::Error::msg)?;
        gpu.end_a_rule_after(self.minutes);
        gpu.add_rule(&self.rule, &self.arrays, self.upright.clone())
            .map_err(|why| anyhow::anyhow!("--rule: {why}"))?;
        eprintln!(
            "BY A RULE       : {}, {} steps a pixel at most, {} MB on the card{}. Not timed, not \
             cleared: for one photograph",
            self.rule.functions.join(", "),
            self.rule.work,
            bytes >> 20,
            match self.placebo {
                Some(on) => format!(
                    "\n                  A PLACEBO: it is shown each plane under the number of the one {on} on"
                ),
                None => String::new(),
            }
        );
        // Said before the first plane is read: nobody waits for minutes without knowing it.
        let each = gpu.rule_seconds_a_plane();
        let (all, minutes) = (each * self.planes as f64, self.minutes);
        eprintln!(
            "the rule's time : about {all:.0} s by its trial, {each:.3} s for each of {} planes with every \
             branch of the text taken, and more on a card that others use{}. It is ended after {minutes} \
             minutes",
            self.planes,
            match gpu.rule_by_the_cards_clock() {
                true => "",
                false => ". The card has no clock of its own: others' work counts as the rule's",
            }
        );
        ensure!(
            all <= 60.0 * minutes,
            "--rule: by its trial it takes about {:.0} minutes for {} planes, and --rule-minutes gives \
             it {minutes}. Give it more, or work it out in the array that you hand in",
            all / 60.0,
            self.planes
        );
        Ok(())
    }

    /// The number under which it is shown the `f`-th kept plane.
    pub(super) fn shown(&self, f: usize, frames: &[Plane]) -> usize {
        frames[(f + self.placebo.unwrap_or(0)) % frames.len()].index
    }

    /// The mark, for the result's record: the rule, all that was handed in, and
    /// what came of it. Says it aloud too.
    pub(super) fn mark(&self, did: &Did) -> Value {
        let part = |n: u64, of: u64| n as f64 / of.max(1) as f64;
        let asked = did.of * did.planes;
        let percent = |n: u64, of: u64| {
            let p = 100.0 * part(n, of);
            match n {
                0 => "none".to_owned(),
                _ if p < 0.01 => format!("{n}"),
                _ => format!("{p:.2} %"),
            }
        };
        eprintln!(
            "the rule        : of the planes' values {} may not set the lowest and {} not the highest; \
             of the merged values it changed {}; no plane may set the lowest at {} and the highest at \
             {}: there the bound of all planes stands",
            percent(did.kept_from[0], asked),
            percent(did.kept_from[1], asked),
            percent(did.changed, did.of),
            percent(did.nobody[0], did.of),
            percent(did.nobody[1], did.of),
        );
        if did.changed == 0 {
            eprintln!("the rule        : WARNING: it changed no value of this merge");
        }
        let arrays = self.rule.arrays.iter().zip(&self.arrays).zip(&self.sha);
        json!({
            "functions": self.rule.functions,
            "text": self.rule.text,
            "sha256": sha256(self.rule.text.as_bytes()),
            "engine_text_sha256": sha256(engine_text().as_bytes()),
            "arrays": arrays.map(|((name, a), sha)| json!({
                "name": name, "word": word_of(name), "place": a.place, "sha256": sha,
            })).collect::<Vec<_>>(),
            "turn": self.turn,
            "placebo": self.placebo,
            "steps": self.rule.work,
            "marks": ["not timed", "not cleared"],
            "did": {
                "kept_from_lowest": part(did.kept_from[0], asked),
                "kept_from_highest": part(did.kept_from[1], asked),
                "nobody_lowest": part(did.nobody[0], did.of),
                "nobody_highest": part(did.nobody[1], did.of),
                "changed": part(did.changed, did.of),
                "changed_values": did.changed,
                "values": did.of,
            },
        })
    }
}

#[cfg(test)]
#[path = "window-rule-tests.rs"]
mod tests;
