# python
"""Editor windows shared by every modini script kit (pyMop, pyExpress, ...).

A kit only has to describe itself with a ``config.EditorKit`` and subclass ``EditorWindow`` to say
how its code is read from and written to the item being edited.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple
from zipfile import ZipFile, ZIP_DEFLATED
import os

try:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QTextOption, QTextCursor, QKeySequence, QIcon, QAction
    from PySide6.QtWidgets import (
        QMainWindow, QPlainTextEdit, QWidget, QVBoxLayout, QSizePolicy, QTabWidget, QPushButton,
        QInputDialog, QMenuBar, QMenu
    )
except ImportError:
    from PySide2.QtCore import Qt
    from PySide2.QtGui import QTextOption, QTextCursor, QKeySequence, QIcon
    from PySide2.QtWidgets import (
        QMainWindow, QPlainTextEdit, QWidget, QVBoxLayout, QSizePolicy, QTabWidget, QPushButton,
        QInputDialog, QMenuBar, QMenu, QAction
    )

from .config import (
    Window, Status, ObjectNames, Tabs, Defaults, Preferences, Icons, Package, Styles, EditorKit
)
from .editor import ScriptInputWidget, PythonHighlighter, lx


# --------------------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------------------
def set_tab_width(widget: QPlainTextEdit, width: int = Window.TAB_WIDTH) -> None:
    """Set the tab stop of a text widget (Qt 6 renamed setTabStopWidth to setTabStopDistance)."""
    if hasattr(widget, "setTabStopDistance"):
        widget.setTabStopDistance(width)
    else:
        widget.setTabStopWidth(width)


def make_action(text: str, parent: QWidget, icon: QIcon = None, checkable: bool = False,
                checked: bool = False) -> QAction:
    """Create a menu action."""
    action = QAction(text, parent)
    if icon is not None:
        action.setIcon(icon)
    action.setCheckable(checkable)
    if checkable:
        action.setChecked(bool(checked))
    return action


def get_user_value(name: str, default: bool = False) -> bool:
    """Read a boolean Modo user value, returning ``default`` if it is not defined."""
    try:
        value = lx.eval(f"user.value name:{name} value:?")
    except Exception:
        return default
    return bool(value) if isinstance(value, (bool, int)) else default


def set_user_value(name: str, value: bool) -> None:
    """Store a boolean Modo user value, ignoring user values the kit does not define."""
    try:
        lx.command("user.value", name=name, value=value)
    except Exception:
        pass


def scroll_to_top(edit: QPlainTextEdit) -> None:
    """Make sure the text widget is scrolled to its first line."""
    edit.moveCursor(QTextCursor.End)
    cursor = QTextCursor(edit.document().findBlockByLineNumber(0))
    edit.setTextCursor(cursor)
    edit.moveCursor(QTextCursor.Start)


def read_help(kit: EditorKit) -> str:
    """Read the syntax help of a kit."""
    if kit.help_file.is_file():
        return kit.help_file.read_text()
    return Defaults.HELP_MISSING.format(kit.help_file)


# --------------------------------------------------------------------------------------------------
# Window lookup
# --------------------------------------------------------------------------------------------------
def find_main_window(app) -> Optional[QMainWindow]:
    """Loop over all Qt windows and pick Modo's main window.

    Args:
        app (QApplication): The Qt application.

    Returns:
        top (QMainWindow): Modo's core window.
    """
    for top in app.topLevelWidgets():
        # Double check to make sure there is no parent.
        if top.parentWidget() is None:
            if Window.MAIN_WINDOW_TITLE in top.windowTitle().lower():
                return top


def editor_window_title(kit: EditorKit, name: str) -> str:
    """The window title of the editor of the item with the given name."""
    return f"{kit.editor_title}: {name}"


def get_editor_window(app, kit: EditorKit, name: str, ident: str = None,
                      main_window: QWidget = None, doc: bool = False):
    """Get an open editor window (or its code editor widget) of an item.

    Args:
        app (QApplication): The Qt application.
        kit (EditorKit): The kit the editor belongs to.
        name (str): Name of the item the editor belongs to.
        ident (str): The ident of the item, used to find the window when given.
        main_window (QWidget): The main window that the editors are parented to.
        doc (bool): If true, gets the code editor widget instead of the window.
    """
    editor = main_window.findChild(QMainWindow, ident) if (ident and main_window) else None
    if editor is None:
        title = editor_window_title(kit, name)
        for top in app.topLevelWidgets():
            if top.windowTitle() == title:
                editor = top
                break
    if editor is None:
        return None
    if doc:
        return editor.findChild(QPlainTextEdit, ObjectNames.CODE)
    return editor


def set_editor_error(app, kit: EditorKit, name: str, line) -> None:
    """Highlight the error line in the open editor of the given item.

    Args:
        app (QApplication): The Qt application.
        kit (EditorKit): The kit the editor belongs to.
        name (str): Name of the item the editor belongs to.
        line (int): Line number to set the error on.
    """
    editor = get_editor_window(app, kit, name, doc=True)
    if editor is not None:
        editor.error_line = int(line or 0)
        editor.highlightErrorLine()


def close_editor_windows(app, kit: EditorKit, name: str = None) -> None:
    """Close the open editors of a kit, or only the editor of one item if a name is given."""
    for top in app.topLevelWidgets():
        title = top.windowTitle()
        if name is not None:
            matches = title == editor_window_title(kit, name)
        else:
            matches = title.startswith(kit.editor_title)
        if matches:
            top.close()


# --------------------------------------------------------------------------------------------------
# Packages
# --------------------------------------------------------------------------------------------------
@dataclass
class PackageFile(object):
    """A file that is written into an exported package.

    Attributes:
        archive_name (str): Path of the file inside the package, relative to the entry folder.
        source (Path): File on disk to copy into the package.
        content (str): Text to write into the package if there is no source file.
    """
    archive_name: str
    source: Optional[Path] = None
    content: Optional[str] = None


def build_package_index(kit: EditorKit, folder: str, files: List[PackageFile]) -> str:
    """Generate the body of an index.xml for packaging files.

    Args:
        kit (EditorKit): The kit the package is for.
        folder (str): Name of the library entry the files are installed under.
        files (list[PackageFile]): The files in the package.

    Returns:
        xml (str): The generated index.xml template.
    """
    xml = '<?xml version="1.0" encoding="utf-8"?>'
    xml += f'\n<package version="{Package.INDEX_VERSION}">'
    # No need to restart
    xml += f'\n  <kit name="{kit.lpk_kit}" restart="NO">'
    for file in files:
        target = f"{kit.lpk_kit}/{kit.library_dir_name}/{folder}/{file.archive_name}"
        xml += f'\n    <source target="{target}">{file.archive_name}</source>'
    xml += f'\n  </kit>\n  <message button="Help">{kit.install_message}</message>\n</package>'
    return xml


def write_package(path: str, kit: EditorKit, folder: str, files: List[PackageFile]) -> None:
    """Write an .lpk. An lpk is just a zip containing all files and an index.xml."""
    index = build_package_index(kit, folder, files)
    with ZipFile(path, mode="w", compression=ZIP_DEFLATED) as lpk:
        # The index.xml tells the lpk how to unpack.
        lpk.writestr(Package.INDEX_FILE, index)
        for file in files:
            if file.source is not None:
                lpk.write(file.source, file.archive_name)
            else:
                lpk.writestr(file.archive_name, file.content or "")


# --------------------------------------------------------------------------------------------------
# Windows
# --------------------------------------------------------------------------------------------------
class HelpWindow(QMainWindow):
    """The help window that will open when the user selects Help>Syntax in the editor menubar."""

    def __init__(self, kit: EditorKit, parent: QWidget = None):
        """Initialization of the Help UI.

        Args:
            kit (EditorKit): The kit to show the help of.
            parent (QWidget): The widget to parent the window to.
        """
        super(HelpWindow, self).__init__(parent)
        self.kit = kit
        self.help_text = read_help(kit)

        editor_base = QWidget()
        self.setWindowTitle(kit.help_title)
        if Window.STAY_ON_TOP:
            self.setWindowFlags(self.windowFlags() | Qt.Tool)
        self.setCentralWidget(editor_base)
        editor_layout = QVBoxLayout()
        editor_layout.setContentsMargins(*Window.HELP_MARGINS)
        editor_layout.setSpacing(Window.SPACING)

        self.text_edit = QPlainTextEdit()
        self.text_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        set_tab_width(self.text_edit)
        self.text_edit.setUndoRedoEnabled(True)
        self.text_edit.setFocusPolicy(Qt.StrongFocus)
        self.text_edit.setFocus(Qt.OtherFocusReason)
        self.text_edit.setWordWrapMode(QTextOption.NoWrap)
        self.text_edit.setStyleSheet(Styles.SYNTAX_EDITOR)
        self.text_edit.setReadOnly(True)
        self.text_document = self.text_edit.document()
        self.text_document.setPlainText(self.help_text)
        self.highlighter_input = PythonHighlighter(
            self.text_document, parent=self.text_edit, color_prefix=kit.color_prefix)

        editor_layout.addWidget(self.text_edit)
        editor_base.setLayout(editor_layout)
        scroll_to_top(self.text_edit)

        self.move(Window.POS_X, Window.POS_Y)
        self.resize(Window.WIDTH, Window.HEIGHT)
        self.show()


class EditorWindow(QMainWindow):
    """The main window of a script editor.

    Subclasses set their own attributes (the item being edited) and then call ``build()``. They
    implement ``load_item_state`` and ``write_item`` and may override the other hooks.
    """

    def __init__(self, kit: EditorKit, item_name: str, parent: QWidget = None, ident: str = None):
        """Initialization of the main editor window.

        Args:
            kit (EditorKit): The kit the editor is for.
            item_name (str): The name of the item whose script we are editing.
            parent (QWidget): The parent window to make sure the window stays up front.
            ident (str): The identity to give the window.
        """
        super(EditorWindow, self).__init__(parent)
        self.kit = kit
        self.item_name = item_name
        # If we are passing in an ident, tag the window.
        if ident:
            self.setObjectName(ident)
        self.setWindowTitle(editor_window_title(kit, item_name))
        self.window().setAttribute(Qt.WA_DeleteOnClose, True)
        if Window.STAY_ON_TOP:
            self.setWindowFlags(self.windowFlags() | Qt.Tool)

        self.current_status = None
        self.init_text = Defaults.INIT_TEXT
        self.code = self.init_text
        self.error_line = 0
        # The text that was last saved onto the item (None if nothing was ever saved), used to
        # color the editor outline.
        self.saved_text = None

        self.tabs = None
        self.code_edit = None
        self.syntax_edit = None
        self.menu_bar = None
        self.action_line_wrap = None
        self.action_whitespace = None
        self.action_use_tabs = None

    # ----------------------------------------------------------------------------------------------
    # Hooks for the kits
    # ----------------------------------------------------------------------------------------------
    def load_item_state(self) -> Tuple[str, int]:
        """Get the saved code and the error line of the item.

        Returns:
            (tuple[str, int]): The code (empty if there is none) and the error line.
        """
        raise NotImplementedError

    def write_item(self, code: str) -> None:
        """Write the code (and anything else the kit stores) onto the item."""
        raise NotImplementedError

    def extra_tabs(self) -> List[Tuple[QWidget, str]]:
        """Tabs a kit wants between the code and the syntax tab as (widget, title) pairs."""
        return []

    def package_extra_files(self) -> List[PackageFile]:
        """Extra files a kit wants in exported code packages."""
        return []

    def save_library_extras(self, directory: Path, name: str) -> None:
        """Extra files a kit wants saved next to the code of a library entry."""

    def load_library_code(self, path: Path) -> None:
        """Load the code of a library entry into the editor."""
        self.code_document.setPlainText(path.read_text())

    # ----------------------------------------------------------------------------------------------
    # Building
    # ----------------------------------------------------------------------------------------------
    def build(self) -> None:
        """Build and show the window."""
        code, error_line = self.load_item_state()
        self.error_line = int(error_line or 0)
        # If we got code from the item, show it and mark the editor as saved.
        if code:
            self.code = code
            self.init_text = code
            self.saved_text = code

        editor_base = QWidget()
        self.setCentralWidget(editor_base)
        editor_layout = QVBoxLayout()
        editor_layout.setContentsMargins(*Window.EDITOR_MARGINS)
        editor_layout.setSpacing(Window.SPACING)
        editor_base.setLayout(editor_layout)

        self.tabs = QTabWidget()
        editor_layout.addWidget(self.tabs)

        self.build_editors()
        self.tabs.addTab(self.code_edit, Tabs.CODE)
        for widget, title in self.extra_tabs():
            self.tabs.addTab(widget, title)
        self.tabs.addTab(self.syntax_edit, Tabs.SYNTAX)

        scroll_to_top(self.code_edit)
        self.syntax_edit.moveCursor(QTextCursor.Start)

        # Add save button to bottom
        self.save_button = QPushButton(Defaults.SAVE_BUTTON)
        self.save_button.setMinimumHeight(Window.SAVE_BUTTON_HEIGHT)
        editor_layout.addWidget(self.save_button)
        self.save_button.clicked.connect(lambda x=None: self.save_code())

        self.build_menu()
        self.set_status(Status.SAVED if self.saved_text is not None else Status.LOAD)

        self.move(Window.POS_X, Window.POS_Y)
        self.resize(Window.WIDTH, Window.HEIGHT)
        self.show()

    def make_text_edit(self, name: str, read_only: bool = False,
                       style: str = Styles.STATUS_BORDERS) -> QPlainTextEdit:
        """Create a plain text widget set up the same way as every editor tab."""
        edit = QPlainTextEdit()
        edit.setObjectName(name)
        edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        set_tab_width(edit)
        edit.setUndoRedoEnabled(True)
        edit.setFocusPolicy(Qt.StrongFocus)
        edit.setFocus(Qt.OtherFocusReason)
        edit.setWordWrapMode(QTextOption.NoWrap)
        edit.setStyleSheet(style)
        edit.setReadOnly(read_only)
        return edit

    def make_readonly_edit(self, name: str, text: str) -> Tuple[QPlainTextEdit, PythonHighlighter]:
        """Create a read only, syntax highlighted text widget."""
        edit = self.make_text_edit(name, read_only=True, style=Styles.SYNTAX_EDITOR)
        edit.document().setPlainText(text)
        highlighter = PythonHighlighter(
            edit.document(), parent=edit, color_prefix=self.kit.color_prefix)
        return edit, highlighter

    def get_help_text(self) -> str:
        """The text shown in the syntax tab."""
        return read_help(self.kit)

    def build_editors(self) -> None:
        """Build the code and syntax widgets."""
        self.code_edit = ScriptInputWidget(
            self, parent=self, tabs=False, pref_prefix=self.kit.pref_prefix)
        self.code_edit.setObjectName(ObjectNames.CODE)
        set_tab_width(self.code_edit)
        self.code_edit.setUndoRedoEnabled(True)
        self.code_edit.setFocusPolicy(Qt.StrongFocus)
        self.code_edit.setFocus(Qt.OtherFocusReason)
        self.code_edit.setWordWrapMode(QTextOption.NoWrap)
        self.code_edit.setStyleSheet(Styles.STATUS_BORDERS)
        self.code_document = self.code_edit.document()
        self.code_document.setPlainText(self.code)
        self.code_edit.error_line = self.error_line
        self.highlighter_input = PythonHighlighter(
            self.code_document, parent=self.code_edit, color_prefix=self.kit.color_prefix)
        self.code_edit.highlightErrorLine()

        self.syntax_edit, self.highlighter_syntax = self.make_readonly_edit(
            ObjectNames.SYNTAX, self.get_help_text())

    def icon(self, name: str) -> QIcon:
        """Get an icon from the kit's icon folder."""
        return QIcon((self.kit.icons_dir / name).as_posix())

    def get_library(self) -> List[Path]:
        """Get all the entries (folders) in the kit's preset/example folder."""
        library = self.kit.library_dir
        if not library.is_dir():
            return []
        return sorted(p for p in library.iterdir() if p.is_dir())

    def build_menu(self) -> None:
        """Build the menu, including a dynamic menu of all the presets/examples in the library."""
        kit = self.kit
        label = kit.library_label
        self.menu_bar = QMenuBar()
        self.menu_bar.setContentsMargins(0, 0, 0, 0)

        # File
        self.menu_file = QMenu("&File")
        action_save = make_action("Apply Code", self.menu_bar, icon=self.icon(Icons.SAVE))
        action_save.setShortcut(QKeySequence(Defaults.SAVE_SHORTCUT))
        self.menu_file_export = QMenu("&Export Package")
        action_pack_code = make_action("Export Code Package", self.menu_bar)
        action_pack_scene = make_action("Export Scene Package", self.menu_bar)
        action_pack_library = make_action(f"Export {label} Package", self.menu_bar)
        for action in (action_pack_code, action_pack_scene, action_pack_library):
            self.menu_file_export.addAction(action)
        self.menu_file_save = QMenu(f"&Save {label}")
        action_save_code = make_action(f"Save Code as {label}", self.menu_bar)
        action_save_scene = make_action(f"Save Scene as {label}", self.menu_bar)
        for action in (action_save_code, action_save_scene):
            self.menu_file_save.addAction(action)
        action_clear = make_action("Clear Editor", self.menu_bar)

        self.menu_file.addAction(action_save)
        self.menu_file.addMenu(self.menu_file_export)
        self.menu_file.addMenu(self.menu_file_save)
        self.menu_file.addAction(action_clear)

        # Edit
        line_wrap = get_user_value(kit.pref(Preferences.WRAP))
        whitespace = get_user_value(kit.pref(Preferences.WHITESPACE))
        use_tabs = get_user_value(kit.pref(Preferences.TABS))

        self.menu_edit = QMenu("&Edit")
        self.action_line_wrap = make_action("Line Wrap", self.menu_bar, checkable=True,
                                            checked=line_wrap)
        self.action_whitespace = make_action("Show Whitespace", self.menu_bar, checkable=True,
                                             checked=whitespace)
        self.action_use_tabs = make_action("Use Tabs", self.menu_bar, checkable=True,
                                           checked=use_tabs)
        action_to_tabs = make_action("Convert to Tabs", self.menu_bar)
        action_to_spaces = make_action("Convert to Spaces", self.menu_bar)
        action_chan_update = make_action("Update User Channels", self.menu_bar)
        for action in (self.action_line_wrap, self.action_whitespace, self.action_use_tabs,
                       action_to_tabs, action_to_spaces, action_chan_update):
            self.menu_edit.addAction(action)

        # Library (Presets/Examples)
        self.menu_library = self.build_library_menu()

        # Help
        self.menu_help = QMenu("&Help")
        action_syntax = make_action("Syntax", self.menu_bar, icon=self.icon(Icons.PYTHON))
        self.menu_help.addAction(action_syntax)

        for menu in (self.menu_file, self.menu_edit, self.menu_library, self.menu_help):
            self.menu_bar.addMenu(menu)

        # Connect menu actions
        self.code_edit.textChanged.connect(lambda: self.changed_text())
        action_clear.triggered.connect(lambda: self.clear_text())
        action_save.triggered.connect(lambda: self.save_code())
        self.action_line_wrap.triggered.connect(lambda: self.set_line_wrap())
        self.action_whitespace.triggered.connect(lambda: self.show_tabs_spaces())
        self.action_use_tabs.toggled.connect(lambda check: self.code_edit.set_tabs(check))
        action_to_tabs.triggered.connect(lambda: self.code_edit.convert_tabs(to_spaces=False))
        action_to_spaces.triggered.connect(lambda: self.code_edit.convert_tabs(to_spaces=True))
        action_chan_update.triggered.connect(lambda: self.update_channels())
        action_syntax.triggered.connect(lambda: self.show_syntax_window())
        action_save_code.triggered.connect(lambda: self.save_library_entry("code"))
        action_save_scene.triggered.connect(lambda: self.save_library_entry("scene"))
        action_pack_code.triggered.connect(lambda: self.export_package("code"))
        action_pack_scene.triggered.connect(lambda: self.export_package("scene"))
        action_pack_library.triggered.connect(lambda: self.export_package("library"))

        # Apply the stored user preferences
        if use_tabs:
            self.code_edit.set_tabs(True)
        if whitespace:
            self.show_tabs_spaces()
        if line_wrap:
            self.set_line_wrap()

        self.setMenuBar(self.menu_bar)
        # Since mac is goofy with menu bars we want to make sure that the menu is on the window and
        # not at the top of the monitor.
        self.menu_bar.setNativeMenuBar(Window.NATIVE_MENU_BAR)

    def build_library_menu(self) -> QMenu:
        """Build the menu listing every preset/example of the kit."""
        menu = QMenu(f"&{self.kit.library_menu}")
        kit_icon = self.icon(self.kit.kit_icon)
        modo_icon = self.icon(Icons.MODO)

        for entry in self.get_library():
            entry_menu = QMenu(f"&{entry.name}")
            for entry_file in sorted(entry.iterdir()):
                suffix = entry_file.suffix.lower()
                # If file is a .py or .txt then treat it as code.
                if suffix in Package.CODE_FILE_TYPES:
                    action = make_action(f"Replace Code: {entry_file.name}", self.menu_bar,
                                         icon=kit_icon)
                    action.triggered.connect(
                        lambda checked=False, path=entry_file: self.load_library_entry(path, "code")
                    )
                    entry_menu.addAction(action)
                # If file is an lxo, allow it to be opened.
                elif suffix == Package.SCENE_SUFFIX:
                    action = make_action(f"Open Scene: {entry_file.name}", self.menu_bar,
                                         icon=modo_icon)
                    action.triggered.connect(
                        lambda checked=False, path=entry_file: self.load_library_entry(path, "scene")
                    )
                    entry_menu.addAction(action)
                # If file is a png, assume it's the icon.
                elif suffix == Package.ICON_FILE_TYPE:
                    entry_menu.setIcon(QIcon(entry_file.as_posix()))
            menu.addMenu(entry_menu)
        return menu

    # ----------------------------------------------------------------------------------------------
    # Editor behavior
    # ----------------------------------------------------------------------------------------------
    def set_status(self, status: str) -> None:
        """Sets the status color around the editor input.

        Args:
            status (str): The status to set the color to (see config.Status).
        """
        if status != self.current_status:
            self.code_edit.setProperty(Status.PROPERTY, status)
            # Update is necessary to re-polish the stylesheet.
            self.code_edit.setStyle(self.code_edit.style())
        self.current_status = status

    def changed_text(self) -> None:
        """Update the outline of the editor to show if it was edited since the last save."""
        text = self.code_document.toPlainText()
        if self.saved_text is not None:
            self.set_status(Status.SAVED if text == self.saved_text else Status.MODIFIED)
        else:
            self.set_status(Status.LOAD if text == self.init_text else Status.MODIFIED)
        self.update()

    def clear_text(self) -> None:
        """Clear the text out of the code document."""
        self.code_document.setPlainText("")

    def show_syntax_window(self) -> None:
        """Open the Help window."""
        HelpWindow(self.kit, parent=self)

    def set_line_wrap(self) -> None:
        """Toggle word wrap on the code editor."""
        checked = self.action_line_wrap.isChecked()
        self.code_edit.setWordWrapMode(QTextOption.WordWrap if checked else QTextOption.NoWrap)
        set_user_value(self.kit.pref(Preferences.WRAP), checked)

    def show_tabs_spaces(self) -> None:
        """Toggle the visibility of tabs and spaces."""
        option = self.code_document.defaultTextOption()
        checked = self.action_whitespace.isChecked()
        if checked:
            # Add tabs flag to existing flags
            option.setFlags(option.flags() | QTextOption.ShowTabsAndSpaces)
        else:
            # remove tabs flag from existing flags using & ~
            option.setFlags(option.flags() & ~QTextOption.ShowTabsAndSpaces)
        self.code_document.setDefaultTextOption(option)
        set_user_value(self.kit.pref(Preferences.WHITESPACE), checked)

    def update_channels(self) -> None:
        """Force an update to all items of the kit."""
        import modo
        modo.Scene().EvalModInvalidate(self.kit.item_type)

    def save_code(self) -> None:
        """Write the code onto the item and mark the editor as saved."""
        code = self.code_document.toPlainText()
        self.write_item(code)
        self.saved_text = code
        self.set_status(Status.SAVED)

    # ----------------------------------------------------------------------------------------------
    # Presets/Examples
    # ----------------------------------------------------------------------------------------------
    def save_library_entry(self, save_type: str = "code") -> None:
        """Save the code (and optionally the scene) to the kit's preset/example folder.

        Args:
            save_type (str): The type of save to do (code, scene).
        """
        label = self.kit.library_label
        name, ok_to_save = QInputDialog.getText(self, f"Save {label}", f"{label} Name:")
        if not (ok_to_save and name):
            return

        directory = self.kit.library_dir / name
        directory.mkdir(parents=True, exist_ok=True)

        # Code is saved for all entries
        code_file = directory / f"{name}{Package.CODE_SUFFIX}"
        code_file.write_text(self.code_document.toPlainText())
        self.save_library_extras(directory, name)

        if save_type == "scene":
            scene_file = directory / f"{name}{Package.SCENE_SUFFIX}"
            lx.command("scene.saveAs", filename=scene_file.as_posix(),
                       format=Package.SCENE_FORMAT, export=False)

    def load_library_entry(self, path: Path, load_type: str = "code") -> None:
        """Load a preset/example into the current editor or scene.

        Args:
            path (Path): The file of the preset/example to load.
            load_type (str): The type of load to do (code, scene).
        """
        if load_type == "scene":
            lx.command("scene.open", filename=str(path), mode="normal")
        elif path.is_file():
            self.load_library_code(path)

    # ----------------------------------------------------------------------------------------------
    # Packages
    # ----------------------------------------------------------------------------------------------
    def ask_package_path(self) -> Optional[str]:
        """Ask the user where to save the package."""
        import modo.dialogs
        return modo.dialogs.customFile(
            "fileSave", f"Export {self.kit.name} Package", Package.FILTER_NAMES,
            Package.FILTER_LABELS, ext=Package.EXTENSIONS)

    def export_package(self, export_type: str = "code") -> None:
        """Export code, a scene or a library entry as an .lpk file.

        Args:
            export_type (str): The type of export to do (code, scene, library).
        """
        if export_type == "library":
            self.export_library_package()
        else:
            self.export_code_package(export_type)

    def export_library_package(self) -> None:
        """Export an existing preset/example folder."""
        label = self.kit.library_label
        names = [entry.name for entry in self.get_library()]
        selected, ok_to_save = QInputDialog.getItem(
            self, f"Export {label}", f"Select {label}", names, editable=False)
        if not ok_to_save:
            return
        lpk_path = self.ask_package_path()
        if not lpk_path:
            return

        directory = self.kit.library_dir / selected
        files = [PackageFile(archive_name=f.relative_to(directory).as_posix(), source=f)
                 for f in sorted(directory.glob("**/*")) if f.is_file()]
        write_package(lpk_path, self.kit, selected, files)

    def export_code_package(self, export_type: str = "code") -> None:
        """Export the code (and optionally the scene) of the editor."""
        lpk_path = self.ask_package_path()
        if not lpk_path:
            return

        lpk_file = Path(lpk_path)
        name = lpk_file.stem
        files = [PackageFile(archive_name=f"{name}{Package.CODE_SUFFIX}",
                             content=self.code_document.toPlainText())]
        files.extend(self.package_extra_files())

        scene_file = None
        if export_type == "scene":
            # Save the scene into a temp location next to the package
            scene_file = lpk_file.with_suffix(Package.SCENE_SUFFIX)
            lx.command("scene.saveAs", filename=str(scene_file), format=Package.SCENE_FORMAT,
                       export=False)
            files.append(PackageFile(archive_name=scene_file.name, source=scene_file))

        try:
            write_package(lpk_path, self.kit, name, files)
        finally:
            # Delete the temp scene file
            if scene_file is not None and scene_file.exists():
                os.remove(scene_file)
