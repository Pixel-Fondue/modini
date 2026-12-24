"""Editor settings of the pyMop kit, used by the shared modini_editor windows."""
from dataclasses import dataclass

from modini_editor.config import EditorKit

from .preferences import Paths


@dataclass(frozen=True)
class PresetFiles(object):
    """Names of the files pyMop stores next to the code of a preset."""
    INFO = "info.json"
    NOTES_KEY = "notes"
    APPLY_ACCEPTED = "yes"


@dataclass(frozen=True)
class Tags(object):
    """Tags and channels the editor reads and writes on a pyMop item."""
    NOTES = "DESC"
    CODE_CHANNEL = "code"


KIT = EditorKit(
    name="PyMOp",
    server_name="PythonMeshOpEditor",
    item_type="modini.pyMeshOp",
    lpk_kit="pythonMeshOp",
    kit_dir=Paths.KIT,
    library_dir_name="presets",
    library_label="Preset",
    help_file=Paths.HELP,
    icons_dir=Paths.ICONS,
    kit_icon="pyMop_13.png",
    color_prefix="pyMop",
    pref_prefix="pyMop",
)
