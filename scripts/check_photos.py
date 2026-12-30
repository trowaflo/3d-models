"""Refuse photos that carry metadata (GPS, camera, XMP) or that cannot be inspected."""

import sys
from pathlib import Path

import modellib
from PIL import Image

FORMATS = {".jpg", ".jpeg", ".png", ".webp"}
METADATA_KEYS = {"exif", "xmp", "XML:com.adobe.xmp", "photoshop", "comment"}


def errors(root: Path) -> list[str]:
    found = []
    for path in sorted(root.glob("models/*/photos/**/*")):
        if not path.is_file() or path.name == ".gitkeep":
            continue
        name = path.relative_to(root)
        if path.suffix.lower() not in FORMATS:
            found.append(f"{name}: format not allowed, use JPEG, PNG or WebP")
            continue
        with Image.open(path) as image:
            image.load()
            tags = (METADATA_KEYS & set(image.info)) | ({"exif"} if len(image.getexif()) else set())
            if image.format == "PNG" and image.text:
                tags.add("text")
        if tags:
            found.append(f"{name}: metadata {', '.join(sorted(tags))}")
    return found


def main() -> int:
    found = errors(modellib.ROOT)
    print("\n".join(found) or "photos OK")
    return int(bool(found))


if __name__ == "__main__":
    sys.exit(main())
