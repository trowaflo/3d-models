"""Write the gallery of the root README from the model folders. `--check` fails if it is stale."""

import sys
from pathlib import Path

import modellib

START = "<!-- gallery:start -->"
END = "<!-- gallery:end -->"


def entry(folder: Path, root: Path) -> str:
    """Title and first paragraph of the model README, plus its first photo."""
    blocks = [b.strip() for b in (folder / "README.md").read_text(encoding="utf-8").split("\n\n")]
    title = blocks[0].lstrip("# ")
    summary = next((b for b in blocks[1:] if b and b[0] not in "#>!|-"), "")
    rel = folder.relative_to(root).as_posix()
    photos = sorted(p for p in (folder / "photos").glob("*") if p.name != ".gitkeep")
    photo = f"\n\n![{title}]({rel}/photos/{photos[0].name})" if photos else ""
    return f"### [{title}]({rel}/)\n\n{summary}{photo}"


def run(root: Path, check: bool) -> int:
    readme = root / "README.md"
    text = readme.read_text(encoding="utf-8")
    before, rest = text.split(START, 1)
    _, after = rest.split(END, 1)
    body = "\n\n".join(entry(folder, root) for folder in modellib.model_dirs(root))
    expected = f"{before}{START}\n\n{body}\n\n{END}{after}"
    if expected == text:
        return 0
    if check:
        print("README.md gallery is stale: run `uv run python scripts/gallery.py`")
        return 1
    readme.write_text(expected, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(run(modellib.ROOT, check="--check" in sys.argv[1:]))
