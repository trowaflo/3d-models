"""Write one 3MF holding every plate of a model, that Bambu Studio opens as a project.

It carries the layout, the filament slot of each plate (plate 1 on filament 1, and so on) and the names
of the printer, process and filament presets, left unchanged.
"""

import collections
import math
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import quoteattr

from build123d import Mesher

BED = 256  # mm, Bambu A1
STRIDE = BED * 1.2  # Bambu Studio spaces plates by 1.2 bed widths
GAP = 6  # mm between two parts
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
BAMBU = "http://schemas.bambulab.com/package/2021"
# Saved by Bambu Studio for an A1 and two PETG filaments (black, red), with the system presets.
SETTINGS = Path(__file__).parent / "bambu_a1_petg.json"
FILAMENTS = 2
VERSION = "02.09.02.65"  # an older one is taken for an outdated Bambu Studio

CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
    "</Types>"
)
RELS = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
    'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
)


def check_quantities(plates, quantities: dict) -> None:
    placed = collections.Counter(name for _, names in plates for name in names)
    wrong = sorted(n for n in set(placed) | set(quantities) if placed[n] != quantities.get(n, 0))
    if wrong:
        raise ValueError(f"plates do not hold the right quantity of: {', '.join(wrong)}")


def _mesh(shape) -> tuple[list, list]:
    """Vertices and triangles of a shape, welded into a closed mesh by build123d."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "part.3mf"
        mesher = Mesher()
        mesher.add_shape(shape)
        mesher.write(path)
        with zipfile.ZipFile(path) as z:
            root = ET.fromstring(z.read("3D/3dmodel.model"))
    vertices = [[float(v.get(a)) for a in "xyz"] for v in root.iter(f"{{{CORE}}}vertex")]
    triangles = [[t.get(k) for k in ("v1", "v2", "v3")] for t in root.iter(f"{{{CORE}}}triangle")]
    return vertices, triangles


def _meta(key: str, value) -> str:
    return f"<metadata key={quoteattr(key)} value={quoteattr(str(value))}/>"


def origin(index: int, count: int) -> tuple[float, float]:
    """Corner of a plate. Bambu Studio lays plates on a grid of ceil(sqrt(count)) columns, downwards."""
    row, column = divmod(index, math.ceil(math.sqrt(count)))
    return column * STRIDE, -row * STRIDE


def project_settings(filaments: int) -> str:
    """Without this file Bambu Studio imports the geometry alone and drops the plates."""
    if filaments > FILAMENTS:
        raise ValueError(f"too many plates: {FILAMENTS} at most")
    return SETTINGS.read_text(encoding="utf-8")


def write(path: Path, plates, shapes: dict) -> Path:
    """`plates` is ((plate name, (part name, ...)), ...); `shapes` are already in print orientation."""
    settings_json = project_settings(len(plates))
    meshes = {name: _mesh(shape) for name, shape in shapes.items()}
    objects, items, settings, layout = [], [], [], []
    number = 0
    for index, (title, names) in enumerate(plates):
        sizes = [shapes[n].bounding_box() for n in names]
        width = sum(b.size.X for b in sizes) + GAP * (len(names) - 1)
        if width > BED or max(b.size.Y for b in sizes) > BED:
            raise ValueError(f"plate {title}: parts too wide for one row on the bed")
        left, bottom = origin(index, len(plates))
        x = left + (BED - width) / 2
        instances = []
        for name, box in zip(names, sizes, strict=True):
            number += 1
            dx, dy = x - box.min.X, bottom + BED / 2 - (box.min.Y + box.max.Y) / 2
            x += box.size.X + GAP
            vertices, triangles = meshes[name]
            points = "".join(
                f'<vertex x="{a + dx:.6f}" y="{b + dy:.6f}" z="{c:.6f}"/>' for a, b, c in vertices
            )
            faces = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in triangles)
            mesh_id, placed_id = 2 * number - 1, 2 * number
            objects.append(
                f'<object id="{mesh_id}" type="model">'
                f"<mesh><vertices>{points}</vertices><triangles>{faces}</triangles></mesh></object>"
                f'<object id="{placed_id}" type="model">'
                f'<components><component objectid="{mesh_id}"/></components></object>'
            )
            items.append(f'<item objectid="{placed_id}"/>')
            settings.append(
                f'<object id="{placed_id}">{_meta("name", name)}{_meta("extruder", index + 1)}'
                f'<part id="{mesh_id}" subtype="normal_part">{_meta("name", name)}</part></object>'
            )
            instances.append(
                "<model_instance>"
                + _meta("object_id", placed_id)
                + _meta("instance_id", 0)
                + _meta("identify_id", 100 + number)
                + "</model_instance>"
            )
        layout.append(
            "<plate>"
            + _meta("plater_id", index + 1)
            + _meta("plater_name", title)
            + _meta("locked", "false")
            + "".join(instances)
            + "</plate>"
        )

    model = (
        f'<?xml version="1.0" encoding="UTF-8"?>'
        f'<model unit="millimeter" xmlns="{CORE}" xmlns:BambuStudio="{BAMBU}">'
        f'<metadata name="Application">BambuStudio-{VERSION}</metadata>'
        '<metadata name="BambuStudio:3mfVersion">1</metadata>'
        f"<resources>{''.join(objects)}</resources><build>{''.join(items)}</build></model>"
    )
    config = f'<?xml version="1.0" encoding="UTF-8"?><config>{"".join(settings + layout)}</config>'
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("3D/3dmodel.model", model)
        z.writestr("Metadata/model_settings.config", config)
        z.writestr("Metadata/project_settings.config", settings_json)
    return path
