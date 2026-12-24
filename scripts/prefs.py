from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Tuple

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
class ModiniKit:
    """Kit data for the packaging system."""
    name: str
    source: Path
    build: Path
    preset: Path
    preset_build: Path
    index: Path
    configs: Path
    version: str
    # Files shared from outside the kit source: (file to copy, destination relative to the kit).
    shared: List[Tuple[Path, Path]] = field(default_factory=list)


@dataclass(frozen=True)
class Paths:
    """Paths for the project."""
    root_path = Path(__file__).parent.parent.absolute()
    pyproject = root_path / "pyproject.toml"
    nodes_path = root_path / "py_nodes"
    editor_source = root_path / "py_editor"
    license_path = root_path / "LICENSE"
    build = root_path / "build"
    # Installation paths
    install_path = {
        "win32": Path("~/AppData/Roaming/Luxology/Kits").expanduser(),
        "darwin": Path("~/Library/Application Support/Luxology/Kits").expanduser(),
    }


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
        shared=[
            (Paths.editor_source / "editor.py", Path("libs", "pymop", "editor.py")),
            (Paths.editor_source / "editor_styles.py", Path("libs", "pymop", "editor_styles.py")),
        ],
    ),
    ModiniKit(
        name="PythonChannelMod",
        source=Paths.nodes_path / "py_express",
        build=Paths.build / "py_express",
        preset=Paths.nodes_path / "py_express" / "presets",
        preset_build=Paths.build / "py_express_presets",
        index=Paths.nodes_path / "py_express" / "index.cfg",
        configs=Paths.nodes_path / "py_express" / "configs",
        version=get_version(Paths.pyproject),
        shared=[
            (Paths.editor_source / "editor.py", Path("lxserv", "editor.py")),
            (Paths.editor_source / "editor_styles.py", Path("lxserv", "editor_styles.py")),
        ],
    ),
]
