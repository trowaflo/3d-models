import collections
import json
import re
import xml.etree.ElementTree as ET
import zipfile

import build
import modellib
import plates
import pytest
from build123d import Box
from lib3mf import get_wrapper

CORE = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    out = tmp_path_factory.mktemp("dist")
    assert out / "boitier-scs-4b-plateaux.3mf" in build.run(out)
    with zipfile.ZipFile(out / "boitier-scs-4b-plateaux.3mf") as z:
        return (
            ET.fromstring(z.read("3D/3dmodel.model")),
            ET.fromstring(z.read("Metadata/model_settings.config")),
            json.loads(z.read("Metadata/project_settings.config")),
        )


def meta(node):
    return {m.get("key"): m.get("value") for m in node.findall("metadata")}


def test_it_declares_itself_a_bambu_studio_project(project):
    model, _, _ = project
    names = {m.get("name"): m.text for m in model.findall(f"{CORE}metadata")}
    assert re.match(r"BambuStudio-", names["Application"])


def test_lib3mf_reads_it_strictly(tmp_path):
    path = plates.write(tmp_path / "x.3mf", (("a", ("p",)),), {"p": Box(10, 10, 10)})
    reader = get_wrapper().CreateModel().QueryReader("3mf")
    reader.SetStrictModeActive(True)
    reader.ReadFromFile(str(path))
    assert reader.GetWarningCount() == 0


def test_the_project_config_covers_both_filaments():
    config = json.loads(plates.project_settings(2))
    assert config["version"] == plates.VERSION
    assert config["filament_self_index"] == ["1", "2"]
    for key in ("filament_colour", "filament_settings_id", "filament_extruder_variant"):
        assert len(config[key]) == 2, key
    with pytest.raises(ValueError, match="too many"):
        plates.project_settings(3)


def test_the_process_overrides_are_declared(project):
    _, _, config = project
    assert config["sparse_infill_pattern"] == "gyroid"
    assert config["reduce_crossing_wall"] == "1"
    assert config["max_travel_detour_distance"] == "100%"
    # Bambu Studio drops an override that is not listed here
    assert set(config["different_settings_to_system"][0].split(";")) == {
        "max_travel_detour_distance",
        "reduce_crossing_wall",
        "sparse_infill_pattern",
    }


def test_plates_follow_the_grid_of_bambu_studio():
    assert [plates.origin(i, 3) for i in range(3)] == [(0, 0), (plates.STRIDE, 0), (0, -plates.STRIDE)]


def test_two_plates_each_on_its_filament(project):
    _, config, _ = project
    objects = {o.get("id"): (meta(o)["name"], meta(o)["extruder"]) for o in config.findall("object")}
    found = [
        sorted(objects[meta(i)["object_id"]] for i in plate.findall("model_instance"))
        for plate in config.findall("plate")
    ]
    assert found == [
        [("back", "1"), ("bar", "1"), ("front", "1")],
        [("button_pair", "2"), ("button_pair", "2")],
    ]


def test_every_mesh_is_closed_and_sits_on_its_plate(project):
    model, config, _ = project
    plate_of = {
        meta(i)["object_id"]: n
        for n, plate in enumerate(config.findall("plate"))
        for i in plate.findall("model_instance")
    }
    wrapped = {
        o.find(f"{CORE}components/{CORE}component").get("objectid"): o.get("id")
        for o in model.iter(f"{CORE}object")
        if o.find(f"{CORE}components") is not None
    }
    for obj in model.iter(f"{CORE}object"):
        if obj.get("id") not in wrapped:
            continue
        points = [[float(v.get(a)) for a in "xyz"] for v in obj.iter(f"{CORE}vertex")]
        xs, ys, zs = zip(*points, strict=True)
        left = plate_of[wrapped[obj.get("id")]] * plates.STRIDE
        assert left < min(xs) and max(xs) < left + plates.BED, obj.get("id")
        assert min(ys) > 0 and max(ys) < plates.BED, obj.get("id")
        assert min(zs) == pytest.approx(0, abs=1e-3), obj.get("id")
        edges = collections.Counter()
        for t in obj.iter(f"{CORE}triangle"):
            a, b, c = (t.get(k) for k in ("v1", "v2", "v3"))
            edges.update(frozenset(e) for e in ((a, b), (b, c), (c, a)))
        assert set(edges.values()) == {2}, obj.get("id")


def test_plates_must_hold_every_quantity(tmp_path):
    model = modellib.load(modellib.ROOT / "models" / "boitier-scs-4b")
    with pytest.raises(ValueError, match="button_pair"):
        plates.check_quantities((("a", ("front", "back", "bar", "button_pair")),), model.QUANTITIES)


def test_a_row_wider_than_the_bed_is_refused(tmp_path):
    with pytest.raises(ValueError, match="wide"):
        plates.write(tmp_path / "x.3mf", (("a", ("p", "p")),), {"p": Box(150, 10, 10)})
