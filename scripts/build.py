"""Export every printed part as 3MF, oriented for the print bed, and each model as one mounted STEP."""

import argparse
from pathlib import Path

import modellib
import plates
from build123d import Compound, Mesher, Pos, export_step


def on_bed(shape, rotation):
    turned = rotation * shape
    return Pos(0, 0, -turned.bounding_box().min.Z) * turned


def mounted(model, name: str, params) -> Compound:
    """The printed parts in place, without the volumes that only serve to check interferences."""
    skip = getattr(model, "CONTROL_VOLUMES", ())
    children = []
    for label, shape in model.assembly(params).items():
        if label not in skip:
            shape.label = label
            children.append(shape)
    return Compound(label=name, children=children)


def run(out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for folder in modellib.model_dirs():
        model = modellib.load(folder)
        placed_parts = {}
        for name, shape in model.parts(model.Params()).items():
            placed = placed_parts[name] = on_bed(shape, model.PRINT_ROTATION[name])
            mesh = Mesher()
            mesh.add_shape(placed)
            # A STEP per part left by an older build would pass for a current export.
            (out / f"{folder.name}-{name}.step").unlink(missing_ok=True)
            threemf = out / f"{folder.name}-{name}.3mf"
            mesh.write(threemf)
            written.append(threemf)
        step = out / f"{folder.name}.step"
        export_step(mounted(model, folder.name, model.Params()), step)
        written.append(step)
        if hasattr(model, "PLATES"):
            plates.check_quantities(model.PLATES, model.QUANTITIES)
            project = out / f"{folder.name}-plateaux.3mf"
            written.append(plates.write(project, model.PLATES, placed_parts))
    return written


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=modellib.ROOT / "dist")
    for path in run(ap.parse_args().out):
        print(path)
