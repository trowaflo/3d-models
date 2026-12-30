"""Discovery and loading of `models/*/model.py`, shared by the scripts and the tests."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent


def model_dirs(root: Path = ROOT) -> list[Path]:
    return sorted(p.parent for p in (root / "models").glob("*/model.py"))


def load(model_dir: Path) -> ModuleType:
    name = "model_" + model_dir.name.replace("-", "_")
    spec = importlib.util.spec_from_file_location(name, model_dir / "model.py")
    module = importlib.util.module_from_spec(spec)
    # dataclass() looks its module up in sys.modules.
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module
