# Item names.
from dataclasses import dataclass
from pathlib import Path

SERVER_NAME = "modini.pyMeshOp"
LOG_NAME = "pymop"


@dataclass(frozen=True)
class Paths(object):
    """Kit related static paths."""
    KIT = Path(__file__).parent.parent.parent.resolve()
    HELP = KIT / "help" / "help.py"
    PRESETS = KIT / "presets"
    ICONS = KIT / "Icons"


@dataclass(frozen=True)
class Schematic(object):
    """Schematic graph names."""
    MESH_GRAPH = "pyMOpMeshes"
    MESH_NAME = "Mesh Inputs"
    CURV_GRAPH = "pyMOpCurves"
    CURV_NAME = "Curve Inputs"
    PTCL_GRAPH = "pyMOpParticles"
    PTCL_NAME = "Particle Inputs"
    FALL_GRAPH = "pyMOpFalloffs"
    FALL_NAME = "Falloff Inputs"


@dataclass(frozen=True)
class Channels(object):
    # Channel names.
    VALUE_NAME = "myStringValue"
    sATTR_CODE = "pythonCode"
    iATTR_EXEC = "pythonExecute"

    # Channel data
    iIO_BYTE_READ = 1024


@dataclass(frozen=True)
class Types(object):
    """ Different Modo user channel types that could be added to pymop """
    double = ["float", "distance", "percent", "angle", "light", "time", "speed", "force", "mass",
              "acceleration", "fpixel", "focallength", "color1"]
    integer = ["integer", "pixel", "boolean", "axis"]
    string = ["string"]
