"""Write one 3MF holding every plate of a model, that Bambu Studio opens as a project.

It carries the layout and the filament slot of each plate (plate 1 on filament 1, and so on), no print
settings: those are chosen and saved in Bambu Studio.
"""

import collections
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


def write(path: Path, plates, shapes: dict) -> Path:
    """`plates` is ((plate name, (part name, ...)), ...); `shapes` are already in print orientation."""
    meshes = {name: _mesh(shape) for name, shape in shapes.items()}
    objects, items, settings, layout = [], [], [], []
    number = 0
    for index, (title, names) in enumerate(plates):
        sizes = [shapes[n].bounding_box() for n in names]
        width = sum(b.size.X for b in sizes) + GAP * (len(names) - 1)
        if width > BED or max(b.size.Y for b in sizes) > BED:
            raise ValueError(f"plate {title}: parts too wide for one row on the bed")
        x = index * STRIDE + (BED - width) / 2
        instances = []
        for name, box in zip(names, sizes, strict=True):
            number += 1
            dx, dy = x - box.min.X, BED / 2 - (box.min.Y + box.max.Y) / 2
            x += box.size.X + GAP
            vertices, triangles = meshes[name]
            points = "".join(
                f'<vertex x="{a + dx:.6f}" y="{b + dy:.6f}" z="{c:.6f}"/>' for a, b, c in vertices
            )
            faces = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in triangles)
            objects.append(
                f'<object id="{number}" name={quoteattr(name)} type="model">'
                f"<mesh><vertices>{points}</vertices><triangles>{faces}</triangles></mesh></object>"
            )
            items.append(f'<item objectid="{number}" printable="1"/>')
            settings.append(
                f'<object id="{number}">{_meta("name", name)}{_meta("extruder", index + 1)}'
                f'<part id="{number}" subtype="normal_part">{_meta("name", name)}</part></object>'
            )
            instances.append(
                "<model_instance>"
                + _meta("object_id", number)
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
        f'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="{CORE}">'
        '<metadata name="Application">BambuStudio-01.10.00.00</metadata>'
        '<metadata name="BambuStudio:3mfVersion">1</metadata>'
        f"<resources>{''.join(objects)}</resources><build>{''.join(items)}</build></model>"
    )
    config = f'<?xml version="1.0" encoding="UTF-8"?><config>{"".join(settings + layout)}</config>'
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("3D/3dmodel.model", model)
        z.writestr("Metadata/model_settings.config", config)
    return path
