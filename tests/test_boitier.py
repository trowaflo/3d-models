import modellib
import pytest

model = modellib.load(modellib.ROOT / "models" / "boitier-scs-4b")
P = model.Params()


@pytest.fixture(scope="module")
def parts():
    return model.parts(P)


@pytest.fixture(scope="module")
def assembly():
    return model.assembly(P)


def test_every_printed_part_is_one_valid_solid(parts):
    assert set(parts) == {"front", "back", "bar", "button_pair"}
    for name, solid in parts.items():
        assert len(solid.solids()) == 1, name
        assert solid.is_valid, name
        assert solid.volume > 0, name


@pytest.mark.parametrize(("name", "value"), [("hole_d", 12), ("fit", 0.01), ("collar_h", 3), ("cap_d", 11)])
def test_a_value_out_of_range_is_refused(name, value):
    with pytest.raises(ValueError, match=name):
        model.Params(**{name: value})


def test_closed_case_does_not_outgrow_the_original(assembly):
    for name in ("front", "back"):
        box = assembly[name].bounding_box()
        assert box.min.X >= -18.401 and box.max.X <= 18.401, name
        assert box.min.Y >= -6.101 and box.max.Y <= 6.101, name
        assert box.min.Z >= -2.001 and box.max.Z <= 69.001, name


@pytest.mark.parametrize("screw", ["screw_right", "screw_left"])
def test_each_screw_crosses_the_lid_and_reaches_the_front_pilot(assembly, screw):
    box = assembly[screw].bounding_box()
    assert box.min.Y < -3.1 and box.max.Y > -1.7


def test_front_has_the_led_hole(parts):
    from build123d import Vector

    assert not parts["front"].is_inside(Vector(0, 5.5, 60.5))
    assert parts["front"].is_inside(Vector(2, 5.5, 60.5))


def test_strap_bar_stays_clear_of_the_board(assembly):
    overlap = assembly["bar"].intersect(assembly["pcb"])
    assert overlap is None or sum(s.volume for s in overlap.solids()) == 0
