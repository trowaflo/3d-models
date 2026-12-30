"""Refuse images that carry metadata (GPS, camera, XMP), cannot be inspected or are too big for a README."""

import sys
from pathlib import Path

import modellib
from PIL import Image

FORMATS = {".jpg", ".jpeg", ".png", ".webp"}
OTHER_IMAGES = {".heic", ".heif", ".gif", ".tif", ".tiff", ".bmp", ".avif", ".dng", ".svg"}
SKIPPED = {".git", ".venv", "dist", ".superpowers"}
MAX_SIDE = 800  # pixels
MAX_BYTES = 200_000
METADATA_KEYS = {"exif", "xmp", "XML:com.adobe.xmp", "photoshop", "comment"}


def errors(root: Path) -> list[str]:
    found = []
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root)
        if not path.is_file() or path.name == ".gitkeep" or name.parts[0] in SKIPPED:
            continue
        # Anything in a photos folder must be a photo; elsewhere only images are inspected.
        if path.suffix.lower() not in FORMATS | OTHER_IMAGES and "photos" not in name.parts:
            continue
        if path.suffix.lower() not in FORMATS:
            found.append(f"{name}: format not allowed, use JPEG, PNG or WebP")
            continue
        with Image.open(path) as image:
            image.load()
            tags = (METADATA_KEYS & set(image.info)) | ({"exif"} if len(image.getexif()) else set())
            if image.format == "PNG" and image.text:
                tags.add("text")
            side = max(image.size)
        if side > MAX_SIDE or path.stat().st_size > MAX_BYTES:
            found.append(f"{name}: too big, at most {MAX_SIDE} px and {MAX_BYTES // 1000} kB")
        if tags:
            found.append(f"{name}: metadata {', '.join(sorted(tags))}")
    return found


def main() -> int:
    found = errors(modellib.ROOT)
    print("\n".join(found) or "photos OK")
    return int(bool(found))


if __name__ == "__main__":
    sys.exit(main())
