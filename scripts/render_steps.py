"""Draw one image per assembly step: parts in place in black, parts being added in red."""

from pathlib import Path

import modellib
from build123d import Color, Compound, ExportSVG, Pos, Vector

VIEW_FROM = Vector(-120, -260, 90)  # seen from the back and the side, where parts are inserted


def project(shape, centre: Vector):
    visible, _ = shape.project_to_viewport(centre + VIEW_FROM, (0, 0, 1), look_at=centre)
    return visible


def add_background(path: Path) -> None:
    """White background: black lines vanish on a dark theme."""
    text = path.read_text()
    start = text.index(">", text.index("<svg")) + 1
    x, y, w, h = text[text.index('viewBox="') + 9 :].split('"')[0].split()
    rect = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="white"/>'
    path.write_text(text[:start] + rect + text[start:])


def render(model, out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    mounted = model.assembly(model.Params())
    insertion = Vector(*model.INSERTION)
    centre = Compound(list(mounted.values())).bounding_box().center() + insertion * 0.5
    placed, written = [], []
    for number, names in enumerate(model.ASSEMBLY_STEPS, 1):
        offset = insertion if placed else Vector()
        added = [Pos(*offset) * mounted[n] for n in names]
        svg = ExportSVG(scale=5, margin=5)
        svg.add_layer("placed", line_weight=0.25)
        svg.add_layer("added", line_color=Color(0.85, 0.1, 0.1), line_weight=0.45)
        svg.add_shape(project(Compound(placed + added), centre), layer="placed")
        svg.add_shape(project(Compound(added), centre), layer="added")
        path = out / f"etape-{number}.svg"
        svg.write(path)
        add_background(path)
        written.append(path)
        placed += [mounted[n] for n in names]
    return written


def main() -> None:
    for folder in modellib.model_dirs():
        model = modellib.load(folder)
        if hasattr(model, "ASSEMBLY_STEPS"):
            for path in render(model, folder / "montage"):
                print(path)


if __name__ == "__main__":
    main()
