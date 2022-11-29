from dataclasses import dataclass
from typing import List, Tuple
from pathlib import Path

SKIP_TYPES = ('.pyc', 'DS_Store')
CORE_FILES = ["index.xml", "index.cfg", "license"]


def get_version(version_file: Path):
    return version_file.read_text().strip().split(" = ")[-1][1:-1]


@dataclass
class ModiniKit(object):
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
    # \modini\
    root_path = Path(__file__).parent.parent.absolute()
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
        version=get_version(Paths.nodes_path / "pyMop" / "libs" / "pymop" / "__init__.py"),
        safe_files=["help.py", "pymop_extra.py"]
    ),
]
