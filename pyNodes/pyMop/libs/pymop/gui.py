#!/usr/bin/env python
from typing import List, Tuple
from zipfile import ZipFile, ZIP_DEFLATED
from pathlib import Path
import json
import sys
import os

import lx
import lxu
import modo
from lxu.object import Item

try:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QTextOption, QTextCursor, QKeySequence, QIcon, QAction
    from PySide6.QtWidgets import (
        QApplication, QMainWindow, QPlainTextEdit, QWidget, QVBoxLayout,
        QSizePolicy, QTabWidget, QPushButton, QInputDialog, QMenuBar,
        QMenu
    )
except ImportError:
    from PySide2.QtCore import Qt
    from PySide2.QtGui import QTextOption, QTextCursor, QKeySequence, QIcon
    from PySide2.QtWidgets import (
        QApplication, QMainWindow, QPlainTextEdit, QWidget, QVBoxLayout,
        QSizePolicy, QTabWidget, QPushButton, QInputDialog, QMenuBar,
        QMenu, QAction
    )

from . import utils
from .preferences import Styles, Paths
from .editor import ScriptInputWidget, PythonHighlighter

PLATFORM = sys.platform
SERVER_NAME = "PythonMeshOpEditor"

# Store the PySide application for later
utils.QT_APP = QApplication.instance()  # type: QApplication


class PyMopHelpGUI(QMainWindow):
    """The help window that will open when the user selects Help>Syntax in the editor menubar."""

    def __init__(self, parent: QWidget = None):
        """Initialization of the Help UI.

        Args:
            parent (QWidget): The widget to parent the window to.
        """
        super(PyMopHelpGUI, self).__init__(parent)
        self.help_text = ""

        editor_base = QWidget()
        self.setWindowTitle("PyMOp Help")
        if sys.platform == "darwin":
            # Make the window stay on top (only needed on mac)
            self.setWindowFlags(self.windowFlags() | Qt.Tool)
        self.setCentralWidget(editor_base)
        editor_layout = QVBoxLayout()
        editor_layout.setContentsMargins(4, 4, 4, 4)
        editor_layout.setSpacing(2)

        # Make input widget and set focus
        self.text_edit = QPlainTextEdit()
        self.text_edit.setSizePolicy(QSizePolicy.Expanding,
                                     QSizePolicy.Expanding)
        if hasattr(self.text_edit, 'setTabStopDistance'):
            # Set tab stop distance for PySide6
            self.text_edit.setTabStopDistance(28)
        else:
            # Set tab stop width for PySide2
            self.text_edit.setTabStopWidth(28)
        self.text_edit.setUndoRedoEnabled(True)
        self.text_edit.setFocusPolicy(Qt.StrongFocus)
        self.text_edit.setFocus(Qt.OtherFocusReason)
        self.text_edit.setWordWrapMode(QTextOption.NoWrap)  # WordWrap
        self.text_document = self.text_edit.document()
        self.text_edit.setStyleSheet(Styles.SYNTAX_EDITOR)
        self.text_edit.setReadOnly(True)

        self.get_help()
        self.text_document.setPlainText(self.help_text)

        self.highlighter_input = PythonHighlighter(self.text_document, parent=self.text_edit)

        editor_layout.addWidget(self.text_edit)
        editor_base.setLayout(editor_layout)

        # Move to top
        self.text_edit.moveCursor(QTextCursor.End)
        cursor = QTextCursor(self.text_edit.document().findBlockByLineNumber(0))
        self.text_edit.setTextCursor(cursor)
        self.text_edit.moveCursor(QTextCursor.Start)

        self.move(500, 200)
        self.resize(500, 500)

        self.show()

    def get_help(self) -> None:
        """Method to get and read the help file."""
        self.help_text = Paths.HELP.read_text()


class PyMopEditorGUI(QMainWindow):
    """ The main window of the PyMop editor. """

    def __init__(self, mop_item: Item, parent: QWidget = None, ident: str = None):
        """ Initialization of the Main editor window.

        Args:
            mop_item (lxu.object.Item): The item whose script we are editing.
            parent (QWidget): The parent window to make sure the window stays up front.
            ident (str): The identity to give the object.
        """
        super(PyMopEditorGUI, self).__init__(parent)
        self.parent = parent
        # If we are passing in an ident, Tag the window.
        if ident:
            self.setObjectName(ident)
        # Setup window info
        self.setWindowTitle(f"PyMOp Editor: {mop_item.UniqueName()}")
        self.window().setAttribute(Qt.WA_DeleteOnClose, True)
        if sys.platform == "darwin":
            # Make the window stay on top (only needed on mac)
            self.setWindowFlags(self.windowFlags() | Qt.Tool)

        # Initialize self attributes
        self.current_status = None
        self.preset_list = None
        self.menu_bar = None
        self.menu_file = None
        self.menu_edit = None
        self.menu_preset = None
        self.menu_help = None
        self.menu_file_export = None
        self.menu_file_save = None
        self.action_line_wrap = None
        self.action_whitespace = None
        self.action_use_tabs = None
        self.init_text = """# python\n"""
        self.code: str = self.init_text
        self.mop_item: Item = mop_item

        # Check to see if the tags exist on the node
        utils.check_tags(self.mop_item)

        # Get the command from the DESC tag
        self.info = utils.get_tag(self.mop_item, "DESC")
        cmd = utils.get_channel(self.mop_item, "code")
        # Get the line from the ERRORS dict.
        error_line = utils.ERRORS.get(self.mop_item.Ident(), 0)
        # Set the error line of the editor from the ERRO tag
        self.error_tag_line = int(error_line)

        # We Want to color the UI based off of the test being changed, saved or the same as.
        # This will tell us if the text is the same as when it was opened.
        self.has_init_text = False

        # If we got a command from the tag, lets set the text to the code and set the outline or the
        # editor to be saved.
        if cmd:
            self.code = cmd
            self.init_text = cmd
            self.has_init_text = False
        else:
            self.has_init_text = True

        editor_base = QWidget()
        self.setCentralWidget(editor_base)
        editor_layout = QVBoxLayout()
        editor_layout.setContentsMargins(2, 0, 2, 2)
        editor_layout.setSpacing(2)
        editor_base.setLayout(editor_layout)

        # Setup Tab widget
        self.tabs = QTabWidget()
        editor_layout.addWidget(self.tabs)

        # Build editor and syntax tabs
        self.build_editors()

        # Assign the code editor a tab
        self.tabs.addTab(self.code_edit, "Python Code")
        self.tabs.addTab(self.note_edit, "Notes")
        self.tabs.addTab(self.info_edit, "Operator Info")
        self.tabs.addTab(self.syntax_edit, "Syntax Help")

        # Widget for user input
        self.input_widget = QWidget()

        # Make sure scrolling is not at the bottom
        self.code_edit.moveCursor(QTextCursor.End)
        cursor = QTextCursor(self.code_edit.document().findBlockByLineNumber(0))
        self.code_edit.setTextCursor(cursor)
        self.code_edit.moveCursor(QTextCursor.Start)

        self.syntax_edit.moveCursor(QTextCursor.Start)

        # Add save button to bottom
        self.save_button = QPushButton("Save Code")
        self.save_button.setMinimumHeight(22)
        editor_layout.addWidget(self.save_button)
        self.save_button.clicked.connect(lambda x=None: self.save_code())

        # Generate the Menu
        self.build_menu()

        # Position window
        self.move(500, 200)
        self.resize(500, 500)

        # Display the window
        self.show()

    def get_presets(self) -> None:
        """ Method the get a list of all presets in the preset folder."""
        self.preset_list = [p for p in Paths.PRESETS.iterdir() if p.is_dir()]

    @staticmethod
    def _print(test_edit):
        """ Method to print the code from the QPlainTextEdit widget.

        Args:
            test_edit (QPlainTextEdit): The widget to dump text from.
        """
        print(repr(test_edit.toPlainText()))

    def set_status(self, status: str) -> None:
        """Method to sets the status color around the editor input.

        Args:
            status (str): The status to set the color to.
        """
        if status == "modified" and self.current_status != "modified":
            self.code_edit.setProperty("code", "modified")
        elif status == "saved" and self.current_status != "saved":
            self.code_edit.setProperty("code", "saved")
        elif status == "load" and self.current_status != "load":
            self.code_edit.setProperty("code", "load")

        # Update is necessary
        if status != self.current_status:
            self.code_edit.setStyle(self.code_edit.style())

        self.current_status = status

    def clearText(self) -> None:
        """Method to clear the text out of the TextDocument."""
        self.code_document.setPlainText("")

    def show_syntax_window(self) -> None:
        """Method to open the Help window."""
        PyMopHelpGUI(parent=self)

    def changed_text(self) -> None:
        """Method to update the outline of the TextDocument to show if the document has been
           edited since the last save.
        """
        if self.has_init_text:
            if self.code_document.toPlainText() == self.init_text:
                self.set_status("load")
            else:
                self.set_status("modified")
        else:
            self.set_status("saved")
            self.has_init_text = True
        self.update()

    def set_line_wrap(self) -> None:
        """Method to toggle Word wrap on the TextDocument."""
        checked = self.action_line_wrap.isChecked()
        if checked:
            self.code_edit.setWordWrapMode(QTextOption.WordWrap)
        else:
            self.code_edit.setWordWrapMode(QTextOption.NoWrap)
        # Update the line wrap preference
        lx.command("user.value", name="pyMop.wrap", value=checked)

    def show_tabs_spaces(self) -> None:
        """Method to toggle the visibility of tabs and spaces."""
        # Get the current document options
        option = self.code_document.defaultTextOption()
        checked = self.action_whitespace.isChecked()
        if checked:
            # Add tabs flag to existing flags
            option.setFlags(option.flags() | QTextOption.ShowTabsAndSpaces)
            self.code_document.setDefaultTextOption(option)
        else:
            # remove tabs flag from existing flags using & ~
            option.setFlags(option.flags() & ~QTextOption.ShowTabsAndSpaces)
            self.code_document.setDefaultTextOption(option)
        # Update the whitespace preference
        lx.command("user.value", name="pyMop.show_whitespace", value=checked)

    @staticmethod
    def update_py_mop() -> None:
        """Method to force an update to all pyMop items."""
        scene = modo.Scene()
        # scene.EvalModReset('modini.pyMeshOp')
        scene.EvalModInvalidate("modini.pyMeshOp")

    @staticmethod
    def make_index(files: List[Tuple[Path, str, str]], message: str) -> str:
        """ Method to generate the body of an index.xml for packaging preset files.

        Args:
            files (list[tuple[Path]]): List of files in the folder.
            message (str): The message to display to the user after installing the lpk.

        Returns:
            xml (str): the generated index.xml template.
        """
        # Header
        xml = '<?xml version="1.0" encoding="utf-8"?>'
        # Modo 10+
        xml += '\n<package version="1000">'
        # No need to restart
        xml += '\n  <kit name="pythonMeshOp" restart="NO">'
        # For each file add target
        for file_path, file_source, file_rel in files:
            xml += f'\n    <source target="pythonMeshOp/presets/{file_source}">{file_rel}</source>'
        xml += f'\n  </kit>\n  <message button="Help">{message}</message>\n</package>'
        # Return Text
        return xml

    def export_package(self, export_type="code") -> None:
        """ Method to export a preset as an .lxp file.

        Args:
            export_type (str): The type of export to do (code, preset).
        """
        if export_type == "preset":
            # Export an existing preset directory.
            presets = [p.name for p in Paths.PRESETS.iterdir()]
            # Ask the user where the preset files are
            sel_preset, ok_to_save = QInputDialog.getItem(
                self.input_widget, "Export Preset", "Select Preset", presets, editable=False
            )
            if ok_to_save:
                # If the user has selected a preset, ask where to save the .lpk file.
                lpk_path = modo.dialogs.customFile(
                    "fileSave", "Export PyMop Package", ("Package", "Zip"),
                    ("Package File", "Zip File"), ext=("lpk", "zip"))
                if lpk_path:
                    # If the user has chosen an export path, lets generate the lpk
                    preset_files = []
                    pre_directory = Paths.PRESETS / sel_preset

                    # Get All Files/Folders in preset
                    for pre_file in pre_directory.glob("**/*"):
                        preset_files.append(
                            (
                                pre_file,
                                pre_file.relative_to(pre_directory.parent).as_posix(),
                                pre_file.relative_to(pre_directory).as_posix()
                            )
                        )

                    # Generate Index Data
                    install_msg = "Package will be available after you re-open the pyMop Editor."
                    index_data = self.make_index(preset_files, install_msg)

                    # Since an lpk file is just a zip file containing all files and an index.xml
                    # file. We will write our files directly to a zip file.
                    with ZipFile(lpk_path, mode="w", compression=ZIP_DEFLATED) as lpk:
                        # Write out the index.xml file so that the lpk knows how to unpack
                        lpk.writestr("index.xml", index_data)
                        # Iterate over each file that was in the preset directory and write it into
                        # the zip file.
                        for pre_file_source, pre_file_full, pre_file_rel in preset_files:
                            lpk.write(pre_file_source, pre_file_rel)
        else:
            # If the user has selected a preset, ask where to save the .lpk file.
            lpk_path = modo.dialogs.customFile(
                "fileSave", "Export PyMop Package", ("Package", "Zip"),
                ("Package File", "Zip File"), ext=("lpk", "zip"))
            if lpk_path:
                lpk_file = Path(lpk_path)
                lpk_scene = lpk_file.parent / lpk_file.with_suffix('.lxo').name
                lpk_code = lpk_file.with_suffix('.py').name
                lpk_files = [
                    (None, Path(lpk_file.stem, "index.xml").as_posix(), "index.xml"),
                    (None, Path(lpk_file.stem, "info.json").as_posix(), "info.json"),
                    (None, Path(lpk_file.stem, lpk_code), lpk_code)
                ]
                lpk_msg = "Package will be available after you re-open the pyMop Editor."

                if export_type == "scene":
                    # Save Scene into temp location
                    lx.command(
                        "scene.saveAs", filename=str(lpk_scene), format="$LXOB", export=False
                    )
                    lpk_files.append(
                        (
                            lpk_scene,
                            lpk_scene.relative_to(lpk_file.parent.parent).as_posix(),
                            lpk_scene.relative_to(lpk_file.parent).as_posix()
                        )
                    )

                # Generate Index Data
                index_data = self.make_index(lpk_files, lpk_msg)

                # Since an lpk file is just a zip file containing all files and an index.xml
                # file. We will write our files directly to a zip file.
                with ZipFile(lpk_path, mode='w', compression=ZIP_DEFLATED) as lpk:
                    # Write out the index.xml file so that the lpk knows how to unpack.
                    lpk.writestr("index.xml", index_data)
                    # Write out the code into a .py file.
                    lpk.writestr(lpk_code, self.code_document.toPlainText())
                    # Write out the operator info into a .json file.
                    lpk.writestr("info.json", utils.get_info(self.mop_item))
                    if export_type == "scene":
                        # Write out the scene file.
                        lpk.write(lpk_scene, lpk_scene.name)
                    # Delete Temp Scene File
                    os.remove(lpk_scene)

    def save_preset(self, save_type="code") -> None:
        """ Method to save a preset to your presets' directory.

        Args:
            save_type (str): The type of save to do (code, scene).
        """
        # get user input
        name, ok_to_save = QInputDialog.getText(
            self.input_widget, "Save Preset", "Preset Name:")
        # If the user has given a name to save the preset as
        if ok_to_save:
            # Get Code from document
            code = self.code_document.toPlainText()
            preset_dir = Paths.PRESETS / name
            json_file = preset_dir / "info.json"

            # Check to see if the directory exists and make it if it doesn't.
            if not preset_dir.exists():
                os.makedirs(preset_dir)

            # Save Code: Code is saved for all items
            code_file = (preset_dir / name).with_suffix('.py')
            with code_file.open('w') as preset_code:
                preset_code.write(code)

            # Save channel
            operator_info = utils.get_info(self.mop_item)
            with json_file.open('w') as preset_info:
                preset_info.write(operator_info)

            if save_type == "scene":
                # Save Scene as lxo
                scene_file = (preset_dir / name).with_suffix('.lxo').as_posix()
                lx.command("scene.saveAs", filename=scene_file, format="$LXOB", export=False)

    def load_preset(self, preset_file: Path, load_type: str = "code") -> None:
        """ Method to load a preset into your current editor or scene.

        Args:
            preset_file (Path): The name of the preset to load.
            load_type (str): The type of save to do (code, scene).
        """
        # Get file path of the preset
        try:
            info_file = preset_file.parent / "info.json"
            save = "No"
            if load_type == "code" and preset_file.exists() and preset_file.is_file():
                # Set the data into the editor
                self.code_document.setPlainText(preset_file.read_text())
                # read in json data
                if info_file.exists():
                    preset_info_data = info_file.read_text()
                    preset_info_dict = json.loads(preset_info_data)
                    save = utils.apply_preset(self.mop_item, preset_info_dict)
                    if save == "yes":
                        # Load Json into operator info
                        self.info_document.setPlainText(preset_info_data)
                        # Load in the notes if they exist
                        if preset_info_dict.get("notes"):
                            self.note_document.setPlainText(preset_info_dict.get("notes"))
                        # Save the code if the user selects yes
                        self.save_code()

                # Update ui to save text and update the channels
                self.update_py_mop()

            elif load_type == "scene":
                # Open the preset scene
                lx.command("scene.open", filename=preset_file, mode="normal")
        except Exception as e:
            lx.out(e.__traceback__.tb_lineno)
            lx.out(e)

    def save_code(self, operator=None) -> None:
        """Method to save the code and notes onto the pyMop item."""
        # Store the current python code
        utils.set_channel(self.mop_item, "code", self.code_document.toPlainText())
        # Store the current notes into the description tag.
        utils.set_tag(self.mop_item, "DESC", self.note_document.toPlainText())
        # Set the outline of the editor to show the code is saved.
        self.set_status("saved")

    def build_editors(self) -> None:
        """Method to build the editor."""
        self.code_edit = ScriptInputWidget(self, parent=self, tabs=False)
        self.code_edit.setObjectName("code_editor")
        if hasattr(self.code_edit, 'setTabStopDistance'):
            # Set tab stop distance for PySide6
            self.code_edit.setTabStopDistance(28)
        else:
            # Set tab stop width for PySide2
            self.code_edit.setTabStopWidth(28)
        self.code_edit.setUndoRedoEnabled(True)
        self.code_edit.setFocusPolicy(Qt.StrongFocus)
        self.code_edit.setFocus(Qt.OtherFocusReason)
        self.code_edit.setWordWrapMode(QTextOption.NoWrap)
        self.code_edit.setStyleSheet(Styles.PYMOP_WINDOW)
        self.code_document = self.code_edit.document()
        # Set the code into the editor
        self.code_document.setPlainText(self.code)
        self.code_edit.error_line = self.error_tag_line
        # Setup syntax highlighting.
        self.highlighter_input = PythonHighlighter(self.code_document, parent=self.code_edit)
        self.code_edit.highlightErrorLine()

        # Build Notes
        self.note_edit = QPlainTextEdit()
        self.note_edit.setObjectName("note_editor")
        if hasattr(self.note_edit, 'setTabStopDistance'):
            # Set tab stop distance for PySide6
            self.note_edit.setTabStopDistance(28)
        else:
            # Set tab stop width for PySide2
            self.note_edit.setTabStopWidth(28)
        self.note_edit.setUndoRedoEnabled(True)
        self.note_edit.setFocusPolicy(Qt.StrongFocus)
        self.note_edit.setFocus(Qt.OtherFocusReason)
        self.note_edit.setWordWrapMode(QTextOption.NoWrap)
        self.note_edit.setStyleSheet(Styles.PYMOP_WINDOW)
        self.note_document = self.note_edit.document()
        # Set the code into the editor
        self.note_document.setPlainText(self.info)

        # Build Syntax Tab
        self.syntax_edit = QPlainTextEdit()
        self.syntax_edit.setObjectName("syntax_editor")
        self.syntax_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        if hasattr(self.syntax_edit, 'setTabStopDistance'):
            # Set tab stop distance for PySide6
            self.syntax_edit.setTabStopDistance(28)
        else:
            # Set tab stop width for PySide2
            self.syntax_edit.setTabStopWidth(28)
        self.syntax_edit.setFocusPolicy(Qt.StrongFocus)
        self.syntax_edit.setFocus(Qt.OtherFocusReason)
        self.syntax_edit.setWordWrapMode(QTextOption.NoWrap)  # WordWrap
        self.syntax_document = self.syntax_edit.document()
        self.syntax_edit.setStyleSheet(Styles.SYNTAX_EDITOR)
        self.syntax_edit.setReadOnly(True)
        # Add help text
        self.syntax_document.setPlainText(utils.get_help(utils.HELP_TEXT))
        self.highlighter_syntax = PythonHighlighter(self.syntax_document, parent=self.syntax_edit)

        # build Info Tab
        self.info_edit = QPlainTextEdit()
        self.info_edit.setObjectName("info_editor")
        self.info_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        if hasattr(self.info_edit, 'setTabStopDistance'):
            # Set tab stop distance for PySide6
            self.info_edit.setTabStopDistance(28)
        else:
            # Set tab stop width for PySide2
            self.info_edit.setTabStopWidth(28)
        self.info_edit.setFocusPolicy(Qt.StrongFocus)
        self.info_edit.setFocus(Qt.OtherFocusReason)
        self.info_edit.setWordWrapMode(QTextOption.NoWrap)  # WordWrap
        self.info_document = self.info_edit.document()
        self.info_edit.setStyleSheet(Styles.SYNTAX_EDITOR)
        self.info_edit.setReadOnly(True)
        # Add help text
        self.info_document.setPlainText(utils.get_info(self.mop_item))
        self.highlighter_info = PythonHighlighter(self.info_document, parent=self.info_edit)

    def build_menu(self) -> None:
        """Method to handle the dynamic menu for all the presets in the directory."""
        self.menu_bar = QMenuBar()
        self.menu_bar.setContentsMargins(0, 0, 0, 0)
        menu_dict = {}

        # File > Apply
        self.menu_file = QMenu("File")
        action_save = QAction("Apply Code", self.menu_bar, checkable=False)

        # File > Export Package
        self.menu_file_export = QMenu("Export Package")
        action_pack_code = QAction("Export Code Package", self.menu_bar, checkable=False)
        action_pack_scene = QAction("Export Scene Package", self.menu_bar, checkable=False)
        action_pack_preset = QAction("Export Preset Package", self.menu_bar, checkable=False)
        # File > Save Preset
        self.menu_file_save = QMenu("Save Preset")
        action_export_code = QAction("Save Code as Preset", self.menu_bar, checkable=False)
        action_export_scene = QAction("Save Scene as Preset", self.menu_bar, checkable=False)
        # File > Clear
        action_clear = QAction("Clear Editor", self.menu_bar, checkable=False)

        export_list = (action_pack_code, action_pack_scene, action_pack_preset)
        save_list = (action_export_code, action_export_scene)

        # File menu Add Actions. Silly for loop to add the menu items and their sub actions.
        for menu_type, menu_item, other in (("A", action_save, ()),
                                            ("M", self.menu_file_export, export_list),
                                            ("M", self.menu_file_save, save_list),
                                            ("A", action_clear, ())):
            if menu_type == "M":
                self.menu_file.addMenu(menu_item)
                for action in other:
                    menu_item.addAction(action)
            if menu_type == "A":
                self.menu_file.addAction(menu_item)

        # Set CTRL + S to trigger the save function.
        action_save.setShortcut(QKeySequence(Qt.CTRL + Qt.Key_S))

        # Get Preference values
        line_wrap = lx.eval("user.value name:pyMop.wrap value:?")
        whitespace = lx.eval("user.value name:pyMop.show_whitespace value:?")
        use_tabs = lx.eval("user.value name:pyMop.tabs value:?")

        # Edit Menu
        self.menu_edit = QMenu("Edit")
        self.action_line_wrap = QAction("Line Wrap", self.menu_bar, checkable=True)
        self.action_line_wrap.setChecked(line_wrap)
        self.action_use_tabs = QAction("Use Tabs", self.menu_bar, checkable=True)
        self.action_use_tabs.setChecked(use_tabs)
        self.action_whitespace = QAction("Show Whitespace", self.menu_bar, checkable=True)
        self.action_whitespace.setChecked(whitespace)

        self.action_to_tabs = QAction("Convert to Tabs", self.menu_bar)
        self.action_to_spaces = QAction("Convert to Spaces", self.menu_bar)

        self.action_chan_update = QAction("Update User Channels", self.menu_bar, checkable=False)
        for action in [self.action_line_wrap, self.action_whitespace, self.action_use_tabs,
                       self.action_to_tabs, self.action_to_spaces, self.action_chan_update]:
            self.menu_edit.addAction(action)

        # Init icons for menu items
        modo_ico = QIcon((Paths.ICONS / "MODO_16.png").as_posix())
        py_mop_ico = QIcon((Paths.ICONS / "pyMop_13.png").as_posix())
        py_syntax_ico = QIcon((Paths.ICONS / "Python_Icon.png").as_posix())
        py_save_ico = QIcon((Paths.ICONS / "pyMop_Save.png").as_posix())

        # set icons
        action_save.setIcon(py_save_ico)

        # Get Presets
        self.get_presets()

        # Presets Menu
        self.menu_preset = QMenu("Presets")
        # Loop though presets and add to menu
        for preset in self.preset_list:
            # Check preset directory
            preset_files = [preset / d for d in preset.iterdir()]
            # Create Sub Menu
            preset_menu = QMenu(preset.name)
            preset_code = f"{preset.name}_Code"
            preset_scene = f"{preset.name}_Scene"

            # check for code
            for preset_file in sorted(preset_files):
                # If file is a .py or .txt then treat it as code.
                if preset_file.suffix.lower() in ('.py', '.txt'):
                    # Build code Actions
                    menu_dict[preset_code] = QAction(
                        f"Replace Code: {preset_file.name}",
                        self.menu_bar, icon=py_mop_ico,
                        checkable=False
                    )
                    menu_dict[preset_code].triggered.connect(
                        lambda x=None, path=preset_file: self.load_preset(path, 'code')
                    )
                    preset_menu.addAction(menu_dict[preset_code])
                # If file is an lxo, allow it to be opened.
                elif preset_file.suffix.lower() == '.lxo':
                    # Build scene Actions
                    menu_dict[preset_scene] = QAction(
                        f"Open Scene: {preset_file.name}",
                        self.menu_bar, icon=modo_ico,
                        checkable=False
                    )
                    menu_dict[preset_scene].triggered.connect(
                        lambda x=None, path=preset_file: self.load_preset(path, "scene")
                    )
                    preset_menu.addAction(menu_dict[preset_scene])
                # If file is a png, assume it's the icon.
                elif preset_file.suffix.lower() == '.png':
                    # Create and add the icon to the menu item
                    preset_ico = QIcon(preset_file.as_posix())
                    preset_menu.setIcon(preset_ico)
            # Add preset to the preset menu.
            self.menu_preset.addMenu(preset_menu)

        # Help menu items
        self.menu_help = QMenu("Help")
        action_syntax = QAction("Syntax", self.menu_bar, icon=py_syntax_ico, checkable=False)
        self.menu_help.addAction(action_syntax)

        # Add items to menu bar
        for menu_item in [self.menu_file, self.menu_edit, self.menu_preset, self.menu_help]:
            self.menu_bar.addMenu(menu_item)

        # set menu actions
        self.code_edit.textChanged.connect(lambda: self.changed_text())
        action_clear.triggered.connect(lambda: self.clearText())
        action_save.triggered.connect(lambda: self.save_code())
        self.action_line_wrap.triggered.connect(lambda: self.set_line_wrap())
        self.action_whitespace.triggered.connect(lambda: self.show_tabs_spaces())
        self.action_use_tabs.toggled.connect(lambda check: self.code_edit.set_tabs(check))
        self.action_to_tabs.triggered.connect(lambda: self.code_edit.convert_tabs(to_spaces=False))
        self.action_to_spaces.triggered.connect(lambda: self.code_edit.convert_tabs(to_spaces=True))
        self.action_chan_update.triggered.connect(lambda: self.update_py_mop())
        action_syntax.triggered.connect(lambda: self.show_syntax_window())

        action_export_code.triggered.connect(lambda: self.save_preset("code"))
        action_export_scene.triggered.connect(lambda: self.save_preset("scene"))
        action_pack_code.triggered.connect(lambda: self.export_package("code"))
        action_pack_scene.triggered.connect(lambda: self.export_package("scene"))
        action_pack_preset.triggered.connect(lambda: self.export_package("preset"))

        # Trigger user values
        if use_tabs:
            self.code_edit.set_tabs(True)
        if whitespace:
            self.show_tabs_spaces()
        if line_wrap:
            self.set_line_wrap()

        # Set the menubar
        self.setMenuBar(self.menu_bar)
        # Mac Specific for menu. Since mac is goofy with menu bars we want to make sure that the
        # menu is ont eh window and not at the top of the monitor. Silly mac :)
        if sys.platform == "darwin":
            self.menu_bar.setNativeMenuBar(False)
        else:
            self.menu_bar.setNativeMenuBar(True)


def get_main_window() -> QMainWindow:
    """Hacky method to loop over all QT windows and pick the main window to set as a parent.

    Notes:
        We should only need to do this once since the main window will never change. In this case we
        can store Modo's main window and then call it later.

    Returns:
        top (QMainWindow): MODO's core window
    """
    # If we already have the main window, just return it.
    if utils.MODO_MAIN:
        return utils.MODO_MAIN

    # Iterate over each top level widget and return the one that matches Modo's main window title.
    for top in utils.QT_APP.topLevelWidgets():
        # Double check to make sure there is no parent.
        if top.parentWidget() is None:
            # Get the windows title to compare against.
            if '- modo' in top.windowTitle().lower():
                # High chance this is the main Modo window so lets set the lx module and return it.
                utils.MODO_MAIN = top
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
    editor = utils.MODO_MAIN.findChild(QMainWindow, ident) if ident else None
    if editor and not doc:
        # If we just want the window that just got found.
        return editor
    if not editor:
        for top in utils.QT_APP.topLevelWidgets():
            if top.windowTitle() == "PyMOp Editor: " + name:
                if doc:
                    # If we want to find the code document, search for it.
                    child = top.findChild(QPlainTextEdit, "code_editor")
                    if child:
                        return child
                else:
                    return top


def set_editor_error(name: str, line: int) -> None:
    """Method to set the line error of the given editor.

    Args:
        name (str): Name of the editor to set.
        line (int): Line number to set error on.
    """
    editor = get_editor_window(name, doc=True)
    if editor and line:
        editor.error_line = int(line)
        editor.highlightErrorLine()


def close_all_windows() -> None:
    # Loop over all windows
    for top in utils.QT_APP.topLevelWidgets():  # type: QMainWindow
        if top.windowTitle().startswith("PyMOp Editor"):
            # Close the window
            print("closing pymop window:", top.windowTitle())
            top.close()
