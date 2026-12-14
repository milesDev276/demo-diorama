"""Narrow three-storey house with a built-in garage (狭小住宅 / ビルトインガレージ), 5.46 × 8.19 m (3 × 4.5 ken), ≈ 9.3 m tall.

A box in vertical metal siding under a mono-pitch (片流れ) galvalume roof that
falls to the back. Ground floor: an open garage bay on the left, 2.75 m wide
and 5.3 m deep — dark concrete, a ceiling lamp, a door into the house at the
back — big enough for a kei car with room to open its doors; on the right
the entrance door under a small flat canopy, a wall lamp, the name plate
(atlas cell `name_plate`, fixed text) and an intercom. 2F: a wide sliding
window onto a shallow balcony with a slatted metal screen and the AC unit;
3F: two smaller windows. A tall stair window over the door, side windows,
vent hoods, a gutter and a downpipe. The siding is the paint region. Front
faces −Y. No baked AO or grime.
"""

import math

from lib.materials import PAINT_BASE

NAME = "building_house_garage_01"
CATEGORY = "buildings"
TRI_BUDGET = 6000
PAINT = "wallSiding"  # the siding color the user can change (Stage 19); registry's first swatch

WEATHER = {"ao_strength": 0.0, "grime_strength": 0.0}

KEN = 1.82
W, D = 3 * KEN, 4.5 * KEN  # 5.46 × 8.19
FRONT, BACK = -D / 2, D / 2
FOUND = 0.2
FLOOR2, FLOOR3 = 2.9, 5.7
TOP_F, TOP_B = 9.0, 8.2  # wall tops: the roof falls to the back
ROOF_T = 0.12
OVER_F, OVER_B, VERGE = 0.25, 0.4, 0.15

# The garage bay
GX0, GX1 = -W / 2 + 0.15, -W / 2 + 2.9  # 2.75 m wide
G_TOP = 2.45
G_DEEP = 5.3

# The entrance
DOOR_X, DOOR_W, DOOR_H = 1.65, 0.9, 2.1

# The balcony on 2F
BAL0, BAL1 = -W / 2 + 0.08, 0.75
BAL_D = 0.75

RIB_STEP = 0.3

GLOW = "windowGlow"
FRAME = "signPost"
DARK = "roofGalvalume"
CONCRETE = "sidewalkConcrete"


def top(y: float) -> float:
    """Height of the wall top at depth `y`."""
    return TOP_F + (y - FRONT) / D * (TOP_B - TOP_F)


def build(b) -> None:
    # The foundation runs under the walls, not under the garage
    b.box((W / 2 + 0.03 - GX1, D + 0.06, FOUND), ((GX1 + W / 2 + 0.03) / 2, 0, FOUND / 2), "foundation")
    b.box((GX0 + W / 2 + 0.03, D + 0.06, FOUND), ((-W / 2 - 0.03 + GX0) / 2, 0, FOUND / 2), "foundation")
    b.box((GX1 - GX0, D - G_DEEP + 0.03, FOUND), ((GX0 + GX1) / 2, (FRONT + G_DEEP + BACK + 0.03) / 2, FOUND / 2), "foundation")
    _body(b)
    _siding(b)
    _roof(b)
    _garage(b)
    _entrance(b)
    _balcony(b)
    _windows(b)
    _services(b)


def _body(b) -> None:
    """The box, with the garage cut out of its front."""
    h = TOP_B - FOUND
    cz = FOUND + h / 2
    b.box((GX0 + W / 2, D, h), ((-W / 2 + GX0) / 2, 0, cz), PAINT_BASE, material="paint")
    b.box((W / 2 - GX1, D, h), ((GX1 + W / 2) / 2, 0, cz), PAINT_BASE, material="paint")
    b.box((GX1 - GX0, D - G_DEEP, h), ((GX0 + GX1) / 2, (FRONT + G_DEEP + BACK) / 2, cz), PAINT_BASE, material="paint")
    b.box((GX1 - GX0, G_DEEP, TOP_B - G_TOP), ((GX0 + GX1) / 2, FRONT + G_DEEP / 2, (G_TOP + TOP_B) / 2), PAINT_BASE, material="paint")
    # The wedge under the roof's slope
    b.extrude([(FRONT, TOP_B), (BACK, TOP_B), (FRONT, TOP_F)], W, (0, 0, 0), PAINT_BASE, axis="x", material="paint")


def _siding(b) -> None:
    """Vertical ribs of the metal siding on all four walls (windows and doors stand in front of them)."""
    rib = (0.03, 0.016)
    n = round(W / RIB_STEP)
    for i in range(1, n):
        x = -W / 2 + i * W / n
        z0 = G_TOP if GX0 < x < GX1 else FOUND
        b.box((rib[0], rib[1], TOP_F - z0), (x, FRONT - rib[1] / 2, (z0 + TOP_F) / 2), PAINT_BASE, material="paint", shade=0.9)
        b.box((rib[0], rib[1], TOP_B - FOUND), (x, BACK + rib[1] / 2, (FOUND + TOP_B) / 2), PAINT_BASE, material="paint", shade=0.9)
    m = round(D / 0.36)
    for i in range(1, m):
        y = FRONT + i * D / m
        h = top(y) - FOUND
        for sx in (-1, 1):
            b.box((rib[1], rib[0], h), (sx * (W / 2 + rib[1] / 2), y, FOUND + h / 2), PAINT_BASE, material="paint", shade=0.9)
    # Corner trims and a drip line over the foundation
    for x in (-W / 2, W / 2):
        for y in (FRONT, BACK):
            t = top(y)
            b.box((0.07, 0.07, t - FOUND), (x, y, (FOUND + t) / 2), DARK, shade=1.1)
    b.box((W + 0.06, D + 0.06, 0.04), (0, 0, FOUND + 0.02), DARK, shade=1.1)


def _roof(b) -> None:
    """A thin galvalume slab with standing seams, falling to the back; a fascia in front, a gutter behind."""
    slope = (TOP_F - TOP_B) / D
    angle = math.atan(slope)
    y0, y1 = FRONT - OVER_F, BACK + OVER_B
    yc = (y0 + y1) / 2
    length = (y1 - y0) / math.cos(angle)
    width = W + 2 * VERGE
    zc = top(yc) + ROOF_T / 2
    turn = -math.degrees(angle)
    b.box((width, length, ROOF_T), (0, yc, zc), DARK, rotation=(turn, 0, 0))
    lift = ROOF_T / 2 + 0.02
    for i in range(12):
        x = -width / 2 + (i + 0.5) * width / 12
        b.box((0.03, length, 0.04), (x, yc, zc + lift), DARK, shade=0.88, rotation=(turn, 0, 0))
    b.box((width + 0.02, 0.05, 0.22), (0, y0 - 0.02, top(y0) - 0.02), DARK, shade=0.92)  # fascia
    b.box((width, 0.12, 0.1), (0, y1 + 0.04, top(y1) - 0.08), FRAME, shade=0.85)  # gutter


def _garage(b) -> None:
    """The garage: dark concrete floor, lined walls and ceiling, a lamp, a door into the house."""
    width = GX1 - GX0
    cx = (GX0 + GX1) / 2
    back = FRONT + G_DEEP
    mid = FRONT + G_DEEP / 2
    b.box((width + 0.3, G_DEEP + 0.7, 0.03), (cx, mid - 0.35, 0.015), "workFloor", shade=0.85)  # slab and apron
    b.box((width, 0.03, G_TOP), (cx, back - 0.015, G_TOP / 2), CONCRETE, shade=0.72)
    for x, s in ((GX0 + 0.015, 0.66), (GX1 - 0.015, 0.6)):
        b.box((0.03, G_DEEP, G_TOP), (x, mid, G_TOP / 2), CONCRETE, shade=s)
    b.box((width, G_DEEP, 0.03), (cx, mid, G_TOP - 0.015), CONCRETE, shade=0.55)
    b.box((0.5, 0.5, 0.05), (cx, FRONT + 2.4, G_TOP - 0.05), "lampWhite", material="emissive")  # ceiling lamp
    b.box((0.85, 0.05, 2.0), (GX1 - 0.65, back - 0.04, FOUND + 1.0), "doorSteel", shade=0.8)  # door into the house
    b.box((1.0, 0.35, FOUND), (GX1 - 0.65, back - 0.2, FOUND / 2), CONCRETE, shade=0.8)  # its step
    b.box((0.06, 0.25, 0.32), (GX0 + 0.05, back - 0.8, 1.5), "meterGray")  # the outlet box
    # The opening's frame
    b.box((width + 0.1, 0.1, 0.2), (cx, FRONT - 0.03, G_TOP + 0.08), DARK)
    for x in (GX0 - 0.02, GX1 + 0.02):
        b.box((0.08, 0.08, G_TOP), (x, FRONT - 0.02, G_TOP / 2), DARK)


def _entrance(b) -> None:
    """The front door under a flat canopy, a step, a wall lamp, the name plate and the intercom."""
    y = FRONT
    b.box((DOOR_W + 0.12, 0.06, DOOR_H + 0.06), (DOOR_X, y - 0.03, FOUND + DOOR_H / 2), DARK)
    b.box((DOOR_W, 0.05, DOOR_H), (DOOR_X, y - 0.07, FOUND + DOOR_H / 2), "woodLight", shade=0.78)
    b.box((0.03, 0.04, 0.7), (DOOR_X - DOOR_W / 2 + 0.12, y - 0.11, FOUND + 1.05), "metalLight")  # bar handle
    b.box((0.16, 0.025, 1.5), (DOOR_X + DOOR_W / 2 - 0.16, y - 0.1, FOUND + 1.1), GLOW, shade=0.85, material="emissive")  # slit light
    b.box((1.4, 0.7, FOUND), (DOOR_X, y - 0.35, FOUND / 2), CONCRETE, shade=0.95)  # step
    # Canopy on two hidden brackets
    b.box((1.5, 0.85, 0.08), (DOOR_X, y - 0.42, FOUND + DOOR_H + 0.35), DARK)
    b.box((1.5, 0.02, 0.02), (DOOR_X, y - 0.85, FOUND + DOOR_H + 0.31), FRAME, shade=0.8)
    b.box((0.14, 0.1, 0.14), (DOOR_X, y - 0.78, FOUND + DOOR_H + 0.26), GLOW, material="emissive")  # downlight
    # Name plate and intercom beside the door
    plate_x = DOOR_X - DOOR_W / 2 - 0.3
    b.box((0.12, 0.02, 0.24), (plate_x, y - 0.035, 1.5), "woodLight", print="name_plate")
    b.box((0.1, 0.04, 0.16), (plate_x, y - 0.04, 1.2), "meterGray", bevel=0.01, segments=1)


def _balcony(b) -> None:
    """A shallow balcony over the garage: a slab, a screen of horizontal slats, the AC unit on it."""
    width = BAL1 - BAL0
    cx = (BAL0 + BAL1) / 2
    y = FRONT - BAL_D / 2
    b.box((width, BAL_D, 0.15), (cx, y, FLOOR2 + 0.02), DARK, shade=1.05)
    rail_h = 1.1
    z0 = FLOOR2 + 0.1
    for k in range(7):
        z = z0 + 0.08 + k * (rail_h - 0.1) / 6
        b.box((width, 0.03, 0.08), (cx, FRONT - BAL_D + 0.02, z), DARK, shade=0.9)
        for sx, x in ((-1, BAL0 + 0.02), (1, BAL1 - 0.02)):
            b.box((0.03, BAL_D - 0.04, 0.08), (x, y, z), DARK, shade=0.86)
    for x in (BAL0 + 0.02, BAL1 - 0.02):
        b.box((0.05, 0.05, rail_h), (x, FRONT - BAL_D + 0.02, z0 + rail_h / 2), DARK, shade=0.8)
    b.box((width, 0.06, 0.04), (cx, FRONT - BAL_D + 0.02, z0 + rail_h + 0.02), DARK, shade=0.8)  # top rail
    # The AC unit stands at the left end, in front of the wall
    b.box((0.7, 0.28, 0.55), (BAL0 + 0.42, FRONT - 0.2, z0 + 0.3), "acUnit", bevel=0.02, segments=1)
    b.cylinder(0.17, 0.02, (BAL0 + 0.36, FRONT - 0.36, z0 + 0.3), "acFan", segments=10, axis="y")


def _window(b, face: str, u: float, z0: float, z1: float, w: float, *, mullions: int = 1, sill: bool = True) -> None:
    """An aluminium window on a wall: a frame, the lit glass, `mullions` bars. `u` is x on the front
    and back, y on the sides."""
    h = z1 - z0
    cz = (z0 + z1) / 2

    def on(along: float, out: float, size_u: float, size_out: float, size_z: float, z: float, color: str, **kw):
        if face == "front":
            b.box((size_u, size_out, size_z), (along, FRONT - out, z), color, **kw)
        elif face == "back":
            b.box((size_u, size_out, size_z), (along, BACK + out, z), color, **kw)
        else:
            sx = -1 if face == "left" else 1
            b.box((size_out, size_u, size_z), (sx * (W / 2 + out), along, z), color, **kw)

    on(u, 0.03, w + 0.08, 0.06, h + 0.08, cz, FRAME)
    on(u, 0.065, w, 0.02, h, cz, GLOW, shade=0.84, material="emissive")
    for k in range(1, mullions + 1):
        on(u - w / 2 + k * w / (mullions + 1), 0.08, 0.04, 0.03, h, cz, FRAME, shade=0.95)
    if sill:
        on(u, 0.07, w + 0.14, 0.12, 0.04, z0 - 0.06, FRAME, shade=0.9)


def _windows(b) -> None:
    # Front: the balcony's sliding window, two on 3F, the tall stair window over the door
    _window(b, "front", (BAL0 + BAL1) / 2 + 0.38, FLOOR2 + 0.25, FLOOR2 + 2.25, 2.3, mullions=1, sill=False)
    _window(b, "front", -1.75, FLOOR3 + 0.9, FLOOR3 + 1.85, 0.95)
    _window(b, "front", -0.35, FLOOR3 + 0.9, FLOOR3 + 1.85, 0.95)
    _window(b, "front", DOOR_X, FLOOR2 + 0.6, FLOOR3 + 1.6, 0.42, mullions=0)
    # Sides and back
    _window(b, "right", 2.4, FOUND + 1.1, FOUND + 2.0, 0.8)
    _window(b, "right", 0.2, FLOOR2 + 1.0, FLOOR2 + 2.0, 1.2)
    _window(b, "right", 0.2, FLOOR3 + 1.0, FLOOR3 + 1.9, 0.9)
    _window(b, "left", 1.9, FLOOR2 + 1.0, FLOOR2 + 2.0, 0.9)
    _window(b, "left", 1.9, FLOOR3 + 1.0, FLOOR3 + 1.9, 0.9)
    _window(b, "back", 0.9, FLOOR2 + 1.0, FLOOR2 + 2.0, 1.4)
    _window(b, "back", -1.2, FLOOR3 + 1.0, FLOOR3 + 1.9, 0.9)
    b.box((0.9, 0.06, 2.0), (-1.4, BACK + 0.03, FOUND + 1.0), "doorSteel", shade=0.85)  # back door


def _services(b) -> None:
    """Vent hoods, the gas meter, the downpipe."""
    for y, z in ((-1.2, FLOOR2 + 2.35), (1.6, FLOOR3 + 2.2), (3.0, FOUND + 2.2)):
        b.cylinder(0.06, 0.08, (W / 2 + 0.016, y, z), FRAME, segments=8, axis="x")
        b.box((0.12, 0.2, 0.18), (W / 2 + 0.1, y, z + 0.02), "metalLight", bevel=0.015, segments=1)
    b.box((0.1, 0.3, 0.4), (W / 2 + 0.06, 2.0, 1.4), "meterGray", bevel=0.01, segments=1)
    b.tube([(-W / 2 - 0.06, BACK + OVER_B, TOP_B - 0.12), (-W / 2 - 0.06, BACK + 0.08, TOP_B - 0.4), (-W / 2 - 0.06, BACK + 0.08, 0.08)], 0.04, FRAME, shade=0.85, sides=6)
