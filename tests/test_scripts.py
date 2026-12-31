import shutil

import build
import check_models
import check_photos
import gallery
import modellib
import pytest
from build123d import Box, Pos, import_step
from PIL import Image


def test_photo_with_gps_is_refused(tmp_path):
    photo = tmp_path / "models" / "x" / "photos" / "a.jpg"
    photo.parent.mkdir(parents=True)
    exif = Image.Exif()
    exif[0x8825] = {1: "N"}
    Image.new("RGB", (4, 4)).save(photo, exif=exif)
    assert check_photos.errors(tmp_path)


def test_clean_photo_passes_and_unknown_format_does_not(tmp_path):
    photos = tmp_path / "models" / "x" / "photos"
    photos.mkdir(parents=True)
    Image.new("RGB", (4, 4)).save(photos / "a.jpg")
    assert check_photos.errors(tmp_path) == []
    (photos / "b.heic").write_bytes(b"x")
    assert check_photos.errors(tmp_path)


def test_a_model_missing_from_the_gallery_is_reported(tmp_path):
    shutil.copytree(modellib.ROOT / "models", tmp_path / "models")
    (tmp_path / "README.md").write_text(f"# x\n\n{gallery.START}\n{gallery.END}\n", encoding="utf-8")
    assert gallery.run(tmp_path, check=True) == 1
    assert gallery.run(tmp_path, check=False) == 0
    assert gallery.run(tmp_path, check=True) == 0
    assert "boitier-scs-4b" in (tmp_path / "README.md").read_text(encoding="utf-8")


def test_a_model_without_readme_is_reported(tmp_path):
    (tmp_path / "models" / "x").mkdir(parents=True)
    (tmp_path / "models" / "x" / "model.py").write_text("")
    assert any("README" in e for e in check_models.structure_errors(tmp_path))


def test_overlapping_solids_are_reported_unless_allowed():
    shapes = {"a": Box(2, 2, 2), "b": Pos(1, 0, 0) * Box(2, 2, 2)}
    assert check_models.interferences(shapes, {})
    assert check_models.interferences(shapes, {("a", "b"): 5}) == []


def test_a_part_in_two_solids_is_reported():
    two = Box(1, 1, 1) + Pos(5, 0, 0) * Box(1, 1, 1)
    assert check_models.solid_errors("m", {"p": two})


def test_build_removes_the_per_part_step_of_an_earlier_build(tmp_path):
    stale = tmp_path / "boitier-scs-4b-front.step"
    stale.write_text("old")
    build.run(tmp_path)
    assert not stale.exists()


def test_build_writes_a_3mf_per_part_and_one_step_of_the_mounted_model(tmp_path):
    written = build.run(tmp_path)
    names = {p.name for p in written}
    for part in ("front", "back", "bar", "button_pair"):
        assert f"boitier-scs-4b-{part}.3mf" in names
    assert [n for n in names if n.endswith(".step")] == ["boitier-scs-4b.step"]
    # front, back, bar and two button pairs, without the board and the screws
    assert len(import_step(tmp_path / "boitier-scs-4b.step").solids()) == 5
    assert all(p.stat().st_size > 0 for p in written)


@pytest.mark.parametrize("where", ["models/x/plan.jpg", "root.jpg", "docs/a.jpg"])
def test_metadata_is_refused_anywhere_in_the_repository(tmp_path, where):
    photo = tmp_path / where
    photo.parent.mkdir(parents=True, exist_ok=True)
    exif = Image.Exif()
    exif[0x8825] = {1: "N"}
    Image.new("RGB", (4, 4)).save(photo, exif=exif)
    assert check_photos.errors(tmp_path)


@pytest.mark.parametrize("name", ["wide.png", "drawing.svg"])
def test_an_image_unfit_for_a_readme_is_refused(tmp_path, name):
    path = tmp_path / "models" / "x" / "montage" / name
    path.parent.mkdir(parents=True)
    if path.suffix == ".svg":
        path.write_text('<svg width="200mm" height="400mm"/>')
    else:
        Image.new("RGB", (check_photos.MAX_SIDE + 1, 10)).save(path)
    assert check_photos.errors(tmp_path)


def test_images_of_the_environment_are_ignored(tmp_path):
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "a.gif").write_bytes(b"x")
    assert check_photos.errors(tmp_path) == []
