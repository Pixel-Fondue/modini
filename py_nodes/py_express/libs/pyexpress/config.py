"""Editor settings of the pyExpress kit, used by the shared modini_editor windows."""
from dataclasses import dataclass
from pathlib import Path

from modini_editor.config import EditorKit

# libs/pyexpress/config.py -> py_express
KIT_FOLDER = Path(__file__).resolve().parent.parent.parent


@dataclass(frozen=True)
class Tags(object):
    """Tags stored on a pyExpress item."""
    CODE = "DESC"
    ERROR = "ERRO"
    OUTPUTS = "UOUT"
    INPUTS = "UINP"


@dataclass(frozen=True)
class Patterns(object):
    """Patterns used to find the channel declarations in the code."""
    OUTPUTS = r"^(.*?)tagOutputs\((.*)\)"
    INPUTS = r"^(.*?)tagInputs\((.*)\)"


@dataclass(frozen=True)
class Commands(object):
    """Commands of the editor command server."""
    SET_CODE = "SetCode"
    SET_LINE = "SetLine"
    RESET_COLOR = "ResetColor"


KIT = EditorKit(
    name="PyExpress",
    server_name="PythonChannelModEditor",
    item_type="modini.pyExpress",
    lpk_kit="PythonChannelMod",
    kit_dir=KIT_FOLDER,
    library_dir_name="examples",
    library_label="Example",
    help_file=KIT_FOLDER / "help" / "help.txt",
    icons_dir=KIT_FOLDER / "icons",
    kit_icon="pyExp_13.png",
    color_prefix="pyExp",
    pref_prefix="pyExp",
)
