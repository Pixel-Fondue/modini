#!/usr/bin/env python
from pathlib import Path
from typing import List, Tuple
import json

import lx
from lxu.object import Item

try:
    from PySide6.QtWidgets import QApplication, QMainWindow, QWidget
except ImportError:
    from PySide2.QtWidgets import QApplication, QMainWindow, QWidget

from modini_editor import gui as editor_gui
from modini_editor.config import ObjectNames, Tabs
from modini_editor.gui import EditorWindow, PackageFile

from . import utils
from .config import KIT, PresetFiles, Tags

# Store the PySide application for later
utils.QT_APP = QApplication.instance()  # type: QApplication


class PyMopEditorGUI(EditorWindow):
    """ The main window of the PyMop editor. """

    def __init__(self, mop_item: Item, parent: QWidget = None, ident: str = None):
        """ Initialization of the Main editor window.

        Args:
            mop_item (lxu.object.Item): The item whose script we are editing.
            parent (QWidget): The parent window to make sure the window stays up front.
            ident (str): The identity to give the object.
        """
        super(PyMopEditorGUI, self).__init__(KIT, mop_item.UniqueName(), parent, ident)
        self.mop_item: Item = mop_item
        self.note_edit = None
        self.info_edit = None

        # Check to see if the tags exist on the node
        utils.check_tags(self.mop_item)
        # The notes are stored in the DESC tag
        self.info = utils.get_tag(self.mop_item, Tags.NOTES)

        self.build()

    def load_item_state(self) -> Tuple[str, int]:
        """Get the code from the code channel and the error line from the ERRORS dict."""
        code = utils.get_channel(self.mop_item, Tags.CODE_CHANNEL)
        error_line = utils.ERRORS.get(self.mop_item.Ident(), 0)
        return code, error_line

    def write_item(self, code: str) -> None:
        """Store the code onto the code channel and the notes into the description tag."""
        utils.set_channel(self.mop_item, Tags.CODE_CHANNEL, code)
        utils.set_tag(self.mop_item, Tags.NOTES, self.note_document.toPlainText())

    def extra_tabs(self) -> List[Tuple[QWidget, str]]:
        """Build the notes and operator info tabs."""
        # Build Notes
        self.note_edit = self.make_text_edit(ObjectNames.NOTES)
        self.note_document = self.note_edit.document()
        self.note_document.setPlainText(self.info)

        # Build Info Tab
        self.info_edit, self.highlighter_info = self.make_readonly_edit(
            ObjectNames.INFO, utils.get_info(self.mop_item))
        self.info_document = self.info_edit.document()

        return [(self.note_edit, Tabs.NOTES), (self.info_edit, Tabs.INFO)]

    def package_extra_files(self) -> List[PackageFile]:
        """The operator info is packaged next to the code."""
        return [PackageFile(archive_name=PresetFiles.INFO,
                            content=utils.get_info(self.mop_item))]

    def save_library_extras(self, directory: Path, name: str) -> None:
        """Save the operator info next to the code of a preset."""
        (directory / PresetFiles.INFO).write_text(utils.get_info(self.mop_item))

    def load_library_code(self, path: Path) -> None:
        """Load a preset into your current editor and apply the operator info it ships with.

        Args:
            path (Path): The code file of the preset to load.
        """
        try:
            info_file = path.parent / PresetFiles.INFO
            # Set the data into the editor
            self.code_document.setPlainText(path.read_text())
            # read in json data
            if info_file.exists():
                info_data = info_file.read_text()
                info_dict = json.loads(info_data)
                save = utils.apply_preset(self.mop_item, info_dict)
                if save == PresetFiles.APPLY_ACCEPTED:
                    # Load Json into operator info
                    self.info_document.setPlainText(info_data)
                    # Load in the notes if they exist
                    if info_dict.get(PresetFiles.NOTES_KEY):
                        self.note_document.setPlainText(info_dict.get(PresetFiles.NOTES_KEY))
                    # Save the code if the user selects yes
                    self.save_code()

            # Update ui to save text and update the channels
            self.update_channels()
        except Exception as e:
            lx.out(e.__traceback__.tb_lineno)
            lx.out(e)


def get_main_window() -> QMainWindow:
    """Get Modo's main window to parent the editors to.

    Notes:
        We should only need to do this once since the main window will never change. In this case we
        can store Modo's main window and then call it later.

    Returns:
        top (QMainWindow): MODO's core window
    """
    # If we already have the main window, just return it.
    if not utils.MODO_MAIN:
        utils.MODO_MAIN = editor_gui.find_main_window(utils.QT_APP)
    return utils.MODO_MAIN


def get_editor_window(name: str, ident: str = None, doc: bool = False) -> PyMopEditorGUI:
    """Method to get the editor window by name.

    Args:
        name (str): The name of the window to get.
        ident (str): The ident of the item the editor belongs to.
        doc (bool): If true, gets the documents

    Returns:
        (PyMopEditorGUI): The Editor window.
    """
    return editor_gui.get_editor_window(utils.QT_APP, KIT, name, ident, utils.MODO_MAIN, doc)


def set_editor_error(name: str, line: int) -> None:
    """Method to set the line error of the given editor.

    Args:
        name (str): Name of the editor to set.
        line (int): Line number to set error on.
    """
    editor_gui.set_editor_error(utils.QT_APP, KIT, name, line)


def close_all_windows() -> None:
    """Close every open pyMop editor."""
    editor_gui.close_editor_windows(utils.QT_APP, KIT)
