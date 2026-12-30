"""Draw one small shaded image per assembly step: parts in place in grey, parts being added in red."""

from pathlib import Path

import modellib
import numpy as np
from build123d import Vector
from PIL import Image

VIEW_FROM = Vector(-120, -260, 90)  # seen from the back and the side, where parts are inserted
SIZE = (420, 520)  # pixels: fits a README column without scrolling
SCALE = 3  # drawn larger, then reduced for smooth edges
MARGIN = 12
PLACED = (190, 194, 200)
ADDED = (222, 66, 52)
LINE = (45, 45, 50)
HIDDEN = 0.4  # mm, how far behind a surface an edge is still drawn


def camera() -> np.ndarray:
    """Rows: screen right, screen up, towards the viewer."""
    towards = VIEW_FROM.normalized()
    right = Vector(0, 0, 1).cross(towards).normalized()
    up = towards.cross(right)
    return np.array([tuple(right), tuple(up), tuple(towards)])


def mesh(shape, matrix: np.ndarray) -> tuple[np.ndarray, list]:
    vertices, triangles = shape.tessellate(0.05, 0.2)
    points = np.array([tuple(v) for v in vertices]) @ matrix.T
    edges = [np.array([tuple(edge @ (i / 40)) for i in range(41)]) @ matrix.T for edge in shape.edges()]
    return points[np.array(triangles)], edges


def fill(colour: np.ndarray, depth: np.ndarray, triangle: np.ndarray, rgb) -> None:
    (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = triangle
    area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    if abs(area) < 1e-9:
        return
    left, right = int(min(x0, x1, x2)), int(max(x0, x1, x2)) + 1
    top, bottom = int(min(y0, y1, y2)), int(max(y0, y1, y2)) + 1
    ys, xs = np.mgrid[top:bottom, left:right] + 0.5
    w1 = ((xs - x0) * (y2 - y0) - (x2 - x0) * (ys - y0)) / area
    w2 = ((x1 - x0) * (ys - y0) - (xs - x0) * (y1 - y0)) / area
    z = z0 + w1 * (z1 - z0) + w2 * (z2 - z0)
    window = depth[top:bottom, left:right]
    hit = (w1 >= -1e-6) & (w2 >= -1e-6) & (w1 + w2 <= 1 + 1e-6) & (z > window)
    window[hit] = z[hit]
    colour[top:bottom, left:right][hit] = rgb


def stroke(colour: np.ndarray, depth: np.ndarray, edge: np.ndarray) -> None:
    height, width = depth.shape
    for start, end in zip(edge, edge[1:], strict=False):
        steps = int(np.abs(end[:2] - start[:2]).max()) + 1
        for x, y, z in np.linspace(start, end, steps + 1):
            col, row = int(x), int(y)
            if 1 <= col < width - 1 and 1 <= row < height - 1 and z >= depth[row, col] - HIDDEN:
                colour[row - 1 : row + 2, col - 1 : col + 2] = LINE


def draw(meshes: list, fit) -> Image.Image:
    width, height = SIZE[0] * SCALE, SIZE[1] * SCALE
    colour = np.full((height, width, 3), 255, dtype=np.uint8)
    depth = np.full((height, width), -np.inf)
    light = np.array([0.3, 0.5, 0.81])
    for triangles, _, rgb in meshes:
        for triangle in triangles:
            normal = np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])
            length = np.linalg.norm(normal)
            if length:
                shade = 0.55 + 0.45 * abs(normal @ light) / length
                fill(colour, depth, fit(triangle), np.array(rgb) * shade)
    for _, edges, _ in meshes:
        for edge in edges:
            stroke(colour, depth, fit(edge))
    return Image.fromarray(colour).resize(SIZE, Image.Resampling.LANCZOS)


def render(model, out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    mounted = model.assembly(model.Params())
    insertion = Vector(*model.INSERTION)
    matrix = camera()
    steps, placed = [], []
    for names in model.ASSEMBLY_STEPS:
        offset = insertion if placed else Vector()
        added = [mesh(mounted[n].translate(offset), matrix) + (ADDED,) for n in names]
        steps.append(placed + added)
        placed = placed + [mesh(mounted[n], matrix) + (PLACED,) for n in names]

    # One framing for every step, so that the case does not move from image to image.
    everything = np.concatenate([t.reshape(-1, 3) for step in steps for t, _, _ in step])
    low, high = everything.min(axis=0), everything.max(axis=0)
    space = np.array(SIZE) - 2 * MARGIN
    zoom = (space / (high - low)[:2]).min() * SCALE
    middle = (low + high)[:2] / 2
    centre = np.array(SIZE) * SCALE / 2

    def fit(points: np.ndarray) -> np.ndarray:
        fitted = points.copy()
        fitted[:, :2] = (points[:, :2] - middle) * zoom * (1, -1) + centre
        return fitted

    written = []
    for number, step in enumerate(steps, 1):
        path = out / f"etape-{number}.png"
        draw(step, fit).save(path, optimize=True)
        written.append(path)
    return written


def main() -> None:
    for folder in modellib.model_dirs():
        model = modellib.load(folder)
        if hasattr(model, "ASSEMBLY_STEPS"):
            for path in render(model, folder / "montage"):
                print(path)


if __name__ == "__main__":
    main()
