"""Export every printed part as STEP and 3MF, oriented for the print bed."""

import argparse
from pathlib import Path

import modellib
import plates
from build123d import Mesher, Pos, export_step


def on_bed(shape, rotation):
    turned = rotation * shape
    return Pos(0, 0, -turned.bounding_box().min.Z) * turned


def run(out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for folder in modellib.model_dirs():
        model = modellib.load(folder)
        placed_parts = {}
        for name, shape in model.parts(model.Params()).items():
            placed = placed_parts[name] = on_bed(shape, model.PRINT_ROTATION[name])
            step = out / f"{folder.name}-{name}.step"
            export_step(placed, step)
            mesh = Mesher()
            mesh.add_shape(placed)
            threemf = step.with_suffix(".3mf")
            mesh.write(threemf)
            written += [step, threemf]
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
