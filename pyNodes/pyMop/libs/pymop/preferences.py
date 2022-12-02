# Item names.
import sys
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
class Styles(object):
    """Stylesheets for the script editor"""
    CODE_EDITOR = ("""
QAbstractScrollArea::corner{{
    background-color: #434343;
}}
QPlainTextEdit{{
    background-color: {};
    font: {}pt;
    font-family: {}, {}, monospace;
    color:{};
}}
QScrollBar{{
    image: None;
    border: 0px solid black;
    border-radius: 5px;
    background-color: #434343;
}}
QScrollBar::handle{{
    image: None;
    border: 0px solid black;
    border-radius: 5px;
}}
QScrollBar:horizontal{{
    border: 1px solid rgba(0, 0, 0, 0);
    height: 8px;
}}
QScrollBar:vertical{{
    border: 1px solid rgba(0, 0, 0, 0);
    width: 8px;
}}
QScrollBar::handle:horizontal{{
    margin-left: 0px;
    margin-right: 0px;
}}
QScrollBar::handle:vertical{{
    margin-top: 0px;
    margin-bottom: 0px;
}}
""")

    PYMOP_WINDOW = """
QPlainTextEdit[code='modified']{
    border: 1px solid rgb(253,94,65);
}
QPlainTextEdit[code='saved']{
    border: 1px solid rgb(0,255,127);
}
QPlainTextEdit[code='load']{
    border: 1px solid rgb(0,127,255);
}
"""

    SYNTAX_EDITOR = """
QPlainTextEdit{
    background-color:  # 293134;
    font: 9pt;
    font-family: Consolas, Arial, monospace;
    color: rgb(200, 200, 200);
}
"""


@dataclass(frozen=True)
class Types(object):
    """ Different Modo user channel types that could be added to pymop """
    double = ["float", "distance", "percent", "angle", "light", "time", "speed", "force", "mass",
              "acceleration", "fpixel", "focallength", "color1"]
    integer = ["integer", "pixel", "boolean", "axis"]
    string = ["string"]


# Dictionary used to add autocompletion in the pymop editor
SWAP_DICT = {"point_obj": "lxu.object.Point.", "poly_obj": "lxu.object.Polygon.",
             "map_obj": "lxu.object.MeshMap.", "mesh_obj": "lxu.object.Mesh.",
             "point_visitor_obj": "pymop.visitors.PyMopPointVisitor.",
             "poly_visitor_obj": "pymop.visitors.PyMopPolyVisitor.",
             "edge_visitor_obj": "pymop.visitors.PyMopEdgeVisitor.",
             "map_visitor_obj": "pymop.visitors.PyMopMapVisitor.",
             "visitor_obj": "pymop.visitors.PyMopVisitor.",
             "storage_obj": "lx.object.storage.", "Vector3": "modo.mathutils.Vector3.",
             "Matrix3": "modo.mathutils.Matrix3.", "Matrix4": "modo.mathutils.Matrix4.",
             "scene": "lxu.object.Scene.", "mop_matrix": "lx.object.Matrix.",
             "mop_item": "lxu.object.Item.", "utils": "pymop.utils.",
             "MESH_SRV": "lx.service.Log.", "SCENE_SRV": "lxu.service.Scene.",
             "LOG_SRV": "lxu.object.Log.", "log": "pymop.log.ModiniLog.log.",
             "get_vector_chan": "pymop_operator.PyMeshOperation.user_vector_channels.",
             }

# How you handle getting the builtins has changed in python3
if sys.version_info.major == 2:
    SWAP_DICT.update({
        "mesh_list": "__builtin__.list.", "curve_list": "__builtin__.list.",
        "particle_list": "__builtin__.list.", "user_channels": "__builtin__.dict.",
        "falloff_list": "__builtin__.list.", "sel_mode": "__builtin__.int.",
    })
else:
    SWAP_DICT.update({
        "mesh_list": "builtins.list.", "curve_list": "builtins.list.",
        "particle_list": "builtins.list.", "user_channels": "builtins.dict.",
        "falloff_list": "builtins.list.", "sel_mode": "builtins.int.",
    })