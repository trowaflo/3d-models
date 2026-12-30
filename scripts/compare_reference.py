"""Local acceptance test: compare a model with a reference STEP assembly. Not run by CI.

Usage: compare_reference.py REFERENCE.step [--set name=value ...]
"""

import argparse
import sys

import modellib
from build123d import Axis, Solid, import_step

BBOX_TOL = 0.01  # mm
VOLUME_TOL = 0.001  # relative
DIFF_TOL = 0.5  # mm3, symmetric difference


def volume(shape) -> float:
    return 0.0 if shape is None else sum(s.volume for s in shape.solids())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("reference")
    ap.add_argument("--model", default="boitier-scs-4b")
    ap.add_argument("--set", action="append", default=[], metavar="name=value")
    args = ap.parse_args()

    model = modellib.load(modellib.ROOT / "models" / args.model)
    params = model.Params(**{k: float(v) for k, v in (s.split("=", 1) for s in args.set)})
    mine = model.assembly(params)
    # Fresh Solid objects: booleans on the imported tree return the wrong pieces.
    refs = [Solid(s.wrapped) for s in import_step(args.reference).solids()]

    failed = False
    for name in ("front", "back", "bar", "buttons_top", "buttons_low"):
        # The reference export has its face toward -Y: half a turn about Z.
        solid = mine[name].rotate(Axis.Z, 180)
        centre = solid.center()
        ref = min(refs, key=lambda r: (r.center() - centre).length + abs(r.volume - solid.volume) / 1000)
        a, b = solid.bounding_box(), ref.bounding_box()
        bbox = max(abs(u - v) for u, v in zip((*a.min, *a.max), (*b.min, *b.max), strict=True))
        dvol = abs(solid.volume - ref.volume) / ref.volume
        # From the intersection: `ref - solid` returns the whole reference on these shells.
        diff = solid.volume + ref.volume - 2 * volume(solid & ref)
        ok = bbox <= BBOX_TOL and dvol <= VOLUME_TOL and diff <= DIFF_TOL
        failed |= not ok
        print(
            f"{'OK ' if ok else 'ECART'} {name:12} bbox {bbox:.4f} mm  volume {100 * dvol:.4f} %  "
            f"diff {diff:.3f} mm3  ({solid.volume:.1f} / {ref.volume:.1f})"
        )
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
