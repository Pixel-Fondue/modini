from dataclasses import dataclass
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
    return project.get("project", {}).get("version", "0.0.0")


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


@dataclass(frozen=True)
class Paths(object):
    """Paths for the project."""
    root_path = Path(__file__).parent.parent.absolute()
    pyproject = root_path / "pyproject.toml"
    nodes_path = root_path / "py_nodes"
    license_path = root_path / "LICENSE"
    build = root_path / "build"


KITS = [
    ModiniKit(
        name="pythonMeshOp",
        source=Paths.nodes_path / "py_mop",
        build=Paths.build / "py_mop",
        preset=Paths.nodes_path / "py_mop_presets",
        preset_build=Paths.build / "py_mop_presets",
        index=Paths.nodes_path / "py_mop" / "index.cfg",
        configs=Paths.nodes_path / "py_mop" / "configs",
        version=get_version(Paths.pyproject),
    ),
]
