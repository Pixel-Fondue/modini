# python
from typing import Tuple, Union
import re

import lx

try:
    from PySide6.QtWidgets import QApplication, QMainWindow, QWidget
except ImportError:
    from PySide2.QtWidgets import QApplication, QMainWindow, QWidget

from modini_editor import gui

from . import utils
from .config import KIT, Tags, Patterns, Commands

QT_APP = QApplication.instance()  # type: QApplication


class PyExpressEditorGUI(gui.EditorWindow):
    """The main window of the PyExpress editor. """

    def __init__(self, item, parent: QWidget = None):
        """ Initialization of the Main editor window.

        Args:
            item (modo.Item): The item whose script we are editing.
            parent (QWidget): The parent window to make sure the window stays up front.
        """
        super(PyExpressEditorGUI, self).__init__(KIT, item.name, parent)
        self.item = item
        self.raw_item = utils.raw_item(item)

        # Make sure the tags exist on the item
        utils.ensure_tag(self.raw_item, Tags.ERROR, 0)
        utils.ensure_tag(self.raw_item, Tags.CODE, "")

        self.build()

    def load_item_state(self) -> Tuple[str, int]:
        """Get the code and the error line out of the tags of the item."""
        code = utils.get_tag(self.raw_item, Tags.CODE)
        error_line = utils.get_tag(self.raw_item, Tags.ERROR)
        return code, int(error_line) if error_line else 0

    @staticmethod
    def find_channels(code: str, pattern: str) -> str:
        """Find the channel names declared in the code, as a comma separated string."""
        match = re.search(pattern, code, re.M)
        if match:
            return match.group(2).replace('"', "").replace(" ", "")
        return ""

    def write_item(self, code: str) -> None:
        """Apply the code and the channels it declares onto the item."""
        outputs = self.find_channels(code, Patterns.OUTPUTS)
        inputs = self.find_channels(code, Patterns.INPUTS)
        lx.eval(f"{KIT.server_name}.{Commands.SET_CODE} {self.item.id} {{{code}}} "
                f"{{{outputs}}} {{{inputs}}}")


def get_main_window() -> Union[QMainWindow, None]:
    """Get Modo's main window to parent the editors to."""
    return gui.find_main_window(QT_APP)


def set_editor_error(item_name: str, line) -> None:
    """Highlight the error line in the open editor window for the given item."""
    gui.set_editor_error(QT_APP, KIT, item_name, line)


def close_editor_window(item_name: str) -> None:
    """Close the open editor window for the given item so a fresh one can be created."""
    gui.close_editor_windows(QT_APP, KIT, item_name)
