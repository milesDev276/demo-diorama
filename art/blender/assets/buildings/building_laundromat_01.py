"""Coin laundry (コインランドリー), 5.46 × 7.28 m (3 × 4 ken), ≈ 3.8 m tall.

A one-storey flat-roofed box with a full glass front and a two-leaf sliding
door. Behind the glass, a white-lit room: big front-load washers along the
left wall, stacked dryers along the right, a folding table, a bench and a
small detergent vending unit at the back. A sign band over the glass with
the name (atlas cell `laundry_sign`, lit after dark), a blue stripe round
the top, dryer exhaust hoods on the right wall, an AC unit on the roof. Like the konbini, the room is
emissive: it is the brightest thing on a night street. Front faces −Y. No
baked AO or grime.
"""

NAME = "building_laundromat_01"
CATEGORY = "buildings"
TRI_BUDGET = 6000

WEATHER = {"ao_strength": 0.0, "grime_strength": 0.0}

KEN = 1.82
W, D = 3 * KEN, 4 * KEN  # 5.46 × 7.28
FRONT, BACK = -D / 2, D / 2
FOUND = 0.15
WALL_TOP = 3.55

GLASS0, GLASS1 = -W / 2 + 0.25, W / 2 - 0.25
GLASS_TOP = 2.5
ROOM = 4.6  # how deep the room behind the glass is
DOOR0 = 0.55  # the sliding door's two leaves run from here to GLASS1

BAND_Z, BAND_W, BAND_H = 3.0, 4.8, 0.8  # the shape of the atlas cell, 6 : 1

WALL = "laundryWhite"
FRAME = "signPost"
PANE = "glassPane"
LIT = "lampWhite"
MACHINE = "vendingPanel"


def build(b) -> None:
    b.box((W + 0.06, D + 0.06, FOUND), (0, 0, FOUND / 2), "foundation")
    _walls(b)
    b.box((W + 0.1, D + 0.1, 0.1), (0, 0, WALL_TOP + 0.05), "roofSlab", shade=0.92)  # parapet cap
    b.box((W + 0.05, D + 0.05, 0.14), (0, 0, WALL_TOP - 0.12), "canBlue")  # the blue stripe round the box
    b.box((1.0, 0.7, 0.65), (1.2, 2.0, WALL_TOP + 0.42), "acUnit", bevel=0.02, segments=1)
    b.box((0.9, 0.06, 2.0), (-1.4, BACK + 0.01, FOUND + 1.0), "doorDark")  # back door
    b.box((W - 0.4, 0.8, 0.04), (0, FRONT - 0.4, 0.02), "sidewalkConcrete", shade=0.97)  # apron
    _room(b)
    _washers(b)
    _dryers(b)
    _back_wall(b)
    _glass_front(b)
    _sign_band(b)
    _exhausts(b)


def _walls(b) -> None:
    """The box with the room cut out of its front: a pier at each end, the block behind the room, the block over it."""
    pier = GLASS0 + W / 2
    h = WALL_TOP - FOUND
    cz = FOUND + h / 2
    for sx in (-1, 1):
        b.box((pier, D, h), (sx * (W / 2 - pier / 2), 0, cz), WALL)
    width = GLASS1 - GLASS0
    b.box((width, D - ROOM, h), (0, (FRONT + ROOM + BACK) / 2, cz), WALL)
    b.box((width, ROOM, WALL_TOP - GLASS_TOP), (0, FRONT + ROOM / 2, (GLASS_TOP + WALL_TOP) / 2), WALL)


def _room(b) -> None:
    """Floor, walls and ceiling of the lit room, and the ceiling lights."""
    width = GLASS1 - GLASS0
    mid = FRONT + ROOM / 2
    back = FRONT + ROOM
    height = GLASS_TOP - FOUND
    b.box((width, ROOM, 0.02), (0, mid, FOUND + 0.01), "sidewalkConcrete", shade=1.05, material="emissive")
    b.box((width, 0.03, height), (0, back - 0.015, FOUND + height / 2), LIT, shade=0.95, material="emissive")
    for sx in (-1, 1):
        b.box((0.03, ROOM, height), (sx * (width / 2 - 0.015), mid, FOUND + height / 2), LIT, shade=0.9, material="emissive")
    b.box((width, ROOM, 0.03), (0, mid, GLASS_TOP - 0.015), LIT, shade=0.85, material="emissive")
    for y in (FRONT + 1.2, FRONT + 3.0):
        b.box((1.6, 0.18, 0.03), (0, y, GLASS_TOP - 0.04), LIT, shade=1.2, material="emissive")


def _door_ring(b, face_x: float, y: float, z: float, radius: float, facing: int) -> None:
    """A round machine door on a face at `face_x` looking along `facing` (±1 on X)."""
    base = face_x if facing > 0 else face_x - 0.03
    b.cylinder(radius, 0.03, (base, y, z), "metalLight", segments=12, material="emissive", axis="x")
    glass_base = face_x + 0.03 if facing > 0 else face_x - 0.06
    b.cylinder(radius * 0.76, 0.03, (glass_base, y, z), "carGlass", shade=1.7, segments=12, material="emissive", axis="x")


def _washers(b) -> None:
    """Three big front-load washers along the left wall, doors facing the room."""
    depth, width, height = 0.8, 0.86, 1.35
    x = GLASS0 + 0.03 + depth / 2
    for i in range(3):
        y = FRONT + 0.9 + i * 0.95
        b.box((depth, width, height), (x, y, FOUND + height / 2), MACHINE, shade=0.95, bevel=0.02, segments=1, material="emissive")
        b.box((0.02, width - 0.08, 0.16), (x + depth / 2 + 0.01, y, FOUND + height - 0.13), "vendingDark", shade=1.6, material="emissive")
        _door_ring(b, x + depth / 2, y, FOUND + 0.68, 0.3, 1)


def _dryers(b) -> None:
    """Three stacks of two dryers along the right wall, on a plinth."""
    depth, width, height = 0.75, 0.8, 0.82
    x = GLASS1 - 0.03 - depth / 2
    for i in range(3):
        y = FRONT + 0.9 + i * 0.9
        b.box((depth, width, 0.15), (x, y, FOUND + 0.075), "vendingDark", shade=1.3, material="emissive")
        for k in range(2):
            z0 = FOUND + 0.15 + k * height
            b.box((depth, width - 0.02, height - 0.02), (x, y, z0 + height / 2), MACHINE, shade=0.92, bevel=0.02, segments=1, material="emissive")
            _door_ring(b, x - depth / 2, y, z0 + 0.45, 0.26, -1)
            b.box((0.02, 0.3, 0.06), (x - depth / 2 - 0.01, y, z0 + height - 0.1), "vendingDark", shade=1.6, material="emissive")


def _back_wall(b) -> None:
    """A folding table, a bench and the detergent vending unit against the back of the room."""
    back = FRONT + ROOM
    b.box((1.2, 0.6, 0.05), (-0.15, back - 0.33, FOUND + 0.85), "woodLight", shade=1.25, material="emissive")
    for dx in (-0.55, 0.25):
        b.box((0.05, 0.5, 0.82), (dx, back - 0.33, FOUND + 0.41), FRAME, shade=1.2, material="emissive")
    b.box((0.9, 0.36, 0.06), (-1.0, back - 0.95, FOUND + 0.44), "canBlue", shade=1.2, material="emissive")  # bench, in front of the washers' end
    for dx in (-0.38, 0.38):
        b.box((0.05, 0.3, 0.41), (-1.0 + dx, back - 0.95, FOUND + 0.205), FRAME, shade=1.1, material="emissive")
    b.box((0.5, 0.42, 1.45), (0.95, back - 0.24, FOUND + 0.725), "canYellow", shade=1.05, bevel=0.02, segments=1, material="emissive")  # detergent vendor
    b.box((0.4, 0.02, 0.5), (0.95, back - 0.46, FOUND + 1.05), LIT, shade=1.1, material="emissive")
    b.box((0.5, 0.02, 0.4), (-0.15, back - 0.04, FOUND + 1.65), "signBoard", shade=1.0, material="emissive")  # notice board


def _glass_front(b) -> None:
    """The glass across the front, aluminium mullions, a two-leaf sliding door on the right."""
    width = GLASS1 - GLASS0
    height = GLASS_TOP - FOUND
    cz = FOUND + height / 2
    y = FRONT - 0.04
    b.box((width, 0.008, height), (0, y, cz), PANE, material="glass")
    for x in (GLASS0 + 0.03, -1.0, DOOR0, (DOOR0 + GLASS1) / 2, GLASS1 - 0.03):
        b.box((0.06, 0.07, height), (x, y - 0.01, cz), FRAME)
    b.box((width, 0.08, 0.08), (0, y - 0.01, GLASS_TOP - 0.04), FRAME)  # head
    b.box((DOOR0 - GLASS0, 0.07, 0.3), ((GLASS0 + DOOR0) / 2, y - 0.01, FOUND + 0.15), FRAME, shade=0.92)  # kick panel of the fixed lights
    b.box((width + 0.1, 0.12, 0.04), (0, FRONT - 0.03, FOUND + 0.02), "foundation", shade=0.9)  # sill
    for x in ((DOOR0 + GLASS1) / 2 - 0.08, (DOOR0 + GLASS1) / 2 + 0.08):
        b.box((0.03, 0.04, 0.5), (x, y - 0.06, FOUND + 1.05), "metalLight")  # pull handles
    b.box((0.5, 0.01, 0.16), ((DOOR0 + GLASS1) / 2 + 0.5, y - 0.01, FOUND + 1.45), "signBoard")  # 自動ドア sticker


def _sign_band(b) -> None:
    """The name band over the glass, in a thin frame."""
    b.box((W + 0.08, 0.1, BAND_H + 0.16), (0, FRONT - 0.04, BAND_Z), FRAME, shade=0.95)
    b.box((BAND_W, 0.04, BAND_H), (0, FRONT - 0.1, BAND_Z), "signBoard", print="laundry_sign")


def _exhausts(b) -> None:
    """The dryers' exhaust hoods on the right wall, one per stack."""
    for i in range(3):
        y = FRONT + 0.9 + i * 0.9
        b.cylinder(0.08, 0.12, (W / 2, y, 2.9), FRAME, segments=8, axis="x")
        b.box((0.2, 0.28, 0.26), (W / 2 + 0.16, y, 2.92), "metalLight", bevel=0.02, segments=1)
        b.box((0.16, 0.24, 0.03), (W / 2 + 0.16, y, 2.775), "vendingDark", shade=1.4)
