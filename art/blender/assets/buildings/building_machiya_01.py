"""Town-house shop (町家), 5.46 × 8.19 m (3 × 4.5 ken), ≈ 6.8 m tall.

A two-storey wooden town house. Ground floor: dark wooden lattice (格子) on
both sides of an open doorway hung with an indigo noren that carries the
shop's name (atlas cell `machiya_noren`); behind the lattice and down the
earthen passage (土間) a warm, low light. A tile eave (一階庇) runs across
the front over it. Above, a low plastered upper floor (厨子二階) with two
slit windows (虫籠窓) barred in plaster, under a tile gable roof whose ridge
runs along the street. A bench (床几) and a planter by the door; on the
side, the meter and an AC unit, the ordinary life of an old house. Front
faces −Y. No baked AO or grime.
"""

import math

NAME = "building_machiya_01"
CATEGORY = "buildings"
TRI_BUDGET = 6000

WEATHER = {"ao_strength": 0.0, "grime_strength": 0.0}

KEN = 1.82
W, D = 3 * KEN, 4.5 * KEN  # 5.46 × 8.19
FRONT, BACK = -D / 2, D / 2
FOUND = 0.25
FLOOR2 = 3.0
EAVE = 5.0
SLOPE = 0.4
ROOF_T = 0.12
OVERHANG, VERGE = 0.55, 0.3

# The doorway, the lattice on both sides of it, how far the lattice stands in front of the wall
DOOR_HALF = 0.65
DOOR_TOP = 2.2
LAT_Z0, LAT_Z1 = 0.6, 2.2
SETBACK = 0.16  # the ground floor's wall face behind the lattice
DOMA = 1.6  # depth of the earthen passage seen through the doorway

# The tile eave over the ground floor
HISASHI_D = 0.9
HISASHI_Z = FLOOR2 + 0.15  # where it meets the wall

# The slit windows upstairs: centers, width, sill and head
MUSHIKO_X, MUSHIKO_W = (-1.3, 1.3), 1.25
MUSHIKO_Z0, MUSHIKO_Z1 = 3.75, 4.35

WOOD = "latticeWood"
BOARD = "woodTrim"
PLASTER = "wallPlaster"
GLOW = "shojiPaper"
TILE = "roofTile"


def build(b) -> None:
    b.box((W + 0.08, D + 0.08, FOUND), (0, 0, FOUND / 2), "foundation", shade=0.95)
    _ground_floor(b)
    _upper_floor(b)
    _roof(b)
    _lattice(b)
    _doorway(b)
    _hisashi(b)
    _mushiko(b)
    _front_things(b)
    _sides(b)


def _ground_floor(b) -> None:
    """Board-clad walls set back behind the lattice, the doorway and its passage cut out of the middle."""
    h = FLOOR2 - FOUND
    cz = FOUND + h / 2
    y0 = FRONT + SETBACK
    side_w = W / 2 - DOOR_HALF
    for sx in (-1, 1):
        b.box((side_w, BACK - y0, h), (sx * (W / 2 - side_w / 2), (y0 + BACK) / 2, cz), BOARD, shade=0.9)
    b.box((2 * DOOR_HALF, BACK - y0 - DOMA, h), (0, (y0 + DOMA + BACK) / 2, cz), BOARD, shade=0.9)
    b.box((2 * DOOR_HALF, DOMA, FLOOR2 - DOOR_TOP), (0, y0 + DOMA / 2, (DOOR_TOP + FLOOR2) / 2), BOARD, shade=0.9)
    # The front band between the lattice head and the eave, flush with the posts
    b.box((W, SETBACK, FLOOR2 - LAT_Z1 - 0.1), (0, FRONT + SETBACK / 2, (LAT_Z1 + 0.1 + FLOOR2) / 2), WOOD, shade=1.08)
    # Corner posts, the posts either side of the doorway, the head beam over the lattice
    for x in (-W / 2 + 0.08, W / 2 - 0.08):
        b.box((0.16, 0.16, EAVE - FOUND), (x, FRONT + 0.08, (FOUND + EAVE) / 2), WOOD)
    for x in (-DOOR_HALF - 0.06, DOOR_HALF + 0.06):
        b.box((0.12, 0.14, DOOR_TOP - FOUND), (x, FRONT + 0.08, (FOUND + DOOR_TOP) / 2), WOOD)
    b.box((W, 0.18, 0.14), (0, FRONT + 0.07, LAT_Z1 + 0.05), WOOD, shade=0.92)


def _upper_floor(b) -> None:
    """The plastered upper floor and its gables, a beam under the eave."""
    h = EAVE - FLOOR2
    b.box((W, D, h), (0, 0, FLOOR2 + h / 2), PLASTER)
    ridge = EAVE + D / 2 * SLOPE
    b.extrude([(FRONT, EAVE), (BACK, EAVE), (0, ridge)], W, (0, 0, 0), PLASTER, axis="x")
    b.box((W + 0.04, D + 0.04, 0.16), (0, 0, EAVE - 0.08), WOOD, shade=0.95)
    b.box((W + 0.04, D + 0.04, 0.14), (0, 0, FLOOR2 + 0.07), WOOD, shade=0.95)


def _roof(b) -> None:
    """A tile gable roof with its ridge along the street, tile rows, a ridge cap with raised ends."""
    angle = math.atan(SLOPE)
    deg = math.degrees(angle)
    length = W + 2 * VERGE
    ridge = EAVE + D / 2 * SLOPE + ROOF_T / 2
    run = D / 2 + OVERHANG
    slope_len = run / math.cos(angle)
    for side, turn in ((-1, deg), (1, -deg)):
        cy = side * run / 2
        cz = ridge - run / 2 * SLOPE
        b.box((length, slope_len + 0.04, ROOF_T), (0, cy, cz), TILE, rotation=(turn, 0, 0))
        ny, nz = side * math.sin(angle), math.cos(angle)
        lift = ROOF_T / 2 + 0.02
        for i in range(11):
            t = (i + 0.5) / 11
            y = side * run * t
            z = ridge - run * t * SLOPE
            b.box((length, 0.05, 0.04), (0, y + ny * lift, z + nz * lift), TILE, shade=0.82, rotation=(turn, 0, 0))
        # The eave's edge tiles
        b.box((length + 0.02, 0.1, 0.1), (0, side * (run - 0.03), ridge - run * SLOPE - 0.02), TILE, shade=0.78)
    b.box((length + 0.04, 0.3, 0.2), (0, 0, ridge + 0.09), TILE, shade=0.74, bevel=0.03, segments=1)  # ridge cap
    for sx in (-1, 1):
        b.box((0.22, 0.4, 0.34), (sx * (length / 2 + 0.02), 0, ridge + 0.16), TILE, shade=0.7, bevel=0.03, segments=1)  # end tiles


def _lattice(b) -> None:
    """Lit paper behind, a sill board below, and the lattice of thin vertical slats on both sides of the doorway."""
    y_glow = FRONT + SETBACK - 0.01
    y_lat = FRONT + 0.06
    h = LAT_Z1 - LAT_Z0
    cz = (LAT_Z0 + LAT_Z1) / 2
    for sx in (-1, 1):
        x0, x1 = sorted((sx * (DOOR_HALF + 0.12), sx * (W / 2 - 0.16)))
        width = x1 - x0
        cx = (x0 + x1) / 2
        b.box((width, 0.02, h), (cx, y_glow, cz), GLOW, shade=0.82, material="emissive")
        b.box((width, SETBACK - 0.02, LAT_Z0 - FOUND), (cx, FRONT + 0.02 + (SETBACK - 0.02) / 2, (FOUND + LAT_Z0) / 2), WOOD, shade=0.9)  # sill board
        b.box((width, 0.08, 0.06), (cx, y_lat, LAT_Z0 + 0.03), WOOD)  # bottom rail
        n = round(width / 0.085)
        for i in range(n):
            x = x0 + (i + 0.5) * width / n
            b.box((0.032, 0.05, h), (x, y_lat, cz), WOOD)
        b.box((width, 0.06, 0.04), (cx, y_lat - 0.02, LAT_Z0 + h * 0.62), WOOD, shade=0.9)  # a cross rail


def _doorway(b) -> None:
    """The earthen passage behind the noren: a stone floor, warm lit walls, a raised wooden step at its end."""
    y0 = FRONT + SETBACK
    w = 2 * DOOR_HALF
    h = DOOR_TOP - FOUND
    b.box((w, DOMA + SETBACK, 0.03), (0, (FRONT + y0 + DOMA) / 2, FOUND + 0.015), "concreteSlab", shade=0.82)
    b.box((w, 0.03, h), (0, y0 + DOMA - 0.015, FOUND + h / 2), GLOW, shade=0.9, material="emissive")
    for sx in (-1, 1):
        b.box((0.03, DOMA, h), (sx * (DOOR_HALF - 0.015), y0 + DOMA / 2, FOUND + h / 2), GLOW, shade=0.7, material="emissive")
    b.box((w, DOMA, 0.03), (0, y0 + DOMA / 2, DOOR_TOP - 0.015), BOARD, shade=0.6)
    b.box((w, 0.4, 0.3), (0, y0 + DOMA - 0.2, FOUND + 0.15), "woodLight", shade=1.1, material="emissive")  # 上がり框


def _hisashi(b) -> None:
    """The tile eave across the front over the ground floor, falling toward the street."""
    drop = 0.32
    angle = math.atan(drop / HISASHI_D)
    deg = math.degrees(angle)
    length = W + 0.2
    slope_len = HISASHI_D / math.cos(angle) + 0.06
    cy = FRONT - HISASHI_D / 2
    cz = HISASHI_Z - drop / 2
    b.box((length, slope_len, 0.1), (0, cy, cz), TILE, rotation=(deg, 0, 0))
    ny, nz = -math.sin(angle), math.cos(angle)
    for i in range(4):
        t = (i + 0.5) / 4
        y = FRONT - HISASHI_D * t
        z = HISASHI_Z - drop * t
        b.box((length, 0.05, 0.04), (0, y + ny * 0.07, z + nz * 0.07), TILE, shade=0.82, rotation=(deg, 0, 0))
    b.box((length + 0.02, 0.1, 0.1), (0, FRONT - HISASHI_D + 0.02, HISASHI_Z - drop - 0.02), TILE, shade=0.78)  # edge tiles
    b.box((length, 0.1, 0.12), (0, FRONT - 0.02, HISASHI_Z + 0.03), PLASTER, shade=0.9)  # flashing against the wall
    for x in (-2.2, -0.8, 0.8, 2.2):  # rafters under it
        b.box((0.06, HISASHI_D - 0.1, 0.06), (x, FRONT - HISASHI_D / 2 + 0.05, HISASHI_Z - drop / 2 - 0.1), WOOD, rotation=(deg, 0, 0))


def _mushiko(b) -> None:
    """Two slit windows in the plaster upstairs: a dim lit recess behind plaster bars and a plaster frame."""
    h = MUSHIKO_Z1 - MUSHIKO_Z0
    cz = (MUSHIKO_Z0 + MUSHIKO_Z1) / 2
    for cx in MUSHIKO_X:
        b.box((MUSHIKO_W, 0.02, h), (cx, FRONT - 0.01, cz), "windowGlow", shade=0.6, material="emissive")
        for k in range(9):
            x = cx - MUSHIKO_W / 2 + (k + 0.5) * MUSHIKO_W / 9
            b.box((0.065, 0.06, h), (x, FRONT - 0.03, cz), PLASTER, shade=0.95)
        b.box((MUSHIKO_W + 0.16, 0.08, 0.08), (cx, FRONT - 0.04, MUSHIKO_Z1 + 0.04), PLASTER, shade=0.97)
        b.box((MUSHIKO_W + 0.16, 0.1, 0.08), (cx, FRONT - 0.05, MUSHIKO_Z0 - 0.04), PLASTER, shade=0.93)
        for sx in (-1, 1):
            b.box((0.08, 0.08, h), (cx + sx * (MUSHIKO_W / 2 + 0.04), FRONT - 0.04, cz), PLASTER, shade=0.97)


def _front_things(b) -> None:
    """The noren on its rod, a bench before the left lattice, a planter by the right one."""
    y = FRONT - 0.05
    b.cylinder(0.02, 2 * DOOR_HALF + 0.2, (-DOOR_HALF - 0.1, y, DOOR_TOP - 0.06), "woodLight", segments=6, axis="x")
    b.box((2 * DOOR_HALF - 0.06, 0.02, 0.83), (0, y, DOOR_TOP - 0.06 - 0.415), "norenIndigo", print="machiya_noren")
    # 床几: a slatted bench on four legs
    bx, by = -1.65, FRONT - 0.42
    for k in range(3):
        b.box((1.4, 0.11, 0.035), (bx, by - 0.13 + k * 0.13, 0.43), "woodLight", shade=0.92)
    for dx in (-0.6, 0.6):
        for dy in (-0.14, 0.14):
            b.box((0.05, 0.05, 0.41), (bx + dx, by + dy, 0.205), "woodLight", shade=0.8)
    # A wooden planter with a clipped shrub
    px, py = 1.75, FRONT - 0.3
    b.box((0.6, 0.34, 0.36), (px, py, 0.18), "woodLight", shade=0.75)
    b.blob((px, py, 0.55), (0.3, 0.17, 0.24), "hedgeLeaf", subdivisions=2, roughness=0.12, seed=NAME)


def _sides(b) -> None:
    """Battens on the board walls, a side window upstairs, the meter and the AC unit, a back door."""
    for sx in (-1, 1):
        x = sx * (W / 2 + 0.01)
        for k in range(1, 8):
            y = FRONT + SETBACK + k * (D - SETBACK) / 8
            b.box((0.03, 0.05, FLOOR2 - FOUND - 0.1), (x, y, (FOUND + FLOOR2) / 2), WOOD, shade=0.95)
        b.box((0.03, 1.0, 0.7), (x + sx * 0.005, 1.4, 4.05), "windowGlow", shade=0.62, material="emissive")
        for k in range(5):
            b.box((0.04, 0.04, 0.7), (x + sx * 0.03, 0.96 + k * 0.22, 4.05), WOOD)
    b.box((0.06, 0.24, 0.32), (W / 2 + 0.03, -1.4, 1.6), "meterGray")
    b.box((0.28, 0.75, 0.55), (W / 2 + 0.17, 2.6, FOUND + 0.3), "acUnit", bevel=0.02, segments=1)
    b.cylinder(0.17, 0.02, (W / 2 + 0.31, 2.53, FOUND + 0.3), "acFan", segments=10, axis="x")
    b.box((0.85, 0.06, 1.9), (1.2, BACK + 0.03, FOUND + 0.95), "doorDark")
