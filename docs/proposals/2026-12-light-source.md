# A new light source for the macro rig: brighter, smoother, and worth it?

> **Later findings, 2026-12-22 (not reviewed):** in the exposure test
> ([qf-javanica.md](../../experiments/quality-fixes-2026-12-18/qf-javanica.md#the-exposure-test-the-same-ten-planes-at-6-s-and-at-25-s),
> [qf-unionnoise.md](../../experiments/quality-fixes-2026-12-18/qf-unionnoise.md)) two more stops did not make this
> beetle's finished dark body look cleaner; its coloured speckle is the animal's own. The case for more light is the
> shorter four-shot group. The two records named below as not on main yet are on main with this document.

**Status:** Investigation. Nothing bought, built or shot. Not reviewed.
**Date:** 2026-12-22.
**Ledger row:** `quality-fixes-qf-lightsource-2026-12-22`.
**The owner's question:** the present lamp has bright spots, is hard to diffuse and is too weak for a
large diffuser. Is flash worth its cost and complexity? It must run from the wall, keep in step with the
capture host, and last through a large stack.
**Labels:** MEASURED (by this project, record named), DOCUMENTED (maker's document, linked), DERIVED
(arithmetic, shown or scripted), REPORTED (third party, linked), ARGUED, UNVERIFIED.
**Arithmetic:** three small scripts in
[qf-lightsource/](../../experiments/quality-fixes-2026-12-18/qf-lightsource/): `calc.py` (times and the
present light), `geom.py` (panels, evenness, polarisers), `flash.py` (flash against LED).
**Records not on main yet:** `qf-javanica.md` and `qf-javanicafinish.md` are on the lanes' own branches.

## 1. In short

1. **Do not buy flash for this rig now.** A dark subject behind crossed polarisers needs more light per
   frame than a 400 Ws head can give through a large diffuser for 428 frames (DERIVED, section 5).
2. **The better route is two mains LED heads, each behind its own flat diffuser and polarising sheet.**
   Expected gain: about 3 stops, with a range of 2 to 4 (DERIVED). About $550 to $1,200.
3. **It is the simple route too.** The shutter still sets every exposure, highlight groups included. No
   trigger, no flash power control and no new program are needed if the lamp starts with its plug.
4. **Test for nothing first.** One evening with the present lamp can show whether more light and a larger
   source make a visibly better picture (section 8). Buy only if they do.
5. **Two cheap improvements to the present lamp** are worth trying whatever is decided (section 2).

## 2. What limits the present light

**The lamp is on record:** a Schott KL 1500 LCD, a 150 W halogen source, feeding light guides
(`docs/a7cr-status.md`). The enclosure drawings show two guides with 6 mm tips. Each shines through one
50 x 50 mm Rosco film and then a 50 mm polarising film. How they stand today is not recorded.

| Complaint | Cause | Evidence |
| --- | --- | --- |
| Bright spots | Each guide lights a small patch in the middle of its film. The subject sees two small hot patches, not two even squares | ARGUED from the drawings. Glints show a source smaller than the lens's cone (MEASURED, survey 2, L27) |
| Hard to diffuse | A 50 mm film at 90 mm covers about 9 % of the sky over the subject even if evenly lit; a 20 mm hot patch covers 1.6 % (both sides together) | DERIVED, `geom.py`; the 90 mm is assumed |
| Too weak | 600 lumens at the lamp's socket at most. A 150 W LED head gives about 18,000 | DOCUMENTED ([Schott](https://files.pulchlorenz.de/Beleuchtung/Schott%20KL1500lcd.pdf)); DERIVED for the LED (section 4) |

**Light on the subject today: about 1,400 lux, somewhere between 700 and 3,300 (DERIVED, two ways).**
From the lamp's side, 300 lm through two guides, film and polariser give 660 to 3,300 lux, depending on
distance and film. From the sensor's side, the weevil's body gave 770 electrons a second in green
(MEASURED, `qh-capture.md`), which means 700 to 1,400 lux for a body that reflects 10 to 5 %. This is the
weakest number here, and one photograph of white paper would replace it.

**The new bulb.**

- **Brighter?** Probably. The plug reads about 205 W against 172 to 182 W before (MEASURED,
  `qf-javanica.md`). With the failing bulb, 5 % more power went with about 20 % more light (MEASURED,
  `qf-rigsessions.md`). By that rule, or a gentler one, the new bulb gives 0.4 to 1 stop more (DERIVED).
  Nobody has compared them at the same setting, and a turned knob would look the same.
- **Steadier?** Yes, from frame to frame: at most 1.0 % between neighbouring planes (MEASURED), against
  steps of 4 to 24 % from the old bulb as it failed. It still crept up 5.7 % over three passes.
- **Life.** The maker gives 1,500 hours at level 4 and 150 hours at level 5 (DOCUMENTED); the project's
  earlier reading of the data gives about 50 hours at the top level. A long night at the top level is then
  nearly a tenth of a bulb. A spare costs about $37 to $50
  ([Astroshop](https://www.astroshop.eu/lamps/schott-halogen-lamp-f-kl-1500-lcd-15-v-150-w-typ-efr/p,49518),
  [Zoro](https://zoro.com/ilc-replacement-for-schott-kl-1500-replacement-light-bulb-lamp-kl-1500-schott/i/G203234544)).

**Two things to try now, at no cost.**

- **Move each film away from its guide tip.** Light leaves a guide in a cone of roughly 33 degrees to each
  side (general figure for glass guides, UNVERIFIED for these). At 5 mm the patch on the film is about
  12 mm wide; at 35 mm it fills the 50 mm film (DERIVED). The printed head allows 0 to 50 mm. Some light
  is lost at the film's edge.
- **Read the lamp's level and aperture letter** and write them down. No record holds them.

## 3. The camera's limits for flash

| Point | Answer | Label |
| --- | --- | --- |
| Flash in four-shot pixel shift | Supported | DOCUMENTED, [guide](https://helpguide.sony.net/ilc/2370/v1/en/contents/0414M_pixel_shift_shooting.html) |
| Sync speed there | 1/8 s. Outside pixel shift 1/160 s | DOCUMENTED, same page and specifications |
| Optical wireless flash | Not available in this mode | DOCUMENTED |
| Output between shots | Uneven output may spoil the combination | DOCUMENTED, [pixel shift page](https://support.d-imaging.sony.co.jp/support/ilc/psms/ilce7cr/en/index.html) |
| Shutter | Electronic. Elsewhere the electronic shutter switches flash off, so this mode is an exception. No shutter wear | MEASURED (shutter count in the files); DOCUMENTED for the rule |
| Interval between shots | Shortest, or 1, 2, 3, 4, 5, 10, 15, 30 s | MEASURED over the tether, survey 1 |
| Fastest four-shot plane | About 4.3 s, however short the exposure | MEASURED, `timing.rs` |
| Room and lamp light | Collected for the whole 1/8 s, so the halogen must be off or very dim | INFERRED |
| A studio head on the shoe's plain contact, under the host's control | Not known. One studio used large strobes with an A7R IV in pixel shift at 1/8 s | UNVERIFIED; REPORTED, [article](https://zekefranco.substack.com/p/a-practical-in-studio-pixel-shift) |

So the camera allows flash. It does not decide the question.

## 4. Route A: two large LED panels

**Layout used for the sums.** On each side, a flat 300 x 200 mm frame, 200 mm from the subject and
35 degrees up, carrying a diffusing sheet and then a polarising sheet. This clears the lens. A mains LED
head on its own floor stand lights each frame from behind.

**Light.** The Godox UL150II gives 5,700 lux at 1 m with no reflector (DOCUMENTED, its manual), about
17,900 lumens if it spreads evenly. The amaran 200d S is rated 20,000 lm (DOCUMENTED,
[manual](https://docs.aputure.com/hubfs/Knowledge%20Base/amaran/100ds-200ds/All%20files/amaran-200d-S-Product-Manual-V1.0-ol.pdf)).
Of that, 5 to 15 % should leave the polariser towards the subject. The film passes 38 % (DOCUMENTED,
[Rosco](https://emea.rosco.com/sites/default/files/content/resource/2026-06/Rosco_Polarizing_Filter_DataSheet_v5_WEB.pdf));
catching and diffusing take the rest (ARGUED, the weakest step).

| Share that arrives | Lux on the subject | Against today's 1,400 | The 25 s frame becomes |
| --- | --- | --- | --- |
| 5 % | 5,400 | +1.9 stops | 6.5 s |
| 9.5 % | 10,200 | +2.9 stops | 3.4 s |
| 15 % | 16,100 | +3.5 stops | 2.2 s |

A 350 W head has about one stop more in hand: the Nanlite FS-300B read 12,000 lux bare at 1 m, twice the
UL150II (REPORTED, Newsshooter, linked below).

**Evenness and size (DERIVED, `geom.py`).**

| Source, both sides | Share of the sky | Evenness over 36 x 24 mm | Glints left by crossed polarisers |
| --- | --- | --- | --- |
| Today, 20 mm hot patch at 90 mm | 1.6 % | 0.90 | about 0.0001, less than a real film leaks |
| Today, film evenly lit | 9 % | 0.92 | 0.001 |
| **Two 300 x 200 mm panels, 35 degrees up** | **35 %** | **0.99** | **0.010** |
| Two upright panels in place of the enclosure's walls | 50 % | 0.99 | 0.05 |

- **Bigger is not always better with polarisers.** One flat film cannot cross for every direction it
  shines from. A ring or dome of film round the subject would cross badly. Two flat panels, each turned
  by hand, still cross well. Upright wall panels leak five times more.
- **The film must come after the diffuser.** Diffusers spoil polarisation.

**Colour.** CRI 96 or better (DOCUMENTED). Daylight-coloured, so more blue light; the noise effect of the
colour alone is about 2 % (MEASURED, `qh-capture.md`). LED spectra have gaps that halogen lacks, which may
shift structural colours. The white balance and any colour profile must be made again. One head's colour
moved only 27 K between 100 and 10 % power (REPORTED,
[Newsshooter](https://www.newsshooter.com/2022/12/29/nanlite-fs-300b-review/)). Dimming is not needed here.

**Steadiness.** Makers say flicker-free. No measured figure was found for any candidate (UNVERIFIED). At
seconds it cannot matter; at 1/60 s it could show as bands. Output usually falls a little as an LED warms
(general knowledge); the host's warm-up wait covers that.

**Heat and vibration.** 10,000 lux of white LED light carries about 30 W per square metre, a few per cent
of full sun (DERIVED). The heads stand on the floor, so a fan has no solid path to the bench. The
Godox UL150II has no fan at all (DOCUMENTED).

## 5. Route B: flash, and why it falls short

**The light per frame.** A 400 Ws head gives roughly 16,000 lumen-seconds at full power (DERIVED from a
usual 40 lumens a watt). That equals about 0.9 s of the 150 W LED above, in the same panel.

| Two 400 Ws heads in the same panels | Power needed per frame, each head |
| --- | --- |
| To match last night's 6 s frame | about 0.9 of full power (range 0.5 to 2.3) |
| To give the 25 s the calibration asked for | about 4 full flashes (range 2 to 10) |

**Heat.** The Godox AD400Pro II slows down after 80 quick flashes at full power, 160 at half and 490 at
1/8 (DOCUMENTED, [manual](https://www.godox.com/Downloads/Godox_AD400ProII.pdf)). One pass of the
beetle is 428 base frames. An LED just stays on for three seconds.

**What flash does better.** It freezes movement inside a frame, and a base-only pass would take about
8 minutes (DERIVED). But the movement that made one group in five slip happens between frames, and flash
only shortens the wait. The rigid frame, whose parts are arriving, attacks the movement itself.

**Other limits.**

- **Repeatability.** Godox publishes none. Elinchrom's FAQ says a tenth of a stop or less, about
  7 % (REPORTED, seen only as a search extract; the page did not open). The engine divides out steps inside a group but not between planes, and steps of 4 to 10 % between planes
  left a visible veil at a depth step (MEASURED, `qf-lampsteps.md`).
- **Six stops for the highlight groups.** The head has 9 stops, but its power must change every second
  plane with no hand on it, and section 6 shows no supported way for a Godox head.
- **Tube life** is not published for this head.
- **Thin wings** are reported to twitch under flash (REPORTED, survey 1).

**Where flash would make sense:** bright subjects without polarisers, which need about 2.5 stops less
light. There it runs near 1/6 power, close to its heat limit for one pass.

## 6. Route C, the mix, and control from the host

**The mix.** Continuous light for focus and calibration with flash for the frames adds a second light and
removes none of the limits in section 5. A better mix is to **keep the halogen guides as an optional
small accent** beside the LED panels, if the owner misses hard glints.

| Light | How the host could drive it | State |
| --- | --- | --- |
| LED, exposure by shutter | Nothing new. The lamp's plug switches it, the shutter sets every level | Works today **if** the head lights up when its plug does. UNVERIFIED for every model. The UL150II needs a one-second press of its button, so it probably will not |
| LED, dimmed or blanked | DMX512, a public standard. The UL150II takes 8-bit brightness on its second channel (DOCUMENTED, manual). A USB adapter has a [published interface](https://support.enttec.com/dmx/usbdmx-dmx-usb-pro-70304/dmx-usb-pro-api) and costs about $170 | Would be written from the specification. Do not open Open Lighting Architecture's source (GPL/LGPL) |
| LED over Bluetooth | Unofficial notes and a [Python package](https://pypi.org/project/godox-ul60bi-bt/) for one Godox lamp | Licence not checked. Not needed |
| Flash, firing | Cable from the shoe through a contact adapter | UNVERIFIED on this camera |
| Flash, power (Godox) | Public notes on the radio signal, no acknowledgement | Reverse engineered, no support |
| Flash, power (broncolor) | The maker's own programming interface over WiFi | Supported, but about 1,600 EUR a head before tax (earlier check) |

**By hand and optional:** any lamp works with no driver. Switch it on, set the exposure, start. The light
plug stays optional, as now.

## 7. What the finished picture would gain

"Full" gives the subject the 25 s frame's light. "Fast" keeps last night's light and saves time. Both
take +3 stops (DERIVED, `calc.py`; its model gives 55 minutes for last night, against 57 MEASURED).

| | Last night, 6 s | LED, full, 3.1 s | LED, fast, 0.75 s | Flash, 1/8 s |
| --- | --- | --- | --- | --- |
| Light per frame against last night | 1 | 4.2 times | 1 | 1 at most |
| Noise per frame in the dark body | 1 | about half | 1 | 1 or worse |
| Hot sites against the picture | 1 | 1/8 | 1/8 | about 1/50 |
| One pass, 107 planes | 57 min | 33 min | 16 min | 8 min, no highlight groups |
| Three passes, 321 planes | 2.9 h, two or more holds | 1.7 h, two holds | 47 min, one hold | 23 min, one hold |
| Time from first to fourth shot | 20 s | 11 s | 4 s | 2 to 3 s |

- **Noise.** The dark body read 1.5 to 2 times as noisy as the published scarabs (MEASURED,
  `qf-javanicafinish.md`). Half the noise per frame would bring it about level (DERIVED). **A warning:**
  three passes joined were no quieter than one. That is a fault in how planes are combined, still under
  study. More light in each frame does not depend on it, but only a picture can prove the gain.
- **Hot sites.** They grow with time, not light, so more light shrinks them in proportion. At 3.1 s the
  strongest would still read about 140 DN; at 0.75 s about 35.
- **Slips and drift.** Shorter groups leave less time to drift. The cause of the whole-site slips is not
  shown, so fewer slips is ARGUED.
- **The glints will change. This is the main risk to taste.** Without polarisers, a glint is a picture of
  the source. Larger panels make glints broader and about 4 stops dimmer against the body (DERIVED): soft
  sheens instead of sparks. Highlight groups may then need fewer stops, or none. Crossed, the change is
  smaller.
- **Black ground.** Shorter exposures help. More light bouncing inside the enclosure hurts. The panels also
  shine towards the lens front, so a hood or flags are needed.
- **Harder than today:** two stands beside the bench, frames to build, films to turn, new white balance.
  The layout must also fit the rigid frame's posts, which was not checked here.

## 8. Test before buying

**Step 0, free, about an hour on the rig, present lamp.** In this order:

1. **White paper** at the subject's place, one frame, usual setting. Replaces the 1,400 lux estimate.
   *If today's light is over 5,000 lux, two 150 W heads gain about a stop, and the case for them is weak.*
2. **Is more light visible?** Ten neighbouring planes at 25 s and the same ten at 6 s, stacked and finished
   alike. About 25 minutes of shooting. *If the dark body does not look cleaner at 100 %, do not buy for
   noise.*
3. **Is a larger source better?** One plane with the guides pulled back behind a 300 x 200 mm sheet of
   tracing paper on each side, no polarisers, ISO and time raised as needed. Compare the glints. *If the
   owner prefers today's sparks, stop here, or plan on keeping the guides as an accent.*

**Step 1, one head.** Rent an Aputure LS C300d II ($106 for 3 days, $140 for 7,
[Lensrentals](https://www.lensrentals.com/rent/aputure-ls-c300d-ii-led-v-mount-kit)) or buy one head that can
be returned. Build one panel. Keep going only if:

- one panel gives at least +1 stop over today's two guides (so +2 for the pair);
- light within a group varies under 0.5 %, and between planes under 1 %, after warm-up;
- a 1/60 s frame of plain paper shows no bands;
- the picture is no less steady with the fan on than off;
- the lamp comes back on when its plug does.

**Step 2, the second head and panel.**

## 9. Options and prices

Prices were read on 2026-12-22, mostly from search listings, because B&H and Adorama refuse automatic
reading. Check each before buying. Stands and frames are estimates.

| Option | Kit | About | Gain | Verdict |
| --- | --- | --- | --- | --- |
| 0. Keep the lamp | Move the films, note the level, one spare bulb | $40 | Smoother patch, no more light | Do now |
| **1. Two LED heads with fans** | 2 x Nanlite FS-300B, 350 W ($249 each, [$179 in the November sale](https://www.newsshooter.com/2026/11/18/nanlite-black-friday-deals-up-to-25-off-pavoslim-fs-series-fc-720c-and-pavotube-ii-6cp/)); polariser; diffuser; 2 stands; frames | $550 to $700 | +3 to +4 stops | **First choice** if step 0 says yes |
| 2. Two LED heads without fans | 2 x Godox UL150II, 160 W ([$439 to $499 at launch](https://www.cined.com/godox-ul150ii-and-ul150iibi-released-150w-led-spotlights-with-fanless-design/)); the same extras | $1,080 to $1,200 | +2 to +3.5 stops | If the fan shows in step 1. Needs DMX or a button press |
| 3. One flash head | Godox AD400Pro II [$649](https://www.klarna.com/us/shopping/pl/cl283/3428634873/Camera-Flashes/Godox-AD400PRO-II/), mains adapter [$109](https://procam.com/products/godox-ac-adapter-for-ad400pro-flash-head), trigger, cables, stand, box | $1,170 (November's list) | Below last night's light when crossed; freezes movement | No |
| 4. Two flash heads | The same twice | about $2,000 | About last night's light, at the heat limit | No |
| 5. Flash with supported control | 2 x broncolor Siros 400 S (earlier check) | over 3,200 EUR before tax | As 4, with six stops from the host | No |

**Shared extras for 1 and 2:** Rosco 7300 polarising sheet, 430 x 510 mm, enough for both panels, $65 to
$100 ([Adorama](https://www.adorama.com/ro73001720.html),
[Ace Photo](https://acephoto.net/lenses/lens-accessories/filters/rosco-polarizing-filter-sheet-17x20),
[Precision Camera](https://www.precision-camera.com/rosco-polarizing-7300-filter-17x20-sheet)); Rosco 3027
or 3028 diffusion, about $11 a sheet; two stands, about $50 each; printed or foam-board frames.
Rosco's figures suggest 3026, the densest, costs about a stop more than 3027
([data](https://emea.rosco.com/sites/default/files/content/resource/2016-10/RoscoUKFilterFacts_nov09.pdf)).

**Also looked at:** amaran 200d S ($239,
[Hot Rod Cameras](https://hotrodcameras.com/products/amaran-cob-200d-s-daylight-led-monolight-apm022da10)),
20,000 lm, fan, no DMX in its manual; Godox SL200III ($379 at
[B&H](https://www.bhphotovideo.com/c/product/1731622-REG/godox_sl200iii_led_video_light.html)), fan can be
switched off. Either would do in option 1. The FS-300B gives only a quarter of its light with its fan off
(DOCUMENTED). Whether it has DMX is not clear: a review says yes, its manual does not mention it.
An LED source for the present guides was ruled out earlier: under one stop, and the same bright spots.

## 10. Recommendation

**Do step 0. If the pictures improve, buy one Nanlite FS-300B, or a similar head that can be returned,
with one panel; buy the second when the first passes. Do not buy flash.**

| Claim | Confidence |
| --- | --- |
| Continuous light beats flash for dark subjects behind crossed polarisers | High. It survives a stop of error either way |
| Smoother, more even light from two large panels | High |
| About 3 stops more light | Medium, within a stop |
| A visibly better finished picture | Not known. Step 0 decides |

**What would change this:**

1. Ten planes at 25 s look no better than ten at 6 s. Then the gain is time, not quality.
2. The owner prefers the present small, hard glints.
3. With the rigid frame up, frames of a second or so are still smeared by movement. Then flash returns, for
   subjects without polarisers.

## 11. Hot sensor sites and pixel mapping

- **The camera has automatic pixel mapping, On by default,** run "at regular intervals when you turn off the
  camera", and a manual one: MENU, Setup, Setup Option, Pixel Mapping (DOCUMENTED,
  [automatic](https://helpguide.sony.net/ilc/2370/v1/en/contents/201h_auto_pixel_mapping.html),
  [manual](https://helpguide.sony.net/ilc/2370/v1/en/contents/201h_manual_pixel_mapping.html)). Sony gives no
  duration and does not say whether RAW files change.
- **The rig may stop it.** The host asks the camera to power off, waits for it to leave USB and cuts the plug
  at once (`switch_camera_off` in `worker.rs`). A mapping run begun then would lose its power (DERIVED, not
  tested). A stated wait before the cut is a possible fix.
- **Cause.** Mainly neutrons from cosmic rays, even in sensors on a shelf (REPORTED,
  [Theuwissen 2005](https://www.harvestimaging.com/pubdocs/090_2005_dec_IEDM_terrestrial_cosmic_rays.pdf)).
  No source was found that ties new sites to the number of frames. Warmth makes existing sites brighter.
- **Pace.** A published fit gives about 11 new sites a year for this sensor at ISO 100 (DERIVED from equation
  4.7 of a [thesis](https://summit.sfu.ca/_flysystem/fedora/2022-10/etd21565.pdf)). Two strong ones in four
  days is more than that. The sample is tiny, the count depends on the threshold, and some damaged sites
  switch on and off. A dark frame each week would tell.
- **Test:** dark frames at 6 s before and after one manual mapping.

## 12. Not known, and still to do

- The light on the subject, the guides' distances, and the lamp's level (step 0).
- Whether any candidate head lights up when its plug is switched on. Ask the shop, or test on arrival.
- Measured flicker and warm-up drift of any candidate.
- How the panels fit round the rigid frame's posts and the enclosure. A drawing is needed before buying.
- Current prices at the shops themselves.
- An independent review of the sums, above all the 5 to 15 % in section 4.
