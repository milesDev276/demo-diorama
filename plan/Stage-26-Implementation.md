# Stage 26 — Print Export: One Piece (Implementation Plan)

Follows [Stage-25-Implementation.md](Stage-25-Implementation.md) (more
buildings, part two). Implements the roadmap's first print stage
([Product-Roadmap.md](Product-Roadmap.md) §3, "Print export: one piece",
numbered 24 there), moved ahead of the backend as that section allows.

> **User request (2026-12-14):** "Tôi đã merge stage 25 và hãy lên kế hoạch
> cho stage 26". A first draft proposed a fifth starter (Night Laundry).
> The user answered that the work felt like a loop of making assets and
> asked for a step up. Of three directions offered (print export, putting
> the app online, the backend), Claude recommended print export and
> explained 3D printing from the start. The user then proposed dropping the
> utility pole and the power lines and keeping only street lights. Claude
> showed that at 1:150 the pole (2.3–1.3 mm) prints better than the street
> light (1.0–0.67 mm, a 0.48 mm arm), and proposed: **in the app, keep
> everything; in the print file, drop the power lines, keep the pole's
> shaft without its small parts, and thicken the street light.** The
> user: "Tôi chốt phương án này".
>
> The Night Laundry starter stays a candidate in HANDOFF §7.
>
> **Material (2026-12-14, after the first draft):** the user found resin
> too dear and asked for the basic material a beginner prints with. The
> default is therefore **FDM in PLA** (the common filament printer) at
> **1:100**, where the same 0.12 m minimum of D2 prints 1.2 mm thick;
> resin stays as the second choice for finer prints.

**Goal:** one button turns the open diorama into a file a print service
accepts: a single solid piece at a chosen scale, in millimeters, standing
on its own base. Nothing in the editor's look changes. The file is opened
and checked here; the test print itself is the user's to order.

Branch: `stage26-print-export`, cut from `origin/main` at `e542286`
(Stage 25 merged) on 2026-12-14.

**Status (2026-12-14):** approved and implemented. The user: "Tôi đang
trong giai đoạn testing nên cứ chọn những option tối ưu cho người mới là
được, có số liệu thực tế tôi sẽ quyết định tiếp" — pick what is best for a
beginner; they decide further once there are real numbers. Section 5 records
the settled values; they change D2–D4 as noted there.

---

## 0. What Was Found (code, `main` at `e542286`)

1. **Every model is a Blender script** (`art/blender/assets/**`, built by
   `art/blender/build.py`) made of `MeshBuilder` primitives (`box`,
   `cylinder`, `sphere`, `blob`, `tube`, `extrude`, `solid`;
   `art/blender/lib/builder.py`). A GLB's origin is its ground contact
   point, in meters, and the app places it with no extra transform
   (`objects/GltfAsset.tsx`). So a print version of any asset can be built
   by the same script, and placed by the same numbers.
2. **The procedural parts have pure geometry builders:**
   `buildBuildingGeometry` (the modular building, from its module GLBs),
   `buildSurfaceGeometry` (the plot's ground from the surface map),
   `buildCornerSurfaces` (the corner base). `PowerLine`, `RoadMarking` and
   `ScatterLayer` are components with no print meaning.
3. **Material slots** (`lib/materials.py`): `base`, `emissive`, `printed`,
   `foliage`, `glass`, `paint`. Glass is a thin pane with nothing to print.
4. **Thin parts, measured in the scripts, at 1:150** (1 m = 6.67 mm):

   | Part | Real | Printed |
   |---|---|---|
   | Utility pole shaft (r 0.17 → 0.095 m) | 34 → 19 cm | 2.3 → 1.3 mm |
   | Pole insulators, braces (r 0.018–0.055 m) | 3.6–11 cm | 0.2–0.7 mm |
   | Power line | ≈ 2 cm | 0.13 mm |
   | Street light shaft (r 0.075 → 0.05 m) | 15 → 10 cm | 1.0 → 0.67 mm |
   | Street light arm (r 0.036 m) | 7 cm | 0.48 mm |

   Fine resin printing holds about 0.5 mm walls; a part standing free
   should be about **0.8 mm** to survive cleaning and shipping. **FDM
   (PLA, a 0.4 mm nozzle, 0.2 mm layers)**, the cheap beginner's process,
   needs about **1.2 mm** for a free-standing rod, loses detail under
   about 0.4 mm, shows its layers, and prints overhangs (eaves, awnings,
   balconies, a lamp arm) on supports the slicer or the print service adds
   and the user breaks off. Common FDM beds are about 220–256 mm square.
5. **No new library is needed:** three r184 ships `STLExporter` and
   `fflate` (`three/examples/jsm/...`), which is enough to write STL and
   3MF (3MF is a zip holding an XML mesh).
6. **The editor's Export** (`EditorToolbar.tsx`) downloads the scene JSON.
   Nothing exports geometry yet.

---

## 1. Decisions

### D1 — What goes into the print file

The print file is built **from the scene data** (CLAUDE.md §10), not by
reading back the rendered Three.js scene: every visible object's world
matrix is composed from its `position`, `rotation`, `scale` and its
parent's (attached objects), exactly as `DioramaObject` nests them.

| Scene part | In the print |
|---|---|
| GLB assets | Their **print model** (D2), runs laid out as `runPieceOffsets` does |
| Modular building | `buildBuildingGeometry` with the modules' print models |
| Plot / corner base | The ground surface (curbs, sidewalks, levels) on a solid **base slab** (D4) |
| Power lines | **Dropped** |
| Road markings, scatter (grass, leaves, pebbles, weeds) | **Dropped** (flat paint, or too small) |
| Glass slot | **Dropped** (the room behind it stays) |
| Hidden objects | **Dropped**, as on screen |
| Glow, weather, sky, plinth finish, signs' text | Not geometry; nothing to print |

A per-asset rule lives in the registry, next to `paint` and `sign`:
`print?: "drop"`; without it the asset is printed from its print model.
The editor looks exactly as before.

### D2 — Print models, built by the same Blender scripts

`build.py` gets a `--print` mode. It runs each asset's script again with
`MeshBuilder` in print mode and writes geometry only (no materials, no
textures) to `public/models/print/<category>/<name>.glb`, loaded only when
a print file is made.

In print mode, `MeshBuilder`:

* **thickens rods:** a `cylinder`, `tube` or `sphere` thinner than
  **0.12 m** across (**1.2 mm at 1:100 for FDM**, 0.8 mm at 1:150 for
  resin) is made 0.12 m across. This is what
  thickens the street light's shaft and arm, a fence's posts, a sign's pole
  and a bicycle's frame;
* **drops tagged parts:** a new keyword `printable=False` on any primitive
  leaves it out. It is set on the parts that would only print as blobs:
  the utility pole's insulators, braces and transformer fittings; the
  street light's lamp panel; small knobs and handles;
* **drops the `glass` slot**;
* **leaves boxes and extrusions as they are.** A thin box is almost always
  a detail on a solid wall (a window frame, a plate); it prints as a small
  relief or not at all, and making it 0.8 mm thick would bloat every
  facade. (A per-part opt-in for free-standing panels was planned and left
  out: the audit found no asset that needs it yet.)

**An audit report** comes out of the same run: per asset, every remaining
part under 0.12 m that stands free, its size in millimeters at 1:100.
It decides where `printable=False` goes, and it is kept in
this file's section 6 as a table (asset → kept / thickened / dropped
parts).

### D3 — The Print dialog

**Export → Print file…** in the editor toolbar's export menu (the scene
JSON stays as it is, beside it). A small dialog:

* **Material:** **FDM — PLA (basic, cheap)**, or Resin (fine detail,
  dearer). It sets the smallest printable rod (1.2 mm / 0.8 mm) and the
  suggested scale; it does not change the geometry.
* **Scale:** **1:100** (the FDM default), 1:150 (N gauge, the resin
  default), 1:87 (HO). Choosing a material moves the scale to its default.
* **Format:** **3MF** (units in the file, one object), STL (binary,
  millimeters).
* **Size**, shown live: the printed base in millimeters (a 24 × 16 m plot
  is 240 × 160 mm at 1:100, 160 × 107 mm at 1:150) and the tallest point.
* **Warnings** (shown, never blocking): the rods would be thinner than the
  material's minimum at this scale (FDM below 1:100); the base is larger
  than a common FDM bed (250 × 210 mm), so a print service or a big
  printer is needed; for FDM, overhangs will be printed on supports.
* A one-line note of what is left out (power lines, markings, glass,
  grass) and that the print is one color, to be painted by hand.
* **Make file** builds the mesh (loading the print models, a few seconds
  at most, with a busy state), then downloads
  `<diorama name>-1-100.3mf`.
* The last material and scale are remembered as an editor preference
  (not in the scene).

Keyboard reachable, Esc closes, the same look as the New Diorama dialog.
Not available in Preview, like the other editing actions.

### D4 — The piece

* **One piece:** every part's triangles go into one mesh, one object in
  the 3MF. Parts touch or overlap, as on screen (a car on the road, an AC
  unit on a wall); print services and slicers union overlapping closed
  shells, so the export does not compute a boolean union.
* **Base slab:** a solid block under the whole base, **3 mm** thick at any
  scale, its top flush with the lowest ground level, so the ground's curbs
  and raised sidewalks sit on it and the piece is rigid.
* **Axes and units:** millimeters, Z up (Three.js Y up is turned), the
  base's center at the origin, the slab's bottom at Z = 0.
* **Everything above the slab must touch something:** a part floating in
  the scene (an object raised off the ground) is reported in the dialog by
  name and still exported; the slicer would print it as a loose piece.

### D5 — Files and code layout

A new `features/diorama/print/` folder:

* `printScene.ts` — scene data → one `BufferGeometry` in millimeters (D1,
  D4); pure, no React.
* `printModels.ts` — loads and caches the print GLBs.
* `printExport.ts` — STL through `STLExporter`, 3MF through `fflate`
  (the `3D/3dmodel.model` mesh, `[Content_Types].xml`, `_rels/.rels`).
* `PrintDialog.tsx` — D3.

---

## 2. Files

* New:
  * `features/diorama/print/printScene.ts`, `printModels.ts`,
    `printExport.ts`, `printSettings.ts`, `PrintDialog.tsx`;
  * `art/print_audit.json` (what print mode did to each asset);
  * `public/models/print/**` (one geometry-only GLB per Blender asset,
    including the building modules).
* Changed:
  * `art/blender/lib/builder.py` (print mode: thickening, `printable=False`,
    no glass, capped tubes), `art/blender/build.py` (`--print`, the
    audit report); asset scripts only where a part gets a print tag
    (utility pole, street light and what the audit finds);
  * `assets/assetRegistry.ts` (`print: "drop"` on `powerLine`, the road
    markings and the scatter layer; the print model path);
  * `components/EditorToolbar.tsx` (a "Print file" button beside Export);
  * `objects/building/buildingGeometry.ts` (`buildingPrintCore`, the solid
    core of D4).
* Docs: this file, `HANDOFF.md`, `Product-Roadmap.md` (the print stage
  done, renumbered), the Blender pipeline notes.

## 3. Out of Scope

* Parts printed separately and an assembly sheet (the roadmap's print kit).
* Color in the file, decals for signs and road markings.
* Ordering a print from inside the app; price estimates.
* Support placement, print orientation, splitting a base too big for a
  bed; hollowing the piece to save resin.
* A boolean union of the parts; a full printability check in the app.
* Any change to how the editor or Preview look; backend work.

## 4. Verification

1. `npm run lint`, `npx tsc --noEmit`, `npm run build`.
2. **Blender:** `build.py --print all` passes; the audit report read and
   acted on; the print models of the utility pole, the street light, a
   bicycle, a fence run and one building rendered and looked at beside
   their normal versions.
3. **Each of the four starters** exported with FDM at 1:100 as 3MF and
   STL:
   * the STL imported into Blender: size in millimeters as the dialog
     said, base center at the origin, slab bottom at Z = 0; every loose
     part is closed (no open edges); renders from four sides looked at
     (no power lines, no markings, the poles and lights standing);
   * the 3MF unzipped and its XML parsed: unit `millimeter`, one object,
     the same triangle count as the STL;
   * file sizes and the time to make the file written down.
4. Resin at 1:150 and 1:87 on one starter: the size scales as expected;
   FDM at 1:150 shows the thin-rod warning; a 24 × 16 m plot at 1:100
   shows the bed-size warning.
5. A hidden object and a floating object: the first is left out, the
   second is named in the dialog.
6. The editor and Preview of the four starters before and after match
   pixel for pixel (nothing visible changed), and the normal GLBs are
   byte-identical (print mode does not touch them).
7. Dialog: keyboard only, Esc, busy state; no page errors.
8. **The user** opens one file in a free slicer (PrusaSlicer, Bambu
   Studio or Lychee) or uploads it to a print service's quote page, and
   orders a test print when they choose. Not a condition for merging.

## 5. Open Questions — Settled for a Beginner (2026-12-14)

The user asked for the options best suited to someone printing for the
first time. Each is chosen so that the first print is the least likely to
fail, and each is a setting that real numbers can change later:

1. **Default material and scale: FDM PLA at 1:120.** A full 24 × 16 m
   plot is 200 × 133 mm: it fits nearly every printer's bed and is cheap in
   a shop. (1:100 would need a large bed; resin at 1:150 stays a choice.)
2. **Default format: STL.** Every printer, slicer and print shop takes it;
   3MF stays a choice. (The plan's default was 3MF.)
3. **People and bicycles: left out by default**, one checkbox to include
   them. At 1:120 a person is 14 mm tall and prints in FDM as a fragile
   blob.
4. **Minimum rod: 0.15 m in the world** (1.25 mm at 1:120), and only rods at
   least 0.45 m long are thickened (shorter thin parts are details on
   something else; thickening them would bloat knobs and bolts). Boxes are
   never thickened. This replaces the 0.12 m of D2.
5. **Base slab: 5 mm**: stiffer, warps less on an FDM bed.

---

## 6. Results (2026-12-14)

### Built

* **Blender print mode** (`lib/builder.py`, `build.py --print`,
  `lib/finish.py export_print_glb`): 66 print models (every asset but the
  four scatter kinds) in `public/models/print/`, **1.5 MB** in all. Glass and
  parts marked `printable=False` are left out; a cylinder or tube at least
  0.45 m long and under 0.15 m across is made 0.15 m across; open tube ends
  are capped (the fence's wires were open). Per-asset numbers are in
  `art/print_audit.json`. In normal mode the builder's output is byte for
  byte what it was (the street light, pole and bicycle GLBs were rebuilt
  with the old and the new builder and compared).
* **Utility pole:** the step bolts, crossarm, braces, insulators, rack,
  cable clamp, transformer fins, bushings and leads are `printable=False`
  (39 parts); the shaft, its bands and the transformer stay. **Street
  light:** shaft and arm thickened from 0.10–0.15 m and 0.07 m to 0.15 m.
* **Registry:** `print: "drop"` on the power line, the four road markings
  and the scatter layer; `print: "figure"` on the eight people, the cat and
  the bicycle.
* **App:** `features/diorama/print/` (D1–D5) and a **Print file** button
  beside Export. The dialog follows section 5's values: FDM · PLA, 1:120,
  STL, no figures; resin, 1:87 / 1:100 / 1:150 and 3MF are choices; the
  last choice is remembered.
* The modular building gets a solid core in the print (`buildingPrintCore`).

### Measured (the four starters, FDM, 1:120, without figures)

| Starter | Piece (mm) | Triangles | STL | 3MF |
|---|---|---|---|---|
| Autumn Street Corner | 145 × 143 × 98 | 64,102 | 3.1 MB | — |
| Back Street | 200 × 133 × 98 | 76,434 | 3.6 MB | 0.7 MB |
| Residential Lane | 201 × 133 × 88 | 49,024 | 2.3 MB | — |
| Old Shopping Street | 219 × 133 × 121 | 50,792 | 2.4 MB | 0.6 MB (with figures) |

* Measured before the review fixes. After them (the ground as a slab plus
  boxes, see below): Autumn Street Corner 59,854 triangles / 2.9 MB, Old
  Shopping Street 44,536 / 2.1 MB, same sizes; the other two were not
  re-measured and are a few thousand triangles smaller too.
* Old Shopping Street is 219 mm wide on a 200 mm base: the tree in the
  walled lot reaches 2.3 m past the plot's edge. The dialog's bed warning
  uses the made piece's footprint for this reason.
* Making a file takes 0.3–1.6 s once the print models are in the browser's
  cache. The first file of a session in the dev server took up to 100 s in
  headless Chrome with software WebGL (the models load while the canvas
  renders); not measured in a normal browser.
* People and bicycles add about 6,000–16,000 triangles (Back Street:
  76,434 → 82,104).

### Verified

* `npx tsc --noEmit` clean, `npm run lint` clean, `npm run build` passes.
* Every STL imported into Blender: the size matches the dialog, the base is
  centered, its underside at Z = 0, **no open shells and no open edges**
  (after the tube caps); edges shared by more than two faces are where
  separate parts touch, which slicers union. Rendered from four sides and
  looked at: the base slab with the road a step lower, poles standing
  without wires, the street lights' thickened arms, buildings solid.
* The 3MF unzipped and parsed: `unit="millimeter"`, one object, one build
  item, the STL's triangles less the degenerate ones (82,104 → 82,016).
* A hidden vending machine is left out; a kei car raised 4 m is named in
  the dialog as a loose piece. FDM at 1:150 shows the thin-rod warning.
* The dialog: focus starts on the first choice, Delete does not reach the
  editor behind it, Esc closes it.
* The editor and Preview are not changed: no rendering code was touched,
  and the normal GLBs are byte-identical.

### Review fixes (`/code-review`, 2026-12-14)

* The editor's shortcuts reached the scene when the focus left the dialog
  (a click on its text): the dialog now holds every key in a window
  capture-phase listener. Checked: with the focus on the page body, Delete
  and Ctrl+Z change nothing, Esc closes the dialog.
* The ground was one welded solid, which shares an edge among four faces
  where two raised cells touch only at a corner: it is now a slab plus one
  closed box per run of raised cells. Checked on a checkerboard of road and
  lot cells, and on two starters: no open shells.
* An object beside the base counted as standing on the ground: the loose
  check now asks for the base under it (a ginkgo moved to x = 20 is named).
* The choices are disabled while a file is being made; a neutral error
  message; small files in KB; `build.py --print` fails if the app's
  `PRINT_MODEL_MIN_ROD` is not `PRINT_MIN`.

### Not verified

* Not tried in the user's own browser; no slicer was run here, and nothing
  has been printed. The test print is the user's (section 4 item 8).
