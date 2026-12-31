"""Replacement case for the SCS Sentinel 4-button gate remote.

Licence: CC BY-SA 4.0 (see models/LICENSE).

Axes, in mm, assembled: X across, Y from back (-) to face (+), Z from the strap (-) to the top (+).
"""

from dataclasses import dataclass, field, fields

from build123d import (
    Axis,
    Box,
    Edge,
    Face,
    Kind,
    Plane,
    Rot,
    Shape,
    Solid,
    Vector,
    Wire,
    offset,
)


def _p(default: float, low: float, high: float):
    return field(default=default, metadata={"range": (low, high)})


@dataclass(frozen=True)
class Params:
    hole_d: float = _p(10.4, 10.1, 11)  # button holes in the face
    collar_h: float = _p(1, 0.4, 1)  # collars that stop each button; higher ones hit the flanges
    pcb_gap: float = _p(5.2, 5, 5.4)  # inner face to board
    bx: float = _p(7.1, 6.8, 7.6)  # half distance between the two buttons of a row
    row1: float = _p(57, 56, 58.5)  # height of the top row
    row_step: float = _p(14.2, 13.8, 15)  # distance between rows
    fit: float = _p(0.15, 0.05, 0.3)  # clearance of the lid tongues
    cap_d: float = _p(9.8, 9.4, 10.2)  # button cap
    link_w: float = _p(1.3, 1, 1.8)  # link between the two buttons of a pair

    def __post_init__(self):
        for f in fields(self):
            low, high = f.metadata["range"]
            value = getattr(self, f.name)
            if not low <= value <= high:
                raise ValueError(f"{f.name} = {value} outside [{low}, {high}]")
        if self.hole_d - self.cap_d < 0.2 - 1e-9:
            raise ValueError(f"cap_d = {self.cap_d} leaves no clearance in hole_d = {self.hole_d}")
        if self.row2 > 44.2 + 1e-9:
            raise ValueError(f"row1 - row_step = {self.row2:.2f} puts the low links on the board seats")

    @property
    def board_y(self) -> float:
        """Face side of the board, that rests on the seats."""
        return 4.7 - self.pcb_gap

    @property
    def row2(self) -> float:
        return self.row1 - self.row_step

    @property
    def rows(self) -> tuple[float, float]:
        return (self.row1, self.row2)


FACE_Y = 6.1
BACK_Y = -6.1
PARTING_Y = -2.3  # joint between lid and front shell
WALL = 1.6
SCREWS = ((-9, 4), (9, 4))  # (x, z)
RAIL_Z = (12, 20, 38, 46, 56)  # side lugs of the lid and their grooves in the front shell


def _box(x: float, z: float, w: float, h: float, y0: float, y1: float) -> Solid:
    """Box of width w and height h centred on (x, z), spanning y0 to y1."""
    return Solid(Box(w, y1 - y0, h).translate((x, (y0 + y1) / 2, z)).wrapped)


def _cyl(x: float, z: float, d: float, y0: float, y1: float) -> Solid:
    return Solid.make_cylinder(d / 2, y1 - y0, Plane(origin=(x, y0, z), x_dir=(1, 0, 0), z_dir=(0, 1, 0)))


def _span(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> Solid:
    return _box((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, y0, y1)


def _outline(y: float) -> Face:
    """Outline of the original case, with its slightly arched top."""

    def v(x, z):
        return Vector(x, y, z)

    def corner(cx, cz, r, sx, sz):
        d = r * 0.5**0.5
        return v(cx + sx * d, cz + sz * d)

    edges = [
        Edge.make_three_point_arc(v(-18.4, 1), corner(-15.4, 1, 3, -1, -1), v(-15.4, -2)),
        Edge.make_line(v(-15.4, -2), v(15.4, -2)),
        Edge.make_three_point_arc(v(15.4, -2), corner(15.4, 1, 3, 1, -1), v(18.4, 1)),
        Edge.make_line(v(18.4, 1), v(18.4, 66)),
        Edge.make_three_point_arc(v(18.4, 66), v(17.5, 67.6), v(15.4, 68.2)),
        Edge.make_three_point_arc(v(15.4, 68.2), v(0, 69), v(-15.4, 68.2)),
        Edge.make_three_point_arc(v(-15.4, 68.2), v(-17.5, 67.6), v(-18.4, 66)),
        Edge.make_line(v(-18.4, 66), v(-18.4, 1)),
    ]
    return Face(Wire(edges))


def _prism(face: Face, height: float) -> Solid:
    return Solid.extrude(face, Vector(0, height, 0))


def _cavity(y0: float, y1: float) -> Solid:
    return _prism(_inset(y0, WALL), y1 - y0)


def _inset(y: float, distance: float) -> Face:
    # Kind.ARC: the other joins fail on this outline.
    return offset(_outline(y), amount=-distance, kind=Kind.ARC).faces()[0]


def _shell(y0: float, y1: float, chamfered_y: float, size: float = 1.2) -> Solid:
    """Outline extruded from y0 to y1, chamfered all around one end.

    The chamfer is lofted: OpenCascade cannot chamfer the almost tangent corners of the top.
    """
    at_front = chamfered_y == y1
    start = y1 - size if at_front else y0 + size
    body = _prism(_outline(y0 if at_front else start), y1 - y0 - size)
    lip = Solid.make_loft([_outline(start).outer_wire(), _inset(chamfered_y, size).outer_wire()], True)
    return _one(body + lip)


def _chamfer_end(body: Solid, size: float, front_end: bool) -> Solid:
    """Chamfer the outline of the end face at the highest (front) or lowest Y."""
    face = body.faces().filter_by(Axis.Y).sort_by(Axis.Y)[-1 if front_end else 0]
    return body.chamfer(size, None, face.edges())


def _one(shape) -> Solid:
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"expected one solid, got {len(solids)}")
    return solids[0]


def front(p: Params) -> Solid:
    """Front shell: face, button guides, board seats and side grooves."""
    part = _shell(PARTING_Y, FACE_Y, FACE_Y)
    part = part - _cavity(-2.3, 4.7)

    hubs = [row - 7.3 for row in p.rows]  # cross pegs that hold each button pair
    for x in (-p.bx, p.bx):
        for row in p.rows:
            part += _cyl(x, row, p.hole_d + 1.6, 4.7 - p.collar_h, 4.7)
    for z in hubs:
        part += _box(0, z, 1, 3, 2.8, 4.7) + _box(0, z, 3, 1, 2.8, 4.7)
        part += _cyl(0, z, 5.9, 4.2, 4.7)  # spacer: keeps the keys against the collars
        part += _box(0, z, 1, 3.5, 2.8, 3.35) + _box(0, z, 3.5, 1, 2.8, 3.35)  # lips that keep the hub on

    board_y = p.board_y
    for x in (-13.1, 13.1):
        part += _cyl(x, 48.6, 3.4, board_y, 4.7)  # seat
        part += _cyl(x, 48.6, 1.8, board_y - 1.6, board_y)  # pin through the board notch
    for x in (-12.6, 12.6):
        part += _cyl(x, 11.5, 2.4, board_y, 4.7)
    for x in (-15.15, 15.15):
        part += _box(x, 29, 3.9, 3.6, board_y - 1, 4.7)

    for x, z in SCREWS:
        part += _cyl(x, z, 6.2, -1.7, 4.7)
    for x in (-4.6, 4.6):
        part += _box(x, 2.1, 2, 6.2, -2.3, 4.7)  # cheeks that carry the strap bar
    for x in (-4.225, 4.225):
        part -= _box(x, 2.65, 1.45, 3.1, -2.4, 2.4)

    for x in (-p.bx, p.bx):
        for row in p.rows:
            part -= _cyl(x, row, p.hole_d, FACE_Y - (1.4 + p.collar_h), FACE_Y)
    part -= _cyl(0, 60.5, 1.2, FACE_Y - 1.6, FACE_Y)  # LED window
    part -= _span(-3.5, 3.5, -2.3, 3.6, -3.8, 0.2)  # strap exit

    for x in (-11.15, 11.15):
        part += _box(x, 67.075, 5.5, 0.65, -2.3, -1.5)  # ledges that catch the lid tabs
    for x in (-11.1, 11.1):
        part -= _span(x - 2.7, x + 2.7, -1.5, -0.3, 65.0, 67.75)

    for z in RAIL_Z:
        for x in (-17.25, 17.25):
            part -= _span(x - 0.45, x + 0.45, -1.5, 0.6, z - 1.8, z + 0.8)  # groove
            part -= _span(x - 0.45, x + 0.45, -2.3, -1.5, z - 1.8, z - 0.2)  # entry notch

    for x, z in SCREWS:
        part -= _cyl(x, z, 2.5, -1.8, 5.1)  # M3 pilot
    return _one(part)


def back(p: Params) -> Solid:
    """Sliding lid, locked by the two screws."""
    part = _shell(BACK_Y, PARTING_Y, BACK_Y)
    part -= _cavity(-4.7, -2.3)

    for side in (-1, 1):
        x = side * (16.8 - p.fit - 0.45)
        part += _box(x, 33, 0.9, 56, -4.8, -0.3)  # tongue
    for x in (-11.1, 11.1):
        # 0.3 under the front ledge (66.75) and 0.3 over the board (64.5) when the lid is 1 mm low
        part += _box(x, 65.325, 5, 2.25, -4.8, -3.3)
        part += _box(x, 65.975, 5, 0.95, -3.3, -1.7)  # stops above the antenna solder joint
        part += _box(x, 66.125, 5, 0.65, -4.8, -0.5)
        part += _box(x, 66.625, 5, 1.65, -1.2, -0.5)  # tab that rises behind a ledge, 0.3 off it
    for x in (-15.6, 15.6):
        part -= _box(x, 29.5, 3, 5.2, -4.8, -0.2)  # gaps for the front shell side keys
    for z in RAIL_Z:
        for x in (-16.9, 16.9):
            part += _box(x, z, 1.2, 1.2, -1.35, 0.4)

    pad_y = p.board_y - 1.1  # 0.1 behind the board
    for x in (-12.8, 12.8):
        for z in (53.5, 36):
            part += _box(x, z, 1.8, 4, -4.8, pad_y)
        part += _box(x, 10.5, 1.8, 2, -4.8, pad_y)
    for x in (-15.05, 15.05):
        for z in (53.5, 11.5):
            part += _box(x, z, 0.8, 4, -4.8, -0.8)

    part -= _box(0, -1.75, 8, 1, -3.2, -2.3)  # pry slot: needs a coin, which keeps small hands off
    for x, z in SCREWS:
        part += _cyl(x, z, 8, -4.8, -2.4)
        part += _cyl(x, z, 6.2, -2.4, -1.8)
    for x, z in SCREWS:
        part -= _cyl(x, z, 3.3, -6.3, -1.7)
        part -= _cyl(x, z, 6.2, -6.2, -3.1)  # head seat
    for x in (-4.2, 4.2):
        part += _box(x, 3.15, 1, 1.7, -4.8, -0.75)  # keeps the strap bar down
    return _one(part)


def bar(p: Params) -> Solid:
    """Strap bar, printed lying flat so that the strap does not pull its layers apart."""
    return _box(0, 2.65, 9.6, 3, -0.65, 2.35)


def button_pair(p: Params) -> Solid:
    """Two linked buttons, printed twice. Their caps sit slightly below the face."""
    cap_y = 5.8
    back_y = cap_y - 3.2
    hub_z, radius, half = -7.3, 6.9, p.link_w / 2

    part = None
    for x in (-p.bx, p.bx):
        cap = _cyl(x, 0, p.cap_d, 3.7, cap_y)
        cap = _chamfer_end(cap, 0.5, front_end=True)
        button = cap + _cyl(x, 0, 11.5, back_y, 3.7)
        part = button if part is None else part + button

    link_y = back_y + 0.8
    outer, inner = radius + half, radius - half
    for side in (-1, 1):
        part += _span(*sorted((side * 1.8, side * p.bx)), back_y, link_y, -outer, -inner)
        # quarter ring around the button centre
        ring = _cyl(side * p.bx, 0, 2 * outer, back_y, link_y) - _cyl(
            side * p.bx, 0, 2 * inner, back_y, link_y
        )
        part += ring & _span(*sorted((side * p.bx, side * (p.bx + outer))), back_y, link_y, -outer, 0)
        part += _box(side * (p.bx + 6), 0, 1.6, p.link_w, back_y, link_y)

    hub = _cyl(0, hub_z, 5.9, back_y, link_y)
    hub -= _box(0, hub_z, 1.3, 3.3, back_y, link_y)
    hub -= _box(0, hub_z, 3.3, 1.3, back_y, link_y)
    part += hub
    return _one(part)


def pcb(p: Params) -> Shape:
    """Control volume of the original board, taken from photos. Never printed.

    Several solids: the coil does not touch the board.
    """
    board = _span(-14.5, 14.5, -1.5, -0.5, 9.5, 64.5) - _box(0, 63.5, 16, 2.4, -1.5, -0.5)
    for x in (-14.7, 13.1):
        slot = _box(x + 0.8, 48.6, 1.6, 2.6, -1.5, -0.5)
        slot += _cyl(x, 48.6, 2.6, -1.5, -0.5) + _cyl(x + 1.6, 48.6, 2.6, -1.5, -0.5)
        board -= slot
    for x in (-14.6, 14.6):
        board -= _box(x, 29, 3.6, 4, -1.5, -0.5)
    part = board + _cyl(-2, 18, 20.8, -0.5, 4.5)  # battery holder
    for x in (-7.3, 7.3):
        for z in (57.4, 42.6):
            part += _box(x, z, 4.6, 4.6, -0.5, 2.1)
    part += _box(0, 17, 19, 14, -3.0, -1.5)
    for x in (-10.4, 10.4):  # antenna solder joints behind the board, estimated from photos
        part += _cyl(x, 63, 2.4, -3.0, -1.5)
    coil = Solid.make_cylinder(1.4, 16.4, Plane(origin=(-8.2, -1, 64.2), x_dir=(0, 1, 0), z_dir=(1, 0, 0)))
    # Drawn with the board at y = -0.5, then moved with it.
    return (part + coil).translate((0, p.board_y + 0.5, 0))


def screw(p: Params, x: float = 9) -> Solid:
    """Control volume of an M3x8 machine screw, shank drawn at its thread core."""
    return _one(_cyl(x, 4, 5.5, -6.1, -3.1) + _cyl(x, 4, 2.45, -3.1, 4.9))


def parts(p: Params) -> dict[str, Solid]:
    """Printed parts, in assembled coordinates (the button pair around its own origin)."""
    return {"front": front(p), "back": back(p), "bar": bar(p), "button_pair": button_pair(p)}


QUANTITIES = {"front": 1, "back": 1, "bar": 1, "button_pair": 2}

# One plate per filament: the case on filament 1, the buttons and the strap bar on filament 2.
PLATES = (("Boitier et barre", ("front", "back", "bar")), ("Boutons", ("button_pair", "button_pair")))

# Rotation that puts each part on the print bed, chosen for strength between layers.
PRINT_ROTATION = {"front": Rot(X=-90), "back": Rot(X=90), "bar": Rot(X=-90), "button_pair": Rot(X=90)}

# Overlaps that are intended: the lips of each cross keep the hub on, which is pushed past them.
ALLOWED_OVERLAPS = {("front", "buttons_top"): 0.5, ("front", "buttons_low"): 0.5}
CONTROL_VOLUMES = ("pcb", "screw_right", "screw_left")  # in assembly() but not printed


# Assembly instructions: the parts each step adds, in order (see `scripts/render_steps.py`).
ASSEMBLY_STEPS = (
    ("front",),
    ("buttons_top", "buttons_low"),
    ("bar",),
    ("pcb",),
    ("back",),
    ("screw_right", "screw_left"),
)
INSERTION = (0, -30, 0)  # parts come in from the back


def assembly(p: Params) -> dict[str, Shape]:
    """Every part and control volume, mounted."""
    printed = parts(p)
    pair = printed.pop("button_pair")
    return printed | {
        "buttons_top": pair.translate((0, 0, p.row1)),
        "buttons_low": pair.translate((0, 0, p.row2)),
        "pcb": pcb(p),
        "screw_right": screw(p, 9),
        "screw_left": screw(p, -9),
    }
