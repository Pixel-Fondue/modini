"""Shared constants and dataclasses for the modini script editors (pyMop, pyExpress, ...)."""
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Window(object):
    """Geometry and layout values shared by every editor window."""
    POS_X = 500
    POS_Y = 200
    WIDTH = 500
    HEIGHT = 500
    EDITOR_MARGINS = (2, 0, 2, 2)
    HELP_MARGINS = (4, 4, 4, 4)
    SPACING = 2
    TAB_WIDTH = 28
    SAVE_BUTTON_HEIGHT = 22
    MAIN_WINDOW_TITLE = "- modo"
    # Only needed on mac, keeps the window above Modo's main window.
    STAY_ON_TOP = sys.platform == "darwin"
    NATIVE_MENU_BAR = sys.platform != "darwin"


@dataclass(frozen=True)
class Status(object):
    """Status values used to color the border of the code editor."""
    PROPERTY = "code"
    MODIFIED = "modified"
    SAVED = "saved"
    LOAD = "load"


@dataclass(frozen=True)
class ObjectNames(object):
    """Qt object names used to find the editor widgets again."""
    CODE = "code_editor"
    NOTES = "note_editor"
    INFO = "info_editor"
    SYNTAX = "syntax_editor"


@dataclass(frozen=True)
class Tabs(object):
    """Titles of the editor tabs."""
    CODE = "Python Code"
    NOTES = "Notes"
    INFO = "Operator Info"
    SYNTAX = "Syntax Help"


@dataclass(frozen=True)
class Defaults(object):
    """Default editor content."""
    INIT_TEXT = "# python\n"
    HELP_MISSING = "Help file not found: {}"
    SAVE_BUTTON = "Save Code"
    SAVE_SHORTCUT = "Ctrl+S"


@dataclass(frozen=True)
class Preferences(object):
    """Names of the user values the editors store their settings in (prefixed per kit)."""
    WRAP = "wrap"
    WHITESPACE = "show_whitespace"
    TABS = "tabs"


@dataclass(frozen=True)
class Icons(object):
    """Icon file names every kit ships in its icon folder."""
    MODO = "MODO_16.png"
    PYTHON = "Python_Icon.png"
    SAVE = "pyMop_Save.png"


@dataclass(frozen=True)
class Package(object):
    """Values used when exporting .lpk packages."""
    EXTENSIONS = ("lpk", "zip")
    FILTER_NAMES = ("Package", "Zip")
    FILTER_LABELS = ("Package File", "Zip File")
    INDEX_FILE = "index.xml"
    INDEX_VERSION = "1000"
    CODE_SUFFIX = ".py"
    SCENE_SUFFIX = ".lxo"
    CODE_FILE_TYPES = (".py", ".txt")
    ICON_FILE_TYPE = ".png"
    SCENE_FORMAT = "$LXOB"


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

    STATUS_BORDERS = """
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
    background-color: #293134;
    font: 9pt;
    font-family: Consolas, Arial, monospace;
    color: rgb(200, 200, 200);
}
"""


@dataclass(frozen=True)
class EditorKit(object):
    """Everything that differs between the kits that use the shared editor window.

    Attributes:
        name (str): Display name of the kit, used in window titles. ("PyMOp")
        server_name (str): Name of the command server the kit registers.
        item_type (str): Modo item type that is invalidated when the channels need an update.
        lpk_kit (str): Name of the kit inside exported packages.
        kit_dir (Path): Root folder of the kit.
        library_dir_name (str): Folder in the kit holding saved code (presets/examples).
        library_label (str): Singular label of the library entries. ("Preset")
        help_file (Path): Syntax help file shown in the help window.
        icons_dir (Path): Folder holding the kit icons.
        kit_icon (str): File name of the kit's menu icon.
        color_prefix (str): User value prefix the syntax highlight colors are stored under.
        pref_prefix (str): User value prefix the editor preferences are stored under.
    """
    name: str
    server_name: str
    item_type: str
    lpk_kit: str
    kit_dir: Path
    library_dir_name: str
    library_label: str
    help_file: Path
    icons_dir: Path
    kit_icon: str
    color_prefix: str
    pref_prefix: str

    @property
    def editor_title(self) -> str:
        return f"{self.name} Editor"

    @property
    def help_title(self) -> str:
        return f"{self.name} Help"

    @property
    def library_dir(self) -> Path:
        return self.kit_dir / self.library_dir_name

    @property
    def library_menu(self) -> str:
        return f"{self.library_label}s"

    @property
    def install_message(self) -> str:
        return f"Package will be available after you re-open the {self.name} Editor."

    def pref(self, name: str) -> str:
        """The full user value name of an editor preference."""
        return f"{self.pref_prefix}.{name}"


# Dictionary used to add autocompletion in the editor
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
