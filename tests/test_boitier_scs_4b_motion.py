"""Move the parts the way hands do: the lid going in and sliding up, the buttons being pressed.

Rigid, perfectly printed parts: these tests prove room is left, not that a print fits.
"""

import modellib
import pytest
from build123d import Pos

model = modellib.load(modellib.ROOT / "models" / "boitier-scs-4b")
params = model.Params()
mounted = model.assembly(params)
front, back = mounted["front"], mounted["back"]

# The lid comes in from the back, about 1 mm low, then slides up. The side lugs allow 0.8 to 1.2.
LOW = (-1.2, -1.0, -0.8)
APPROACH = [(dy, dz) for dy in (-3, -2, -1.5, -1, -0.5, -0.25) for dz in LOW]
SLIDE = [(0, dz / 100) for dz in range(-120, 1, 10)]
TOP = 60  # the lugs are above this height


def overlap(a, b) -> float:
    common = a & b
    return 0.0 if common is None else sum(s.volume for s in common.solids())


@pytest.mark.parametrize("dy,dz", APPROACH + SLIDE)
def test_the_lid_moves_without_touching(dy, dz):
    lid = Pos(0, dy, dz) * back
    for name in ("front", "pcb", "bar", "buttons_top", "buttons_low"):
        assert overlap(mounted[name], lid) < 0.01, name


@pytest.mark.parametrize("dy,dz", [(-1.5, -1.0), (-1, -1.0), (-0.5, -1.0), (0, -1.0), (0, -0.5), (0, 0)])
@pytest.mark.parametrize("shift", [-0.29, 0.29])
def test_the_top_lugs_keep_room_for_printing_errors(dy, dz, shift):
    lugs = back & model._box(0, (TOP + 70) / 2, 40, 70 - TOP, -7, 1)
    assert overlap(front, Pos(0, dy, dz + shift) * lugs) < 0.01


@pytest.mark.parametrize("dy,dz", [(-1.5, -1.0), (0, -1.0), (0, 0)])
def test_the_board_keeps_room_under_the_lugs(dy, dz):
    assert overlap(mounted["pcb"], Pos(0, dy, dz - 0.29) * back) < 0.01


@pytest.mark.parametrize("name", ["buttons_top", "buttons_low"])
@pytest.mark.parametrize("travel", [0.1, 0.3, 0.5])
def test_a_button_can_be_pressed(name, travel):
    # The hub stays on its cross: only the two buttons move, on their links.
    row = params.row1 if name == "buttons_top" else params.row2
    buttons = mounted[name] - model._box(0, row - 7.3, 6, 6, 0, 8)
    assert overlap(front, Pos(0, -travel, 0) * buttons) < 0.01


@pytest.mark.parametrize("dz", [-1.0, -0.5, 0])
def test_the_top_lugs_keep_room_behind_the_ledges(dz):
    # The ledges are printed as bridges and sag towards the tabs. The side lugs stay snug.
    lugs = back & model._box(0, (TOP + 70) / 2, 30, 70 - TOP, -7, 1)
    assert overlap(front, Pos(0, -0.29, dz) * lugs) < 0.01
