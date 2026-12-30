"""Check every model: folder layout, valid solids, no unintended interference."""

import itertools
import sys
from pathlib import Path

import modellib


def structure_errors(root: Path) -> list[str]:
    errors = []
    for folder in sorted(p for p in (root / "models").iterdir() if p.is_dir()):
        errors += [
            f"{folder.name}: {n} missing" for n in ("model.py", "README.md") if not (folder / n).is_file()
        ]
    return errors


def solid_errors(model: str, parts: dict) -> list[str]:
    errors = []
    for name, shape in parts.items():
        solids = shape.solids()
        if len(solids) != 1 or not shape.is_valid or solids[0].volume <= 0:
            errors.append(f"{model}/{name}: expected one valid solid, got {len(solids)}")
    return errors


def interferences(shapes: dict, allowed: dict, model: str = "") -> list[str]:
    errors = []
    for (a, sa), (b, sb) in itertools.combinations(shapes.items(), 2):
        common = sa & sb
        volume = 0 if common is None else sum(s.volume for s in common.solids())
        limit = allowed.get((a, b), allowed.get((b, a), 1e-3))
        if volume > limit:
            errors.append(f"{model}: {a} and {b} overlap by {volume:.3f} mm3")
    return errors


def main(root: Path = modellib.ROOT) -> int:
    errors = structure_errors(root)
    for folder in modellib.model_dirs(root):
        model = modellib.load(folder)
        params = model.Params()
        errors += solid_errors(folder.name, model.parts(params))
        errors += interferences(model.assembly(params), model.ALLOWED_OVERLAPS, folder.name)
    print("\n".join(errors) or "models OK")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
