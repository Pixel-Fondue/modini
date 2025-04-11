from dataclasses import dataclass
from typing import List, Tuple
from pathlib import Path

import toml

SKIP_TYPES = ('.pyc', 'DS_Store')
CORE_FILES = ["index.xml", "index.cfg", "license"]


def get_version(pyproject: Path) -> str:
    """Gets the version from the pyproject file.

    Args:
        pyproject: The path to the pyproject.toml file.

    Returns:
        The version of the package.
    """
    project = toml.loads(pyproject.read_text())
    return project.get("tool", {}).get("poetry", {}).get("version", "0.0.0")


@dataclass
class ModiniKit(object):
    """Kit data for the packaging system."""
    name: str
    source: Path
    build: Path
    preset: Path
    preset_build: Path
    index: Path
    configs: Path
    version: str
    safe_files: List


@dataclass(frozen=True)
class Paths(object):
    """Paths for the project."""
    root_path = Path(__file__).parent.parent.absolute()
    pyproject = root_path / "pyproject.toml"
    nodes_path = root_path / "pyNodes"
    license_path = root_path / "LICENSE"
    build = root_path / "build"
    build_dir = build / "pyMop"
    preset_build_dir = build / "pyMop_presets"


KITS = [
    ModiniKit(
        name="pythonMeshOp",
        source=Paths.nodes_path / "pyMop",
        build=Paths.build / "pyMop",
        preset=Paths.nodes_path / "pyMop_presets",
        preset_build=Paths.build / "pyMop_presets",
        index=Paths.nodes_path / "pyMop" / "index.cfg",
        configs=Paths.nodes_path / "pyMop" / "configs",
        version=get_version(Paths.pyproject),
        safe_files=["help.py", "pymop_extra.py"]
    ),
]
