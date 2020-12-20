# Item names.
import sys

SERVER_NAME = "modini.pyMeshOp"
LOG_NAME = "pymop"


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


class Channels(object):
    # Channel names.
    VALUE_NAME = "myStringValue"
    sATTR_CODE = "pythonCode"
    iATTR_EXEC = "pythonExecute"

    # Channel data
    iIO_BYTE_READ = 1024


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


class Types(object):
    """ Different Modo user channel types that could be added to pymop """
    double = ["float", "distance", "percent", "angle", "light", "time", "speed", "force", "mass",
              "acceleration", "fpixel", "focallength", "color1"]
    integer = ["integer", "pixel", "boolean", "axis"]
    string = ["string"]


# Dictionary used to add autocompletion in the pymop editor
SWAP_DICT = {"point_obj": "lxu.object.Point.", "poly_obj": "lxu.object.Polygon.",
             "map_obj": "lxu.object.MeshMap.", "mesh_obj": "lxu.object.Mesh.",
             "point_visitor_obj": "pymop_operator.point_visitor_obj.",
             "poly_visitor_obj": "pymop_operator.poly_visitor_obj.",
             "map_visitor_obj": "pymop_operator.map_visitor_obj.",
             "visitor_obj": "pymop_operator.visitor_obj.",

             "storage_obj": "lx.object.storage.", "Vector3": "modo.mathutils.Vector3.",
             "Matrix3": "modo.mathutils.Matrix3.", "Matrix4": "modo.mathutils.Matrix4.",
             "scene": "lxu.object.Scene.", "mop_matrix": "lx.object.Matrix.",
             "mop_item": "lxu.object.Item.",
             "utils": "pymop.utils.", "MESH_SRV": "lxu.service.Mesh.",
             "SCENE_SRV": "lxu.service.Scene.",
             "log": "pymop.log.ModiniLog.log.",
             "log_parent": "pymop.log.ModiniLog.log_parent.",
             "log_last": "pymop.log.ModiniLog.log_last."}

if sys.version_info.major == 2:
    SWAP_DICT.update({
        "mesh_list": "__builtin__.list.", "curve_list": "__builtin__.list.",
        "particle_list": "__builtin__.list.", "user_channels": "__builtin__.dict.",
        "falloff_list": "__builtin__.list.",
    })
else:
    SWAP_DICT.update({
        "mesh_list": "builtins.list.", "curve_list": "builtins.list.",
        "particle_list": "builtins.list.", "user_channels": "builtins.dict.",
        "falloff_list": "builtins.list.",
    })