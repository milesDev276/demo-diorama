# Stage 25 — More Buildings, Part Two (Implementation Plan)

Follows [Stage-24-Implementation.md](Stage-24-Implementation.md) (more
buildings: the workshop, the old shop, two building presets, the Old
Shopping Street starter).

> **User request (2026-11-11):** "tôi đã merge 24 bạn hãy lên kế hoạch 25":
> plan Stage 25. A first draft took the UI candidate HANDOFF §7 has carried
> since Stage 19 (figure outfit colors and more editable signs); the user
> answered "tôi nghĩ là building típ": keep adding buildings. Outfits and
> signs stay a candidate in HANDOFF §7.

**Goal:** three more ordinary buildings, each a kind of street the town
cannot build yet: a narrow three-storey house with a garage under it (the
modern residential street), a coin laundry (the bright box that stays lit
at night), and a 町家-style shop with lattice and noren (the old town). No
scene-data change, no editor UI change, no new starter.

Branch: `stage25-more-buildings`, cut from `stage24-more-buildings` at
`240999b` on 2026-11-11. **`origin/main` was still at `55c4fb5` (Stage 23)
when the branch was cut:** Stage 24's PR has to be merged on GitHub before
Stage 25's PR is opened, or Stage 25's PR will carry Stage 24 too.

**Status (2026-12-14):** implemented; PR open. The defaults of section 5 were used.

---

## 0. What Was Found (code, `stage24-more-buildings` at `240999b`)

1. **The Buildings section holds 11 entries:** the modular building and its
   four presets (Shop-house 3F, House 2F, Apartment Block 4F, Narrow
   Building 4F), and seven fixed models — house (2F), small shop, wooden
   apartment, traditional house, konbini, workshop, old shop.
2. **What a Japanese street has that the library lacks:**
   * **Modern residential:** the only house is a 1990s-style two-storey
     house with a pitched tile roof. The 3-storey 狭小住宅 with a built-in
     garage under a mono-pitch metal roof — the most common new house in
     any Japanese city — is missing, and no building has room for a car.
   * **A shop that is lit all night** apart from the konbini: the coin
     laundry (コインランドリー), white light through a glass front, rows of
     machines, a bench.
   * **The old town:** the traditional house is a farmhouse-like 平屋. A
     town-house shop (町家) — lattice front, a low upper floor with
     plaster slit windows, a tile eave, noren in the doorway — is the
     古民家-style shop HANDOFF §7 has listed since Stage 16.
3. **The pattern is proven** (Stage 15 and 24): a fixed GLB per building,
   ≤ 6,000 tris, ≤ 4 material slots, a `glow`, an optional `paint` region
   and one editable `sign` cell. Stage 24's two came out at ≈ 3,500 tris.
4. **The atlas has room:** x 368–808 from y 784 (440 × 232), x 824–1016
   from y 792 (192 × 224).

---

## 1. Decisions

### D1 — Three fixed buildings

| Type | GLB | Size (m) | What it is |
|---|---|---|---|
| `garageHouse` | `building_house_garage_01` | ≈ 5.5 × 8.2, ≈ 9.4 tall | 狭小住宅 with a built-in garage (ビルトインガレージ): a three-storey box in vertical metal siding under a mono-pitch (片流れ) galvalume roof sloping to the back. Ground floor: an open garage bay (≈ 2.7 m wide, 5.2 m deep, a dark concrete floor and a ceiling lamp) big enough for the `keiCar`, and the entrance door under a small flat canopy beside it. 2F: a wide window and a shallow balcony with a slatted metal screen and an AC unit; 3F: two smaller windows. Vent hoods, a downpipe, a small name plate by the door. |
| `laundromat` | `building_laundromat_01` | ≈ 5.5 × 7.3, ≈ 3.8 tall | コインランドリー: a one-storey flat-roofed box with a full glass front and a sliding door. Inside, behind the glass: front-load washers along one wall, stacked dryers along the other, a folding table, a bench and a small detergent vending unit. A sign band over the glass with the name; an AC unit on the roof, a bicycle-parking strip marked on the pavement is left to the user. |
| `machiyaShop` | `building_machiya_01` | ≈ 5.5 × 8.2, ≈ 6.8 tall | 町家 shop: a two-storey wooden town house. Ground floor: dark wooden lattice (格子) on both sides of an open doorway hung with an indigo noren carrying the shop's name; a tile eave (一階庇) across the front. Above it a low upper floor (厨子二階) in plaster with two slit windows (虫籠窓); a tile gable roof with the ridge along the street. A bench (床几) and a planter by the door. |

* Style rules as before: benchmark `prop_vending_machine_01`, no baked AO
  or grime (`WEATHER = {"ao_strength": 0.0, "grime_strength": 0.0}`),
  simple bevelled shapes, at most four material slots, front faces −Y in
  Blender. Budgets: **6,000 tris** each.
* **Fixed models, not presets,** as in Stage 15 D1 and Stage 24 D1: a garage
  bay, a laundry room or a lattice front is nothing the modular building
  makes. Nothing attaches to them (Stage 5 D4).
* **Slots:**
  * garage house: base, emissive (lit windows, the garage lamp), paint,
    printed (the name plate);
  * laundromat: base, emissive (the ceiling lights, the machines' doors),
    glass (the front), printed (the sign band);
  * machiya: base, emissive (light through the lattice and slit windows),
    printed (the noren).
* **Paint (Stage 19):** the garage house's siding (the `siding` swatches,
  its modeled color first). The laundromat keeps its white box, the machiya
  its wood and plaster (no paint).
* **Editable signs (Stage 19):** new atlas cells in the free room (§0.4),
  in `SIGN_TEXTS` and the registry's `sign`:

  | Cell | Size | Default | maxLength | Lit |
  |---|---|---|---|---|
  | `laundry_sign` | 432 × 72 | コインランドリー | 8 | yes (0.8) |
  | `machiya_noren` | 192 × 128 | 甘味処 (white on indigo, across the noren's panels) | 4 | no |

  The garage house's name plate reuses the existing `name_plate` cell
  (fixed text, as on the house), so it adds no editable sign.
* **After dark:** a warm `glow` from the garage house's garage lamp and
  windows; a cold, bright `glow` from the laundromat's room (it is the
  brightest thing on a night street, as the konbini is); a warm, low one
  from behind the machiya's lattice. The pool stays at eight lights.
* Palette: reuse what exists; add only what is missing (the galvalume roof
  and siding gray, the machiya's dark lattice wood, a laundry white).

### D2 — No new starter

The three go into the library (with thumbnails) only. The four starters
are not changed, so their preview images stay as they are. A fifth
starter that uses them (a quiet residential street with the garage house
and the coin laundry, or an old-town street with the machiya) can be its
own stage (§5 question 2).

---

## 2. Files

* New:
  * `art/blender/assets/buildings/building_house_garage_01.py`,
    `building_laundromat_01.py`, `building_machiya_01.py`; their GLBs
    under `public/models/buildings/` and previews under `art/previews/`.
* Changed:
  * `types/diorama.types.ts` (three object types),
    `assets/assetRegistry.ts` (three entries: icon, footprint, glow,
    paint, sign, tags).
  * `utils/palette.ts`; `objects/textures/atlasLayout.json` and
    `objects/textures/graphicsAtlas.ts` (two cells, one of them lit).
  * `public/thumbnails/*.webp`, `assets/thumbnails.json` (three new items).
* Docs: this file, `HANDOFF.md`, `Product-Roadmap.md`.

## 3. Out of Scope

* Rooms upstairs in any of the three; doors that open; a garage shutter.
* A new starter (D2); changes to the existing starters.
* A shutter that opens and closes on the workshop; paint on the old shop.
* Figure outfit colors, more editable signs on existing assets, Preview
  camera work, 3D-print export, any backend work.

## 4. Verification

1. `build.py` for the three assets: triangle budget and draw calls pass;
   each Blender preview looked at beside the house, the shop and the
   traditional house.
2. `npm run lint`, `npx tsc --noEmit`, `npm run build`.
3. **Scale:** a plot with the three beside `house`, `shop`, `oldShop`, the
   kei car and the pedestrian: door heights, floor heights and the eaves
   read consistently; the `keiCar` placed inside the garage bay fits with
   room to open a door. Screenshots by day and at night (glows, the lit
   sign band).
4. **Paint and signs:** the garage house recolored through every swatch;
   both names edited (an 8-character laundry name, a 4-character noren),
   empty text falls back to the default; saved, reloaded, exported and
   imported.
5. Library thumbnails for the three; no other thumbnail changed.
6. The four starters' preview images rendered before and after match
   within run-to-run noise (nothing in them changed).
7. No page errors; frame rate with 100 of the new buildings on a plot
   (as in Stage 24).

## 5. Open Questions (defaults in bold)

1. **Which buildings:** **all three** (garage house, coin laundry, machiya
   shop); or two of them; or a different one (a 銭湯 with its chimney, a
   barber shop with its pole, a 喫茶店, a fixed マンション with an entrance
   hall).
2. **A starter that uses them:** **no, library only this stage**; or a
   fifth starter in this stage.
3. **The garage:** **open and empty** (the user parks a kei car in it); or
   a closed shutter.
4. **The noren's default text:** **甘味処** (a sweets shop); or そば, or 茶.

---

## 6. Results (2026-12-14)

* Built: the three GLBs and their Blender scripts, registry entries, types,
  palette colors, two atlas cells (`laundry_sign`, `machiya_noren`) and
  three thumbnails (`garageHouse`, `laundromat`, `machiyaShop`).
* Verified: `npx tsc --noEmit` clean; `npm run lint` 0 errors (4 warnings
  in `.github/modernize`, not ours); `npm run build` passes; thumbnails
  rendered by the app and looked at; Blender scale and dusk previews
  looked at (door about 2 m, the garage bay fits a kei car).
* **Not verified:** the scene-level checks of section 4 items 3, 4, 6 and 7
  (a plot with all three beside the existing buildings in the app, every
  paint swatch, the sign edit / save / reload / export round trip, the
  starter preview comparison, frame rate with 100 buildings). Not tried in
  the user's own browser.
