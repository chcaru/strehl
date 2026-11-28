# Strehl desktop UI/UX review: opportunities (2026-11-28)

**Path shorthand.** `ui/` = `C:\dev\blog\death-of-software\projects\strehl\crates\strehl-ui\src\`, `edit/` = `...\crates\strehl-edit\src\`. Screenshot names are files in `C:\strehl-scratch\opps-2026-11-28\ui\`.

**How it was done, and limits.**
- 72 routes rendered offscreen from the installed `Strehl.exe`, one at a time, all exit 0. Each ran on a catalog copy with scratch capture settings and `LOCALAPPDATA` redirected for the child process.
- Afterwards no file under `%LOCALAPPDATA%\Strehl`, or in the three opened run folders, had a modification time of today. The receiver process (PID 3836) was left running.
- I opened 53 of the 72 PNGs. The 19 not opened are marked † in the list below.
- Offscreen renders are static and SDR, at 1680x1050 and 1280x800. Nothing here measures smoothness or interaction feel.
- All Capture renders with a camera are fabricated fixtures.
- Not rendered, so judged from code only: the connection window, the Strehl menu, the rig popover, Develop's Layers tab, and the Recipe tab with a render loaded.
- Because of the isolation, the storage card showed `C:`, and the core sample's plane tiles were blank. Both may differ in the owner's window.
- Four parallel code-survey agents could not start (concurrent-agent limit). The code inventory is from my own targeted reads and greps, not a full read of the crate. "Absent" means a grep found nothing.
- Temporary files are deleted; only the PNGs remain.

Tags: **OBS** = OBSERVED-IN-SCREENSHOT, **CODE** = CODE-VERIFIED, **INF** = INFERRED. Effort: S / M / L.

---

## 1. The app as built

**Shell.** A 44 px top bar carries the brand menu, breadcrumb, five numbered stations with done marks, the rig lamp, the activity summary and Ctrl K. A hint bar at the bottom shows keys at the left and status plus undo/redo at the right. The inspector is on the right at 440 px. Drawers for Project tree, Activity log and Agent replace the inspector. Preferences is a small sheet with six settings.

**Library.**
- Left filters: All, On the rig, Needs you x4, Collections; a storage card sits below.
- A grid or list of subject cards, with search, sort (Recent / Name / Size), New subject, a context menu, a multi-select bar and a delete sheet.
- Subject page: hero picture, Optics and scale, On disk, stacks with their render to version to export lineage and depth signature, and a journal.

**Capture.**
- Pre-flight chips along the top.
- Live canvas with the subject box or outline, a lens toolbar (Depth, Cover, Light, Glints, Still, plus aids), and a floating Live View panel (histogram, focus trace).
- Depth rail with jog buttons, marks, scale and survey bars.
- Inspector as four numbered steps (Rig, Calibrate, Depth with its step table, Exposure) and a footer (ends-at time, disk, Start stack, Schedule…).
- In flight: big numerals, plane view, a feed of every try, rail, Pause / Stop… / Glance. Glance is a full-window ring.

**Stack.** Lens selector and detail-size chips; the photograph with a core-sample popover; a depth rail bar chart and filmstrip; a plane-hold two-up with eight size maps; inspector tabs Checks, Recipe, Renders. The engine room (E) is the older process theatre.

**Develop.** A nine-tool strip; a control strip with tool options plus After / Before / Split, surround and Clipping; inspector tabs Adjust (histogram, looks, Light, Colour, collapsed groups), Layers, Versions.

**Export.** Preset list with ticks, a preset editor, "In every file", name and place, a history table under the preview.

**Screenshots** († = rendered, not inspected by me):
- Library: `01-library`, `01-library-empty`, `01-library-list`, `01-library-menu`, `01-library-delete-sources`, `01-library-new-menu`, `01-library-small` (1280x800), `01-subject-weevil`, `01-subject-dragonfly`; † `01-library-instrument`, `01-library-lightbox`, `01-library-select`, `01-library-delete`, `01-library-new-subject`, `01-subject-menu`, `01-subject-lightbox`
- Capture: `02-capture-idle`, `02-capture-idle-empty`, `02-capture-plan`, `02-capture-plan-calibrated`, `02-capture-plan-calibrating`, `02-capture-plan-survey`, `02-capture-plan-rig`, `02-capture-plan-guide`, `02-capture-plan-schedule`, `02-capture-plan-lightbox`, `02-capture-plan-small`, `02-capture-flight`, `02-capture-flight-long`, `02-capture-flight-show`, `02-capture-flight-done`, `02-capture-flight-retakes-done`, `02-capture-glance`; † `02-capture-plan-instrument`, `02-capture-flight-retakes`, `02-capture-glance-lightbox`
- Stack: `03-stack`, `03-stack-empty`, `03-stack-hover`, `03-stack-plane-held`, `03-stack-old` (two renders), `03-stack-small`, `03-stack-instrument`, `03-stack-lightbox`, `03-engine`, `03-engine-lightbox`; † `03-stack-dragonfly`, `03-engine-old`
- Develop: `04-develop`, `04-develop-empty`, `04-develop-old`, `04-develop-brush`, `04-develop-split`, `04-develop-save-version`, `04-develop-small`; † `04-develop-100`, `04-develop-lightbox`, `04-develop-instrument`
- Export: `05-export`, `05-export-empty`, `05-export-hdr`, `05-export-result`, `05-export-old`; † `05-export-words`, `05-export-lightbox`
- Shell: `06-palette-stack`, `06-preferences`, `06-drawer-projects`, `06-drawer-activity`, `06-drawer-agent`; † `06-palette`, `06-preferences-lightbox`

(All `.png` in `C:\strehl-scratch\opps-2026-11-28\ui\`.)

---

## 2. Opportunities

### Library and subject page: polish

1. **An empty Library is a blank page.** Now: no empty branch in `ui/library-station.rs`; the only words are a caption drawn while files hover (`:1663-1673`) (`01-library-empty`). A filter with no results is equally blank. Change: a ruled placard, "No subjects yet", with three ruled actions: "Shoot one: open Capture", "Bring in folders… Ctrl O", "Drop capture folders here". Per-filter lines too ("Nothing on the rig", "Nothing to check"). Gain: a new user can reach a stack unaided. S. OBS + CODE.
2. **Station empty states speak the old model.** "A photograph begins with a stack… PROJECT / Related captures · STACK / A source bracket · RESULT / A saved photograph · New stack" (`ui/app-workspace.rs:257-270`; `03-stack-empty`, `04-develop-empty`, `05-export-empty`). Change: Subject / Stack / Render wording, plus "Open the newest render" and "Go to Library". S. OBS + CODE.
3. **Legend with four identical green swatches** ("captured, stacked, developed, exported", `01-library`). It explains order, not colour, while the cards' dashes use green, amber and grey. Change: draw the four dashes as a sequence with a state key (done / next / not yet), or move it to a hover. S. OBS.
4. **No hover help in the Library.** `ui/library-station.rs` has 0 `on_hover_text` calls and `ui/subject-page.rs` has 1. The four-dash progress, the "2 TO CHECK" tags and the depth signature are unexplained. S. CODE.
5. **List view has no column headers and about 40 % dead width.** bug-7 and bug-8 show a flat signature with no reason (`01-library-list`). Change: a ruled header (Subject · Stacks · Planes · Last · Size · Stage · Depth signature · Needs you) that sorts on click; "no evidence recorded" under blank signatures. M. OBS.
6. **Card pillarbox plates at three columns.** Thumbnails sit on a lighter plate, so grey bars frame every picture (`01-library-small`). Use the page ground or fit the cell to the picture. S. OBS.
7. **Stack names are machine identifiers** ("stack-1795476520452-8651", two rows both "107MSDCF"; `01-subject-weevil`, breadcrumb in `03-stack`). Capture has a "Stack name" field but leaving it empty yields the folder id. Change: default the title from facts ("24 Nov 15:51 · dorsal") and keep the id as secondary text. S. OBS.
8. **Stack rows cannot be told apart.** They show date, planes and renders only. Add a facts line ("153 planes · step 7 · 4-shot · ISO 100 1/8 s · 12 min · 6.0 GB") and "differs from the previous stack: step 7 to 5". S. OBS.
9. **Export tiles are blank boxes.** AVIF exports are refused a thumbnail (`ui/library-previews.rs:542-548`), and both of the owner's ticked presets are AVIF. Names truncate to "glitter-weevil-res…", hiding Web versus HDR (`01-subject-weevil`). Change: reuse the version's picture with a format tag, and elide names in the middle. S. OBS + CODE.
10. **"Stack" and "Open" carry equal weight on every stack row**, including fully exported ones, where "Stack" queues another render. Change: Open is primary; label the other "Render again" once a render exists. S. OBS.
11. **Subject page's left column is half empty** and the notes are hidden behind Edit. "On disk" gives sources in GB but renders only as a count (`01-subject-dragonfly`). Show notes inline and render sizes. S. OBS.
12. **The journal promises "with which settings" but rows carry none**, and they are not clickable (`01-subject-weevil`). Make a row open what it names and show the recipe difference. S-M. OBS.
13. **1280 px header collision**: see bug B5. S. OBS.

### Library and subject page: features

14. **Optics profiles (lens + magnification to µm per pixel).**
    - Now: scale is entered per subject in a dialog (`ui/subject-page.rs:2086-2102`, stored at `:423`). The catalog copy shows `{created}` only for all 18 subjects, so every subject reads "not calibrated".
    - The hint-bar tip says "Scale comes from the lens data recorded in the RAW" (`ui/studio-shell-bars.rs:1666-1668`), which the code contradicts (`ui/catalog-subjects.rs:73`, `:89-90`).
    - Change: named profiles, measured once from the calibration slide, chosen in Capture beside the stack name, and inherited by subject and stack.
    - Gain: a scale bar on every export, µm units in Capture (item 37), real measurement (item 81). M. CODE + OBS.
15. **Specimen metadata.** `SubjectMeta` is hero, optics (camera, lens), scale, created, plus notes (`ui/catalog-subjects.rs:35-45`, `:76-81`). Add a ruled "Specimen" block: taxon, sex or stage, locality, collector and date, collection number, preparation, and a view tag per stack (dorsal, lateral, …). It should feed search, name tokens and export metadata. M. CODE.
16. **Picks, marks and filter chips.** Search is word-match over one string; sort is Recent / Name / Size (`ui/library-station.rs:407-455`). Add pick / reject and a 0-5 mark on renders and versions, plus chips for lens, magnification, month, 4-shot, and has-HDR-export. M. CODE.
17. **Storage sheet in the Library.** The card shows one volume and "Strehl sources"; "Review storage…" jumps to Capture, where Compact lives (`ui/app-station-library.rs:393-397`). Change: a sheet per volume and per kind (sources, renders, linear masters, caches, exports), subjects sorted by size, with Compact…, "delete all but the newest render" and "clear caches". M. CODE + OBS.
18. **Light table.** Pick two to four renders or versions, of one subject or several, with synced zoom and pan. L. INF.
19. **Back up or move the library.** I found no user-facing backup; the `projects.pre-*.json` files in the state folder come from migrations. Add "Back up the library…" and "Export subject as a portable folder". M. INF.
20. **A "Missing files" filter and an offline-volume state on cards.** "Locate the sources…" exists per stack (README). S-M. INF.

### Capture: polish

21. **"started HH:MM" always shows the current time.** Bug B1. S. CODE + OBS.
22. **Start is not blocked during the one-button calibration.** Bug B3. S. CODE + OBS.
23. **Bare Enter starts a capture with no confirmation** (`ui/capture-station.rs:1357-1369`; apply at `:1736-1741`). One stray key powers the rig and commits tens of GB. Change: Ctrl+Enter as on Stack, or Enter arms a 3 s ruled countdown that Esc cancels. S. CODE.
24. **The offline Calibrate note is wrong.** "The camera host cannot take a shutter per position: update it to calibrate." appears whenever `!p.available`, including when the host is not connected (`ui/capture-plan.rs:847-851`; `02-capture-idle`). Say "Connect the rig to calibrate". S. CODE + OBS.
25. **There is no "Connect" control.** "Connect to the Pi first" is printed twice. The ways in are "SETTINGS" and a 9.5 px caps link "CAPTURES, STORAGE AND CONNECTION…" at the bottom of the inspector (`02-capture-idle`). The blocker already carries a fix (`ui/capture-preflight.rs:134`). Change: step 1 gets a primary "Connect" button. The black canvas should say what to do, and name the by-hand path: "No rig today? Shoot on the camera and bring the folder in (Ctrl O)". S. OBS + CODE.
26. **The connection and storage window is legacy egui.** It uses `CollapsingHeader`, `spinner`, `checkbox`, `colored_label` (`ui/capture-workspace.rs:2204-2231`, `:2265-2365`; opened at `ui/capture-station.rs:1479`). Its address placeholder is a specific LAN address (`:2215`). Rebuild it as a Studio sheet, or as the Setup page already specified. M. CODE (not rendered).
27. **Calibration shows one sentence and an unlabelled five-tick line** (`ui/capture-plan.rs:875-879`; texts at `ui/capture-measure.rs:558-584`; `02-capture-plan-calibrating`). The idle text promises "about 5 minutes" but nothing shows time left. Change: five named ticks (Sweep · Light · Test · Survey · Read), time left, and each measured value appearing as its stage ends. S. CODE + OBS.
28. **The Live View panel covers the subject box's lower-right handle and part of the outline** (`02-capture-plan`, `-survey`). At 1280 px it covers about a third of the picture (`02-capture-plan-small`). Dock it outside the picture, or move it to the corner farthest from the box. S-M. OBS.
29. **The Depth legend sits on the box's lower-left handle** and the box edge runs through its text (`02-capture-plan-calibrated`, `-calibrating`). Move it into the toolbar row or the rail. S. OBS.
30. **The lens toolbar is one flat row**: "Fit 100% Depth Cover Light Glints Still Peaking [slider] Auto Clear Clipping Grid Subject box Outline Magnifier". "Auto" and "Clear" belong to the outline but sit beside the peaking slider. Change: three captioned groups, LENS (one of) · AIDS · OUTLINE, with keys 1-5 for lenses to match Stack. S. OBS; the tooltips at `ui/capture-live.rs:1624-1628` are good.
31. **After calibration the inspector overflows.** Exposure and "What changes" fall below the fold and a line is cut in half at the edge (`02-capture-plan-calibrated`). Change: fold step 2's six rows into one line once accepted, and add a fold shadow. S-M. OBS.
32. **There is no single review-and-accept step.** Calibrated values arrive field by field with "● from the calibration" and per-field "Use" (`ui/capture-plan.rs:903-943`). Change: one card, "The calibration proposes: range 37,112-37,758 · step 6 (112 planes, 8.2 min, 29 GB) · 1/8 s ISO 100 · 2 highlight groups", with Accept all and Adjust, then Start. This matches the owner's one button, review, adjust, confirm. M. CODE (adoption logic not fully traced, so partly INF).
33. **Caps text links look like caps labels.** "CHECK STILLNESS (20 S)", "WHAT CHANGES", "NEW CAPTURE", "USE THE SURVEY'S BOUNDS" match "SUBJECT" and "STACK NAME" in style. Give actions one consistent mark, such as a leading chevron or a resting underline. S. OBS.
34. **A finished capture does not say what happened next.** The footer is "New capture" (primary) and "Back to the plan" (`ui/capture-flight.rs:2320-2391`), while the top bar reads "Nothing running" (`02-capture-flight-done`). Change: a "Next" row, "Stacking now · 2:10 left, Open" or "Not stacked: reason, Stack now", with "Open the stack" as primary. S. CODE + OBS.
35. **The end-of-capture review is a paragraph** (`02-capture-flight-done`). Use a four-row ruled tally (first try 88 · after a retake 4 · one shot 4 · failed every try 1) and keep the policy sentences on hover. S. OBS.
36. **The "Planes · sharp share" strip is 30 px of low-contrast grey while the flight inspector's lower half is empty** (`02-capture-flight`). Give it the bar-chart filmstrip treatment, taller and clickable. S-M. OBS.
37. **Focus units only.** "664 units", "Sharp depth 45 units", and the rail in raw counts; no µm string exists in any `capture-*.rs` (grep). With item 14, show "664 units ≈ 1.9 mm" and "step 7 ≈ 20 µm". M. CODE.
38. **Glance does not use the window.** The ring is about 410 px and the secondary text 13 px at 1680x1050 (`02-capture-glance`). Scale type with the window, colour the whole top rule when it needs you, and offer an optional chime. S. OBS.
39. **"1476.9 of about 1633.1 GB"** (`02-capture-flight-long`): switch to TB above 1,000 GB. S. OBS.
40. **1280 px collisions in pre-flight, rail and toolbar**: bug B5. S. OBS.

### Capture: features

41. **Tell me when it is done.** No toast, taskbar or sound code exists (grep for Toast, ITaskbarList, FlashWindow, request_user_attention found nothing), and "Tell my phone" was not built (studio-2 README). Add a Windows toast with "Open", taskbar progress, and an optional webhook address in Preferences. M. CODE.
42. **Setup page.** It is specified and not built (`docs/proposals/2026-11-setup-page-spec.md`). It would absorb items 25 and 26 and the optional-light path. That path is a single sentence today: "the light is switched by hand", `ui/capture-guide.rs:1468`. L. CODE.
43. **Capture presets.** "Shoot again with these settings" exists per stack; add named presets ("Small beetle 2.8x") for step policy, settle, exposure and highlight groups. S-M. INF.
44. **Views checklist.** Dorsal, lateral, ventral and head as planned stacks under one subject, each tagged. M. INF.
45. **Ghost of the last hero over live view**, for re-posing on "Shoot again". M. INF.
46. **A live scale bar and field of view in mm** on the canvas, once item 14 exists. S. INF.
47. **A "Dust" lens on the proof plane**, marking specks on the ground before a 10-minute capture. M. INF.

### Stack and engine room: polish

48. **Dead "Render 2 | vs Render 1" control.** Bug B2. Hide it (S), or build hold-to-flicker and reuse Develop's split line at the same viewport (M). CODE + OBS.
49. **Three of five lenses can never be chosen.** `available()` matches Photograph and Plane only (`ui/app-station-stack.rs:49-52`). They are still drawn, bound to keys 3-5 (`:549-551`), advertised as "1-5 lenses" in the hint bar, and the tooltip blames the render (`:230-232`). Hide them or mark them honestly. S. CODE.
50. **"0 of 6 checks need a look" overstates.** Two rows are hard-coded "Not measured" (`:1208-1217`) and three are unmarked facts (`03-stack`). Change: "1 checked · 0 need a look · 3 facts · 2 not measured", in groups. S. CODE + OBS.
51. **Check rows do nothing** (`Sense::hover`, `:1027-1029`). Give each row its action:
    - Empty planes: mark them on the rail and offer "Leave out and render again".
    - Range: hold the first and last plane.
    - Refused: list them.
    - Alignment: open its evidence.
    M. CODE.
52. **Engine wording in the Alignment row**: "ON (sidecar), reference frame 76, 153 placed / 0 refused, 0.0 s" (`:1138-1142`; `03-stack`). Rewrite as "Aligned from the saved map · anchor plane 76 · all placed". S. OBS + CODE.
53. **Renders rows show label, frames and status only** (`:1266-1276`), and the only action is open. Add date, duration, size, the recipe difference from the previous render, and a context menu (rename, delete…, set as the subject's picture, reveal). M. CODE.
54. **Recipe uses pre-Studio widgets** (`ui/controls.rs:78-133`; `03-stack-empty`: stock checkboxes, triangle disclosures, "01 Merge"). Its help text names the owner's subject ("about 1.3 times on the weevil"). Restyle it; mark settings that differ from the shown render; state each option's cost ("Save confidence map: one more full pass"). M. CODE + OBS.
55. **The filmstrip is dark and tiny**: 15 tiles of about 75x45 px for 153 planes (`03-stack`). Add a draggable strip height, display gain on previews, and density that follows the rail's zoom. Measure scrub cost before and after. M. OBS.
56. **Plane hold leaves about 200 px of height unused**, and five of the eight size maps read "100 % kept" (`03-stack-plane-held`). Fill the height and collapse the uninformative maps to one line. S. OBS.
57. **Core sample plane tiles were blank, number only**, in the offscreen render (`03-stack-hover`). Give them a "loading" or "preview unavailable" state. S. OBS (possibly an isolation artefact).
58. **The Activity log is empty for a saved render**: "Engine observations will be retained with each render." (`06-drawer-activity`). Show the saved `render.log` summary: stage times (the parser exists, `ui/render-eta.rs:1-16`), GPU or CPU fold, cache hits, Open log, Copy. S-M. OBS + CODE.
59. **Engine room.**
    - 8-9 px mono text and old terms ("CAPTURES / DIRECT FITS", "PAIR / A", "Source + final").
    - It stays dark in Lightbox (`03-engine-lightbox`).
    - The hint bar shows the Stack station's keys because `hints()` switches on station only (`ui/studio-shell-bars.rs:1691-1698`).
    Change: its own hints, an 11 px floor, plane vocabulary, theme tokens. M. OBS + CODE.
60. **1280 px collisions** (detail-size chips and status text): bug B5. S. OBS.

### Stack: features

61. **Leave planes out.** The Recipe has only "First captures" (a prefix limit, `ui/controls.rs:121`); Trim sources was not built (studio-2 README). Add drag-a-range on the rail, "Leave out planes 1-6", then Render again. M. CODE.
62. **Taskbar progress and a finish toast for renders** (with item 41). S-M. CODE.
63. **Quick look.** A half-size or every-other-plane render with its own time estimate before the full one. "Half-size TIFF" and `--draft` exist. S-M. INF.
64. **Apply this recipe to the subject's other stacks and queue them.** The queue and "Stack next" exist. S. INF.

### Develop: polish

65. **Nine unlabelled 16 px tool icons.** Keys V C I B J K R L N exist (`ui/develop-station.rs:101-113`) but the hint bar lists only B (`ui/studio-shell-bars.rs:1699-1705`). Print the key under each icon and have the hint bar follow the active tool. S. CODE + OBS.
66. **Sliders are pointer-only.** No typed value, no arrow or wheel nudge, no fine drag. Double-click resets but nothing says so (`ui/develop-style.rs:281-385`). Change: click the number to type; arrows ±1 and Shift ±10; Shift-drag for fine control; a reset mark on hover. S-M. CODE.
67. **The histogram is 64 grey luminance bins in 54 px with its caption painted over it** (`ui/develop-station.rs:1584-1626`; `04-develop`). Change: R, G, B and luma lines (colour is data here), clip flags at both ends that toggle Clipping, and a value on hover. M. CODE + OBS.
68. **Clipping marks only pure black and white** (`:919-921`). Add per-channel clipping, and out-of-gamut for a chosen export preset ("Proof as Web / Print"). M. CODE.
69. **"Display: HDR · peak 1000 nits" beside a status bar reading "SDR display"** (`04-develop`). Say "HDR photograph, shown in SDR on this display". The HDR/SDR switch appears only on an HDR display (`:925-937`). S. OBS + CODE.
70. **Versions tab.**
    - Heading "VERSIONS OF STREHL-1795477911678-55588-0" is the run folder id (`04-develop-save-version`).
    - Rows have no picture.
    - Open is a double-click or a stock-egui context menu with "Open this version" and "Carry to the new render" (`:1688-1751`).
    Change: thumbnails; rename, delete, duplicate; "compare with current"; a better automatic name than "Export batch". M. CODE + OBS.
71. **Before/After can only compare with the undeveloped render.** Let "Before" be any saved version, and add hold-to-peek. S. INF.
72. **Depth brush.** The rail is a 30 px sliver and the range is chosen blind ("Take from planes 62-91 · drag on the rail to change", `04-develop-brush`). Add a preview of the painted area from the chosen planes, and "take the range from the core sample here". M. OBS.
73. **Crop is a free frame and ±45° only** (`edit/recipe-finishing.rs:33-41`; no aspect, rotate or flip strings in `ui/develop-station.rs`). Add an aspect row (Free · Original · 3:2 · 4:5 · 1:1 · 16:9), rotate 90°, flip, and straighten along a drawn line. S-M. CODE.
74. **Heal is a click with an automatic source** ("its source is taken beside it", `:743-758`), though the tool hint says "dust and fibres". Add a draggable source and a stroke heal for fibres. M. CODE.

### Develop: features

75. **Tone and colour tools.** `Adjustments` is exposure, contrast, highlights, shadows, whites, blacks, vibrance, saturation, warmth and tint (`edit/recipe.rs:28-42`). Add a point curve, and per-hue hue / saturation / lightness (iridescent subjects need it). L. CODE.
76. **Detail by size.** The "Detail" group is one sentence, "Output sharpening belongs to each export preset" (`ui/develop-station.rs:1542-1549`). Detail strength (Natural / Safe / Crisp) is a re-render setting. Change: an eight-band equaliser on the app's own detail sizes (2-256 px) in the spectrum colours, plus noise reduction. It is distinctive, and consistent with the lenses. L. CODE.
77. **"Find dust".** Propose specks on the ground for one-click accept; the Backdrop tool already separates subject from ground (`:759-809`). M-L. INF.
78. **Match the views.** Paste or sync a develop recipe to the subject's other stacks. "Saved looks" covers presets and XMP only. M. INF.
79. **A visible history list** in Versions: steps since open, click to return. The undo journal exists (`ui/app-history.rs`). M. INF.
80. **Backdrop to a clean ground**: pure black, white, grey or gradient, plus edge defringe, using the capture's subject outline (the "Subject" link exists, `:899-905`). M. CODE.
81. **Measure tool.** With a scale, drag for µm or mm; measurements listed in Layers; optional burn-in. M. INF.
82. **Publication labels and arrows** burnt into the export; the scale-bar tool already says "and labels". M. INF.

### Export: polish

83. **History table overlap and clipping.** Bug B4. S. CODE + OBS.
84. **The destination is below the fold.** "Name and place" comes after "In every file" (`ui/export-station.rs:1006-1080`), and the footer shows only "Export 2 files · about 13 min". Put the folder in the footer line. S. CODE + OBS.
85. **Size is a drag-number** ("Long edge 2546 px", 0-65,535, `:713-732`). Change: Full · 4096 · 2560 · 2048 · Custom…, and for print, width in cm at a ppi. S-M. CODE.
86. **Encoder effort 10 makes the HDR preset "About 12 min"** (`05-export-hdr`). These are the owner's saved presets. Show the trade beside the number ("effort 6: about 1.5 min, slightly larger") so the cost is a choice. S. OBS.
87. **Estimates ignore history.** The rows say 7.8 MB and 108.1 MB while this photograph's last exports of the same names were 5 MB and 53.1 MB (`05-export`). When settings match, show "53 MB last time". S. OBS (whether the settings matched is unverified).
88. **Name tokens are {subject} {view} {preset} {date}** (`ui/export-presets.rs:31`, `:441-464`). {view} yields "result", so files are "glitter-weevil-result-Web (3).avif". Add {stack} {render} {version} {planes} {mag} and drop empty tokens. S. CODE + OBS.
89. **The table's Preset column shows "AVIF Rec.2020", not the preset's name** (`05-export`). S. OBS.
90. **"Scale bar: add one in Develop" is a dead-end disabled switch.** Make it a link to the tool, or add a default bar here once the subject has a scale. S. OBS.

### Export: features

91. **Export from a Library selection.** The selection bar offers Move, Merge and Delete only (`01-library-list`); export is for the open photograph. Add "Export N subjects' current versions with Web + HDR". M. OBS.
92. **Through-focus clip or rocking animation** from the aligned planes (MP4 or animated AVIF). L. INF.
93. **Plate.** Several views of one subject on a sheet, with scale bars, labels and a caption (taxon, magnification, planes). L. INF.
94. **Print targets.** Size in cm at a ppi, a paper-white preview, a profile choice and proof. The README states there is no ICC soft-proofing. L. CODE.
95. **Capture facts in metadata.** Lens, magnification, planes, step, 4-shot, capture date, taxon and keywords, µm per pixel. Today it writes artist, copyright, description and the software stamp (`ui/export-station.rs:892-983`). M. CODE.
96. **Gain-map JPEG**, for HDR on devices that do not show AVIF HDR. M-L. INF.
97. **Copy to clipboard and "Open in…".** S. INF.

### Cross-cutting: polish

98. **Window state is not kept.** Fixed 1440x940 start, minimum 1060x720 (`ui/main.rs:680-686`); eframe's persistence feature is off (`crates/strehl-ui/Cargo.toml:31`). `studio.json` holds the station and inspector width only. Save size, position, maximised, monitor, and zoom per station. S. CODE.
99. **No keys for the stations.** The handlers are Ctrl K, F, E and Esc (`ui/studio-shell.rs:1187-1224`). Add Ctrl+1…5. S. CODE.
100. **No zoom keys anywhere.** No +, −, 0 or Z handlers in the key grep. Add Z (fit / 100 %), Ctrl+0, Ctrl+1 and +/− in every viewer. S. CODE.
101. **No shortcut sheet.** The hint bar holds 3-7 keys, and several real keys appear nowhere (tool keys; G and Space in flight, `ui/capture-flight.rs:1572-1575`). Add a `?` overlay generated from one key table. S-M. CODE.
102. **The palette has about 20 commands** (`ui/studio-shell-bars.rs:1318-1415`). Missing: Render again, Develop this render, Export ticked presets, Save version, New subject, lenses, Before/After, Fit / 100 %, Calibrate, Start / Pause, Glance, Reveal, Copy diagnostics. S-M. CODE + OBS.
103. **Preferences holds six settings** (`06-preferences`). Add default folders, units, text size, fold device and thread cap, cache sizes with Clear, notifications, and HDR behaviour. A developer note ("Views not yet redrawn for Studio 2 keep the Graphite palette on Lightbox") is shown to the user under Activity. M. OBS.
104. **Text size.** 9.5 px caps in places (`ui/export-station.rs:1224`), 8-9 px in the engine room, no scale control, and no AccessKit (`Cargo.toml:31`). Add a 90-150 % scale and an 11 px floor. M. CODE + OBS.
105. **Legacy surfaces inside the new shell.**
    - Project tree: "project / result / photos", thumbnails touching text (`06-drawer-projects`).
    - Agent drawer: "Circle an issue in Edit" (`06-drawer-agent`).
    - Recipe, the connection window, the engine room.
    Retire the Project tree (the Library replaces it) and restyle the rest. M-L. OBS.
106. **One vocabulary.** "photos", "frames", "captures", "planes", "result", "render" and "Projects" all appear. Examples: "Stack these photos", "{n} frames", "No longer in Projects" (`ui/app-station-stack.rs:1267-1273`); "projects, stacks and saved renders" (`ui/studio-shell-bars.rs:1654`). Fix a glossary and sweep the strings. S-M. CODE.
107. **About and diagnostics.** The version is one grey line in the Strehl menu (`ui/studio-shell-bars.rs:672`) with no build id. Add an About sheet: build id, GPU and backend, fold mode, cache paths, host version, Copy diagnostics, Open log folder. S. CODE.
108. **A crash leaves no trace.** There is no panic hook (grep). Interrupted renders are marked (`ui/catalog-subjects.rs:749-754`) and edits have recovery files (`ui/edit-workspace.rs:127-130`). Add a crash report file and a next-launch notice with "Copy report · Resume the queue". S-M. CODE.
109. **Hover help is thin.** 245 hover texts across about 141k lines. Add an "Alt shows every label" legend mode for icon controls and caps tags. M. CODE.

### Cross-cutting: features

110. **Try the studio without a rig.** The synthetic capture fixtures already exist (`ui/capture-fixture.rs`). Offer "Sample subject" from the empty Library, walking Capture, Stack, Develop and Export. M. CODE.
111. **Glossary popovers.** Click any caps label ("kept", "detail size", "one shot", "proof", "sharp depth", "glints") for its two-line definition. M. INF.
112. **Second monitor.** Detach the photograph, or put Glance on another display. M-L. INF.
113. **Undo for the capture plan** (marks, step, "Use"), and the undo label always visible. Whether these are journaled today is unverified. M. INF.
114. **Show the installed build and offer the newer package** when one sits in the known folder. S-M. INF.

### Agent and control interface

**What a client can do.** Snapshot, probe, preview (1024 px cap), select; settings, develop and regions; adaptive develop; start, queue and cancel stacks; versions; single-file export; create, rename and move in the library; subject meta; import from granted folders; multi-stack sessions; capture commands, calibrate, prove, pin a core sample, compact (`ui/agent-interface.rs:99-360`).

115. **Export cannot resize, sharpen, add the scale bar, write the words, or use a preset** (`:250-261`). Add `export_presets`. S-M. CODE.
116. **No delete or merge operation.** Add `remove_node` with the same opt-in file policy and undo. M. CODE.
117. **No way to stage the screen** (station, subject, lens, plane hold) and no screenshot of the live window; only `open_capture` and `set_view` exist. Add `set_route` and a workspace screenshot. M. CODE.
118. **The human cannot see or stop an agent at a glance.** The drawer has a collapsed "Changes made by agent" (`06-drawer-agent`). Add a live trail with per-step undo, and a top-bar mark with Pause / Revoke while a session is attached. M. OBS + INF.
119. **Recorded gaps**: `import_stack` ignores `name` with `parent_id`, and JPEG defaults to Rec.2020 (`experiments/desktop-studio-2-impl/README.md:105-107`). S. CODE (from the doc).

---

## 3. Likely bugs and inconsistencies

- **B1. Flight "started" time is wrong.** `started` is `style::local_time_in(-elapsed)` (`ui/capture-flight.rs:1723-1726`), and `local_time_in` clamps with `seconds.max(0.0)` (`ui/capture-style.rs:754-757`). It therefore always prints the current time. `02-capture-flight` shows "started 01:28" with 61 planes done at 5.6 s each. `02-capture-flight-done` shows "started 01:28" beside "TOOK 10:02 · ENDED 01:28".
- **B2. Dead compare control.** `let mut shown = 0; w::segmented("stack-compare", …)` discards its result. Its tooltip reads "Compare two renders arrives with the Renders tab's two-up (spec 7.2)" (`ui/app-station-stack.rs:284-306`; drawn in `03-stack-old`).
- **B3. Start is live during the calibration pass.** `start_blockers` tests `ui.calibration.running()` only (`ui/capture-preflight.rs:223`), while `calibrating()` also covers `pass.running()` (`ui/capture-workspace.rs:270-272`). `02-capture-plan-calibrating` shows "Ready" and an enabled Start stack; Enter also starts. Whether the host refuses is unverified.
- **B4. Export history overlap.** Fixed column offsets `[0, 228, 407, 593, 812, 925]` with unclipped file names (`ui/export-station.rs:1217-1247`). "glitter-weevil-result-HDR (2).avif" runs into the Preset column, and "EXPORT AGAIN" touches the panel edge (`05-export`).
- **B5. Collisions at 1280x800** (the minimum is 1060x720, `ui/main.rs:683`):
  - Library: the counts run under the search field (`01-library-small`).
  - Stack: detail sizes 128 and 256 sit under "Fit / 100 %", and the status text overprints "E engine room" (`03-stack-small`).
  - Capture: "Subject" overprints "Ready"; "+128" overprints "SCALE"; "Magnifier 5." is clipped; the Live badge covers the subject-box caption (`02-capture-plan-small`).
- **B6.** Offline Calibrate note blames an outdated host (`ui/capture-plan.rs:847-851`).
- **B7.** The Live View panel hides the subject box's lower-right handle; the Depth legend sits on the lower-left handle (`02-capture-plan`, `-calibrated`, `-calibrating`).
- **B8.** Lenses 3-5 are advertised and can never be selected; the tooltip is misleading (`ui/app-station-stack.rs:49-52`, `:230-232`; hint bar).
- **B9.** "of 6 checks" counts rows that are hard-coded "Not measured" (`:1208-1217`).
- **B10.** The subject page tip "Scale comes from the lens data recorded in the RAW" (`ui/studio-shell-bars.rs:1666-1668`) is contradicted by `ui/catalog-subjects.rs:73`, `:89-90`.
- **B11.** The engine room shows the Stack station's hints (`ui/studio-shell-bars.rs:1691-1698`).
- **B12.** AVIF exports show blank tiles on the subject page (`ui/library-previews.rs:542-548`).
- **B13.** A developer note is shown in Preferences, under the wrong heading (`06-preferences`).
- **B14.** Old words: "PROJECT / source bracket / RESULT" (`ui/app-workspace.rs:257-270`), "No longer in Projects" (`ui/app-station-stack.rs:1267`), "Circle an issue in Edit" (`06-drawer-agent`), the Project tree drawer.
- **B15.** Capture inspector text is cut mid-line at the fold (`02-capture-plan-calibrated`, `-survey`).
- **B16.** "WHAT CHANGES" sits on its own line in one state and at a paragraph's end in another (`02-capture-plan` versus `-survey`).
- **B17.** Delete sheet: "2 Exported files written elsewhere…" has a stray capital (`01-library-delete-sources`).
- **B18.** Recipe help text names the owner's subject ("on the weevil", `03-stack-empty`); the address placeholder is a specific LAN address (`ui/capture-workspace.rs:2215`).
- **B19.** Versions heading and breadcrumbs print run and stack folder ids (`04-develop-save-version`, `03-stack`).
- **B20.** Core sample plane tiles were blank in the offscreen render (`03-stack-hover`); unverified live.

---

## 4. Top fifteen by value for effort

1. **Fix the flight "started" time** (B1 / item 21). S.
2. **Block Start during the calibration pass, and make Enter deliberate** (B3 / items 22-23). S.
3. **Empty states for the Library and the stations** (items 1-2). S.
4. **A finished capture says what happened next, with "Open the stack" as primary** (item 34). S.
5. **Calibration progress with named stages and time left** (item 27). S.
6. **Remove the three false promises on Stack**: the dead compare control, lenses 3-5, and the "of 6 checks" count (items 48-50). S.
7. **Fix the 1280 px collisions and the export table** (B4, B5). S.
8. **Keep window size, position and zoom** (item 98). S.
9. **Windows toast and taskbar progress when a capture, stack or long export ends** (items 41, 62). S-M.
10. **Optics profiles**, giving a scale on every subject, µm in Capture and a live scale-bar switch (items 14, 37, 90). M.
11. **Readable stack names and a facts line; AVIF export tiles** (items 7-9). S.
12. **Sliders: typed values, arrow keys, fine drag, visible reset** (item 66). S-M.
13. **Keys: a `?` sheet, station keys, zoom keys, tool letters on the strip** (items 65, 99-101). S-M.
14. **Checks that act, and Renders rows with facts plus a hold-to-flicker A/B** (items 48, 51, 53). M.
15. **A real Connect button, the by-hand line on the idle canvas, and the offline Calibrate wording** (items 24-25). S.
