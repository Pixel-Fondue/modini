# Item names.
SERVER_NAME = "modini.pyMeshOp"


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
    CODE_EDITOR = (
        "QPlainTextEdit{{ background-color: {}; "
        "font: {}pt; " 
        "font-family: {}, {}, monospace;"
        "color:{}}}"
    )

    PYMOP_WINDOW = (
        "QPlainTextEdit[code='modified']{"
        "    border: 1px solid rgb(253,94,65);}"
        "QPlainTextEdit[code='saved']{"
        "    border: 1px solid rgb(0,255,127);}"
        "QPlainTextEdit[code='load']{"
        "    border: 1px solid rgb(0,127,255);}"
    )

    SYNTAX_EDITOR = (
        "QPlainTextEdit{background-color:  # 293134; "
        "font: 9pt; "
        "font-family: Consolas, Arial, monospace; "
        "color: rgb(200, 200, 200);}"
    )


class Types(object):
    """ Different Modo user channel types that could be added to pymop """
    double = ["float", "distance", "percent", "angle", "light", "time", "speed", "force", "mass",
              "acceleration", "fpixel", "focallength", "color1"]
    integer = ["integer", "pixel", "boolean", "axis"]
    string = ["string"]
