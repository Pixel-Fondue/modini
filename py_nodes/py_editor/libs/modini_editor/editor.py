# python
from typing import List
import sys
import re

try:
    from PySide6.QtCore import Qt, QStringListModel, QRect, QSize, QRegularExpression as QRegExp
    from PySide6.QtGui import (
        QTextOption, QTextCursor, QKeySequence, QIcon, QColor, QPen, QAction,
        QSyntaxHighlighter, QPainter, QPalette, QTextFormat, QFont,
        QTextCharFormat, QTextDocument, QPaintEvent, QResizeEvent, QKeyEvent
    )
    from PySide6.QtWidgets import (
        QApplication, QMainWindow, QPlainTextEdit, QWidget, QVBoxLayout,
        QSizePolicy, QTabWidget, QPushButton, QInputDialog, QMenuBar,
        QMenu, QCompleter, QTextEdit
    )
except ImportError:
    from PySide2.QtCore import Qt, QRegExp, QStringListModel, QRect, QSize
    from PySide2.QtGui import (
        QTextOption, QTextCursor, QKeySequence, QIcon, QColor, QPen,
        QSyntaxHighlighter, QPainter, QPalette, QTextFormat, QFont,
        QTextCharFormat, QTextDocument, QPaintEvent, QResizeEvent, QKeyEvent
    )
    from PySide2.QtWidgets import (
        QApplication, QMainWindow, QPlainTextEdit, QWidget, QVBoxLayout,
        QSizePolicy, QTabWidget, QPushButton, QInputDialog, QMenuBar,
        QMenu, QAction, QCompleter, QTextEdit
    )

import pydoc

from .config import Styles, SWAP_DICT, Preferences

try:
    import lx
except ImportError:
    # Standalone mode (outside Modo): stub the lx calls the editor makes.
    class _LxStub(object):
        def command(self, *args, **kwargs):
            pass

        def eval(self, *args, **kwargs):
            return "0.78 0.78 0.78"

    lx = _LxStub()

ICONSIZE = 22
FN_CTRLKEYNAME = "Ctrl"
FN_SPACESINTAB = 4

EDITOR_BKGND_COLOR = QColor(41, 49, 52)
LINE_EDITOR_BKGND_COLOR = QColor(52, 63, 65)
TEXT_COLOR = QColor(200, 200, 200)
LINE_NUMBER_COLOR = QColor(100, 100, 100)
LINE_NUMBER_CURRENT_COLOR = QColor(160, 160, 160)
LINE_NUMBER_ERROR_COLOR = QColor(127, 0, 0)
LINE_HIGHLIGHT_COLOR = QColor(255, 255, 255, 12)
LINE_HIGHLIGHT_ERROR_COLOR = QColor(255, 0, 0, 40)


class ScriptInputWidget(QPlainTextEdit):

    def __init__(self, editor, tabs=False, parent=None, pref_prefix="pyMop"):
        super(ScriptInputWidget, self).__init__(parent)

        # Setup vars
        self.editor = editor
        self.pref_prefix = pref_prefix
        self.error_line = 0
        self.show_error = True
        self.completer = None
        self.current_completion = None
        self.completer_showing = False
        self.show_line_numbers = True
        self.tabs = tabs
        self.tab_value = "    "
        # Font on Mac
        if sys.platform == "darwin":
            self.font_size = 10
            self.font_name = "Menlo"
            self.font_fallback = "Andale Mono"
        # Font on Windows
        else:
            self.font_size = 9
            self.font_name = "Consolas"
            self.font_fallback = "Arial"
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # Setup line numbers
        self.line_number_area = LineNumberArea(self, parent=self)

        # Set stylesheet - background color and font
        self.set_font_size()

        # Setup completer
        self.completer = QCompleter(self)
        self.completer.setWidget(self)
        self.completer.setCompletionMode(QCompleter.UnfilteredPopupCompletion)
        self.completer.setCaseSensitivity(Qt.CaseSensitive)
        self.completer.setModel(QStringListModel())
        self.completer.setMaxVisibleItems(12)
        # Setup connections
        self.cursorPositionChanged.connect(self.highlightCurrentLine)
        self.completer.activated.connect(self.insert_completion)
        self.completer.highlighted.connect(self.completerHighlightChanged)
        self.blockCountChanged.connect(self.update_line_number_width)
        self.updateRequest.connect(self.update_line_number_area)

        self.update_line_number_width()
        self.line_number_area.setVisible(self.show_line_numbers)

    def set_font_size(self):
        """Updates the size of the font in the editor window."""
        self.editor.setStyleSheet(
            Styles.CODE_EDITOR.format(EDITOR_BKGND_COLOR.name(), self.font_size, self.font_name,
                                      self.font_fallback, TEXT_COLOR.name()))
        if self.show_line_numbers and self.line_number_area:
            self.line_number_area.setStyleSheet(
                Styles.CODE_EDITOR.format(LINE_EDITOR_BKGND_COLOR.name(), self.font_size,
                                          self.font_name, self.font_fallback, TEXT_COLOR.name()))

    def set_tabs(self, tabs: bool) -> None:
        """Sets the tab type for the editor.

        Args:
            tabs (bool): If True, editor will use tabs instead of spaces.
        """
        self.tabs = tabs
        self.tab_value = "\t" if self.tabs else "    "
        # Update the show tabs preference
        try:
            lx.command("user.value", name=f"{self.pref_prefix}.{Preferences.TABS}", value=tabs)
        except Exception:
            # The kit does not define this preference.
            pass

    def convert_tabs(self, to_spaces: bool = True) -> None:
        # Get the code
        code = self.toPlainText()
        if to_spaces:
            code = code.replace("\t", "    ")
        else:
            code = code.replace("    ", "\t")
        # Get current scroll
        cur_scroll = self.verticalScrollBar().value()
        # Replace the code
        self.setPlainText(code)
        # Make sure scroll is the same
        self.verticalScrollBar().setValue(cur_scroll)

    def line_number_width(self) -> int:
        """Calculates the width of the line number area based on the amount of lines.

        Returns:
            space (int): The width of the line number area.
        """
        if not self.show_line_numbers:
            return 0

        # Get the highest block count.
        max_num = max(1, self.blockCount())
        # Get the pixel width of the number as a string.
        metrics = self.fontMetrics()
        if hasattr(metrics, 'horizontalAdvance'):
            # Use horizontalAdvance for PySide6
            space = metrics.horizontalAdvance(str(max_num))
        else:
            # Fall back to width for PySide2
            space = metrics.width(str(max_num))
        # Add 8 pixels for padding.
        return space + 8

    def update_line_number_width(self) -> None:
        """Updates the line number width if updateRequest is made."""
        self.setViewportMargins(self.line_number_width(), 0, 0, 0)

    def update_line_number_area(self, rect: QRect, dy: int) -> None:
        """Updates the line number area if updateRequest is made.

        Args:
            rect (QRect): The Rectangle that is covering the area.
            dy (int): The amount of pixels the viewport was scrolled.
        """
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())

        if rect.contains(self.viewport().rect()):
            self.update_line_number_width()

    def resizeEvent(self, event: QResizeEvent) -> None:
        """Override: Resizes the line number area if the main window is updated."""
        QPlainTextEdit.resizeEvent(self, event)
        # Get the current size of the window.
        rect = self.contentsRect()
        self.line_number_area.setGeometry(
            QRect(rect.left(), rect.top(), self.line_number_width(), rect.height())
        )

    def line_number_paint_event(self, event: QPaintEvent) -> None:
        """Paints the line number area based on the current, error and normal."""
        painter = QPainter(self.line_number_area)
        width = self.line_number_area.width()
        height = self.line_number_area.height()
        block = self.firstVisibleBlock()
        blockNumber = block.blockNumber()
        top = int(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + int(self.blockBoundingRect(block).height())
        currentLine = self.document().findBlock(self.textCursor().position()).blockNumber()

        font = painter.font()
        painter.setPen(self.palette().color(QPalette.Text))

        painter.fillRect(0, 0, width, height, QColor(52, 63, 65))
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                if blockNumber == currentLine:
                    painter.setPen(LINE_NUMBER_CURRENT_COLOR)
                    font.setBold(True)
                    painter.setFont(font)
                elif blockNumber == int(self.error_line) - 1:
                    painter.setPen(LINE_NUMBER_ERROR_COLOR)
                    font.setBold(True)
                    painter.setFont(font)
                else:
                    painter.setPen(LINE_NUMBER_COLOR)
                    font.setBold(False)
                    painter.setFont(font)
                # Paint the line number
                number = str(blockNumber + 1)
                painter.drawText(0, top, width - 3, self.fontMetrics().height(),
                                 Qt.AlignRight, number)
            # Move to the next block
            block = block.next()
            top = bottom
            bottom = top + int(self.blockBoundingRect(block).height())
            blockNumber += 1

    def highlightCurrentLine(self) -> None:
        """Override: Formats the properties for the active line."""
        extra_selections = []

        if self.show_error and not self.isReadOnly():
            selection = QTextEdit.ExtraSelection()

            selection.format.setBackground(LINE_HIGHLIGHT_COLOR)
            selection.format.setProperty(QTextFormat.FullWidthSelection, True)
            selection.cursor = self.textCursor()
            selection.cursor.clearSelection()

            extra_selections.append(selection)

        self.setExtraSelections(extra_selections)

    def highlightErrorLine(self) -> None:
        """Override: Formats the properties for any error lines."""
        extra_selections = []
        if self.show_error and not self.isReadOnly():
            if self.error_line != 0:
                selection = QTextEdit.ExtraSelection()

                selection.format.setBackground(LINE_HIGHLIGHT_ERROR_COLOR)
                selection.format.setProperty(QTextFormat.OutlinePen,
                                             QPen(QColor(127, 0, 0, 0)))
                selection.format.setProperty(QTextFormat.FullWidthSelection, True)

                pos = self.document().findBlockByLineNumber(int(self.error_line) - 1).position()
                cursor = self.textCursor()
                cursor.setPosition(pos)

                selection.cursor = cursor
                selection.cursor.clearSelection()
                extra_selections.append(selection)

        self.setExtraSelections(extra_selections)

    def keyPressEvent(self, event: QKeyEvent.KeyPress):
        """Get the active key being pressed.

        Args:
            event (QKeyEvent.KeyPress): The keypress event.
        """
        if sys.platform == "darwin":
            ctrl_toggled = ((event.modifiers() & Qt.MetaModifier) != 0) or (
                    (event.modifiers() & Qt.ControlModifier) != 0)
        else:
            ctrl_toggled = ((event.modifiers() & Qt.ControlModifier) != 0)

        alt_toggled = ((event.modifiers() & Qt.AltModifier) != 0)
        shift_toggled = ((event.modifiers() & Qt.ShiftModifier) != 0)
        pressed_key = event.key()

        # Get completer state
        self.completer_showing = self.completer.popup().isVisible()

        # If the completer is showing
        if self.completer_showing:
            caret = self.textCursor()
            # If we're hitting enter, do completion
            if pressed_key == Qt.Key_Return or pressed_key == Qt.Key_Enter:
                self.insert_completion(self.current_completion)
                self.current_completion = ""
                self.completer.popup().hide()
                self.completer_showing = False

            # If you're hitting right or escape, hide the popup
            elif pressed_key == Qt.Key_Right or pressed_key == Qt.Key_Escape:
                self.completer.popup().hide()
                self.completer_showing = False
            # If you hit tab, escape or ctrl-space, hide the completer
            elif pressed_key == Qt.Key_Tab or pressed_key == Qt.Key_Escape or \
                    (ctrl_toggled and pressed_key == Qt.Key_Space):
                self.current_completion = ""
                self.completer.popup().hide()
                self.completer_showing = False
            # If none of the above, update the completion model
            else:
                QPlainTextEdit.keyPressEvent(self, event)
                # Edit completion model
                col_num = caret.columnNumber()
                pos_num = caret.position()
                input_text = self.toPlainText()
                input_text_split = input_text.splitlines()
                running_length = 0
                current_line = None
                for line in input_text_split:
                    length = len(line)
                    running_length += length
                    if running_length >= pos_num:
                        current_line = line
                        break
                    running_length += 1
                if current_line:
                    token = current_line.split(" ")[-1]
                    if "(" in token:
                        token = token.split("(")[-1]
                    self.complete_token_under_cursor(token)
            return

        # Handle tab key, if Shift and TAb are selected, on some systems shows up as 16777218
        if shift_toggled and pressed_key == Qt.Key_Tab or pressed_key == 16777218:
            self.decrease_indentation_selected()
            return

        # Add auto indent on enter if ':' is the last character of the previous line
        if pressed_key == Qt.Key_Return or pressed_key == Qt.Key_Enter:
            # If shift is held, execute the selected line only
            if shift_toggled:
                return
            else:
                QPlainTextEdit.keyPressEvent(self, event)

            caret = self.textCursor()
            caret.movePosition(QTextCursor.Up)
            previousLine = caret.block().text()

            # Match just the whitespace.
            previous_prefix = re.match(r"\s*", previousLine).group()
            previous_tab_count = 0
            # Check the count of tabs the previous line has.
            if previousLine.startswith("\t"):
                previous_tab_count = previous_prefix.count("\t")
            elif previousLine.startswith("    "):
                previous_tab_count = previous_prefix.count("    ")
            # insert same amount of tabs to stay in line after hitting enter
            if previousLine.rstrip().endswith(":"):
                previous_tab_count += 1
            # Insert the given amount of tabs
            self.insertPlainText(self.tab_value * previous_tab_count)
            return

        # Add support for increasing/decreasing indentation on selected
        if ctrl_toggled and pressed_key == Qt.Key_BracketLeft:
            self.decrease_indentation_selected()
            return

        if ctrl_toggled and pressed_key == Qt.Key_BracketRight:
            self.increase_indentation_selected()
            return

        # Add support for commenting out selected code
        if ctrl_toggled and pressed_key == Qt.Key_Slash:
            self.comment_selected()
            return

        # Add support for copy/paste
        if ctrl_toggled and (pressed_key == Qt.Key_V or pressed_key == Qt.Key_C):
            QPlainTextEdit.keyPressEvent(self, event)
            return

        if not ctrl_toggled and not alt_toggled and not shift_toggled and \
                pressed_key == Qt.Key_Tab:
            # Get text cursor
            caret = self.textCursor()

            # If there is a selection, increase the indentation and return
            if caret.hasSelection():
                self.increase_indentation_selected()
                return

            # If there's no selection
            col_num = caret.columnNumber()
            all_code = self.toPlainText()

            # Make sure we have code in the editor.
            if len(all_code.split()) > 0:
                # There is text in the editor
                current_line = caret.block().text()
                # If you're not at the end of the line just add a tab
                if col_num < len(current_line):
                    # If there isn't a ')' directly to the right of the cursor add a tab
                    if current_line[col_num:col_num + 1] != ")":
                        self.insertPlainText(self.tab_value)
                        return
                    # Else show the completer
                    else:
                        token = current_line[:col_num].split(" ")[-1]
                        if "(" in token:
                            token = token.split("(")[-1]
                        self.complete_token_under_cursor(token)
                        return

                # If you are at the end of the line,
                else:
                    # If there's nothing to the right of you add a tab
                    if current_line[col_num - 1:] in ["", "\t", " "]:
                        self.insertPlainText(self.tab_value)
                        return

                    # Else update token and show the completer
                    token = current_line.split(" ")[-1]
                    if "(" in token:
                        token = token.split("(")[-1]
                    self.complete_token_under_cursor(token)
                    return

            # ...else just add in a tab
            else:
                QPlainTextEdit.keyPressEvent(self, event)
                return

        # If we get to here just accept the keypress
        QPlainTextEdit.keyPressEvent(self, event)
        return

    def comment_selected(self):

        caret = self.textCursor()

        # Get selection stats
        selection_start = caret.selectionStart()
        selection_end = caret.selectionEnd()

        # Get selection split to lines
        if selection_start == selection_end:
            selected_text = caret.block().text()
        else:
            selected_text = caret.selectedText()

        selected_split = selected_text.splitlines()
        if not selected_split:
            return

        # Are we commenting/uncommenting
        if selected_split[0].startswith("#"):
            mode = "uncommenting"
        else:
            mode = "commenting"

        new_lines = []
        altered_lines_count = 0
        for line in selected_split:
            if mode == "commenting":
                new_lines.append("#" + line)
                altered_lines_count += 1
            else:
                altered_line = line.replace("#", "", 1)
                altered_lines_count += 1
                new_lines.append(altered_line)

        # Combine all sections
        new_selected = "\n".join(new_lines)

        # Replace text
        if selection_start == selection_end:
            # Delete current block before inserting
            caret.select(QTextCursor.BlockUnderCursor)
            caret.insertText("\n" + new_selected)
        else:
            caret.insertText(new_selected)

        # If there was no selection, just move the cursor to the start of the line.
        if selection_start == selection_end:
            if mode == "commenting":
                caret.setPosition(selection_start + 1)
            else:
                caret.setPosition(selection_start - 1)
        else:
            if mode == "commenting":
                caret.setPosition(selection_start)
                caret.setPosition(selection_end + altered_lines_count, QTextCursor.KeepAnchor)
            else:
                caret.setPosition(selection_start)
                caret.setPosition(selection_end - altered_lines_count, QTextCursor.KeepAnchor)

        self.setTextCursor(caret)

        return

    def increase_indentation_selected(self):

        caret = self.textCursor()

        # Get selection stats
        sel_start = caret.selectionStart()
        sel_end = caret.selectionEnd()

        # Get selection split to lines
        selected_text = caret.selectedText()
        selected_split = selected_text.splitlines()

        # Add tab to start of lines
        new_lines = []
        for line in selected_split:
            new_lines.append(self.tab_value + line)

        # Combine all sections
        new_selected = "\n".join(new_lines)

        # Replace text
        caret.insertText(new_selected)

        # Reselect
        caret.setPosition(sel_start)
        caret.setPosition(sel_end + (len(selected_split)), QTextCursor.KeepAnchor)
        self.setTextCursor(caret)
        return

    def decrease_indentation_selected(self):

        caret = self.textCursor()

        # Get selection stats
        sel_start = caret.selectionStart()
        sel_end = caret.selectionEnd()

        # Get selection split to lines
        if sel_start == sel_end:
            selected_text = caret.block().text()
        else:
            selected_text = caret.selectedText()
        selected_split = selected_text.splitlines()

        # Remove tab from start of lines
        new_lines = []
        altered_lines_count = 0
        for line in selected_split:

            # If there is a '\t' at the start of the line, remove it
            if len(line) and line.startswith(self.tab_value):
                altered_line = line[len(self.tab_value):]
                altered_lines_count += 1
                new_lines.append(altered_line)
            # Else just leave it as it is
            else:
                new_lines.append(line)

        # Combine all sections
        new_selected = "\n".join(new_lines)

        # Replace text
        if sel_start == sel_end:
            # Delete current block before inserting
            caret.select(QTextCursor.BlockUnderCursor)
            caret.insertText("\n" + new_selected)
            return
        caret.insertText(new_selected)

        # Reselect
        caret.setPosition(sel_start)
        caret.setPosition(sel_end - altered_lines_count, QTextCursor.KeepAnchor)
        self.setTextCursor(caret)

        return

    def parse_token(self, token: str) -> List:
        """Parses the token to determine what the current module is.

        Args:
            token (str): The token from the completer.

        Returns:
            List of module parts to help find the docstrings.
        """
        base_mod = None
        cur_mod = None
        docs = None
        if token.endswith("."):
            token = token[:-1]
            docs = False
        elif token.endswith("?"):
            token = token[:-1]
            docs = True
        elif token and token[-1] in ("(", ")", "{", "}", "[", "]"):
            return []

        parts = None
        if "." in token and token.replace(".", "", 1).isdigit() or token.isdigit():
            # Get the digit type.
            token = type(eval(token)).__name__
            parts = [token]
        elif "." in token:
            parts = token.split(".")
            base = parts.pop(0)
            if base in SWAP_DICT:
                # Check if first needs to be replaced
                base = SWAP_DICT.get(base, base)
                parts = [b for b in base.split(".") if b] + parts
            else:
                parts = [base] + parts
        else:
            token = SWAP_DICT.get(token, token)
            parts = [t for t in token.split(".") if t]

        # Cycle through modules
        if len(parts) > 1:
            base = parts.pop(0)
            base_mod = sys.modules.get(base)
            cur_mod = base_mod
            for part in parts:
                if part:
                    if hasattr(cur_mod, part):
                        cur_mod = getattr(cur_mod, part)
                    elif part == parts[-1]:
                        if part.startswith("_"):
                            # Include private attributes.
                            return [x for x in dir(cur_mod) if x.startswith(part)]
                        else:
                            # If this is the last part and we don't have a match, return a list.
                            return [x for x in dir(cur_mod) if "__" not in x and x.startswith(part)]
                    else:
                        return []
        elif len(parts) == 1:
            part = parts[0]
            cur_mod = sys.modules.get(part)
            if not cur_mod:
                if part.startswith("\"") and part.endswith("\""):
                    # This is a string
                    cur_mod = sys.modules.get("string")
                else:
                    all_modules = {}
                    all_modules.update(sys.modules)
                    all_modules.update(globals())
                    all_modules.update(SWAP_DICT)
                    all_modules.update(__builtins__)
                    return [x for x in all_modules.keys() if
                            "__" not in x and x.startswith(part)]
        if docs and cur_mod:
            # Get help string
            help_string = pydoc.plain(pydoc.render_doc(cur_mod))
            # display the window
            comp_name = "Docstring Viewer: ({})".format(token)
            window = PyMopDocstring(docstring=help_string, name=comp_name,
                                    parent=self.editor)
        elif cur_mod:
            return [a for a in dir(cur_mod) if not a.startswith("__")]
        return []

    def complete_token_under_cursor(self, token):

        # Clean token
        token = token.lstrip().rstrip()

        completion_list = self.parse_token(token)
        if not len(completion_list):
            return

        # Set model for _completer to completion list
        self.completer.model().setStringList(completion_list)

        # Set the prefix
        self.completer.setCompletionPrefix(token)
        column_size = self.completer.popup().sizeHintForColumn(0)
        scroll_width = self.completer.popup().verticalScrollBar().sizeHint().width()

        # Check if we need to make it visible
        if self.completer.popup().isVisible():
            rect = self.cursorRect()
            rect.setWidth(column_size + scroll_width)
            self.completer.complete(rect)
            return

        # Make it visible
        if len(completion_list) == 1:
            self.insert_completion(completion_list[0])
        else:
            rect = self.cursorRect()
            rect.setWidth(column_size + scroll_width)
            self.completer.complete(rect)

        return

    def insert_completion(self, completion):
        if completion:
            token = self.completer.completionPrefix()
            if len(token.split(".")) == 0:
                token_fragment = token
            else:
                token_fragment = token.split(".")[-1]

            text_to_insert = completion[len(token_fragment):]
            tc = self.textCursor()
            tc.insertText(text_to_insert)
        return

    def completerHighlightChanged(self, highlighted):
        self.current_completion = highlighted


class PythonHighlighter(QSyntaxHighlighter):
    # Syntax highlighter for the Python language.
    # https://wiki.python.org/moin/PyQt/Python%20syntax%20highlighting

    def __init__(self, document: QTextDocument, parent: QWidget = None, color_prefix: str = "pyMop"):
        """Initialization of the Python Syntax Highlighter.

        Args:
            document (QTextDocument): The document to apply the formatting rules to.
            parent (QWidget): The widget to set as the parent.
            color_prefix (str): The user value prefix the kit stores its colors under.
        """
        self.color_prefix = color_prefix

        self.pre_defs = [
            "point_obj", "poly_obj", "map_obj", "mesh_obj", "mesh_list", "Matrix3", "Matrix4", "lx",
            "curve_list", "user_channels", "particle_list", "scene_time", "MESH_SRV", "SCENE_SRV",
            "point_visitor_obj", "poly_visitor_obj", "map_visitor_obj", "visitor_obj", "Vector3",
            "sel_mode", "sel_type", "scene", "mop_item", "falloff_list", "utils", "lxu", "json",
            "edge_visitor_obj", "mop_matrix", "log", "log_parent", "log_child",
        ]

        # preDefined Functions
        self.pre_funk = [
            "set_storage", "storage_obj", "get_vector_chan", "get_identity", "remap",
            "invert_xform", "make_transform", "list_to_mat", "quat_slerp", "matrix_to_list",
            "lerpf", "dir_walk", "get_help", "check_tags", "set_line", "set_tag", "get_tag",
            "get_mesh", "get_scene_item", "get_selected_mop", "get_channel", "set_channel",
        ]

        # Built-ins: Get the already defined objects
        self.built_ins = __builtins__.keys()

        # Python keywords
        self.keywords = [
            "and", "assert", "break", "class", "continue", "def", "del", "elif", "else", "except",
            "exec", "finally", "for", "from", "global", "if", "import", "in", "is", "lambda", "not",
            "or", "pass", "print", "raise", "return", "try", "while", "yield", "None", "True",
            "False",
        ]

        # Python operators
        self.operators = [
            "=",
            # Comparison
            "==", "!=", "<", "<=", ">", ">=",
            # Arithmetic
            r"\+", "-", r"\*", "/", "//", r"\%", r"\*\*",
            # In-place
            r"\+=", "-=", r"\*=", "/=", r"\%=",
            # Bitwise
            r"\^", r"\|", r"\&", r"\~", ">>", "<<",
        ]

        # Python braces
        self.braces = [
            r"\{", r"\}", r"\(", r"\)", r"\[", r"\]",
        ]
        # tabs and spaces
        self.white_space = ["\\t", " "]

        # Initialize the rules for coloring
        self.makeRules()
        # Init the base class after the rules exist, since it can highlight the document right away
        QSyntaxHighlighter.__init__(self, document)

    def highlightBlock(self, text: str) -> None:
        """Apply syntax highlighting to the given block of text.

        Args:
            text (str): Text from the given block.
        """
        self.selected_text = text
        # Do other syntax formatting
        for exp, flag, style in self.rules:
            if hasattr(exp, 'globalMatch'):  # PySide6
                iterator = exp.globalMatch(text)
                while iterator.hasNext():
                    match = iterator.next()
                    index = match.capturedStart(flag)
                    length = match.capturedLength(flag)
                    self.setFormat(index, length, style)
            else:  # PySide2
                index = exp.indexIn(text, 0)
                while index >= 0:
                    index = exp.pos(flag)
                    length = len(exp.cap(flag))
                    self.setFormat(index, length, style)
                    index = exp.indexIn(text, index + length)

        self.setCurrentBlockState(0)

        # Do multi-line strings
        in_multiline = self.match_multiline(text, *self.tri_single)
        if not in_multiline:
            in_multiline = self.match_multiline(text, *self.tri_double)

        # Handle whitespace rules
        for exp, flag, style in self.white_space_rules:
            if hasattr(exp, 'globalMatch'):  # PySide6
                iterator = exp.globalMatch(text)
                while iterator.hasNext():
                    match = iterator.next()
                    index = match.capturedStart(flag)
                    length = match.capturedLength(flag)
                    self.setFormat(index, length, style)
            else:  # PySide2
                index = exp.indexIn(text, 0)
                while index >= 0:
                    index = exp.pos(flag)
                    length = len(exp.cap(flag))
                    self.setFormat(index, length, style)
                    index = exp.indexIn(text, index + length)

    def format(self, color: QColor, style: str = "", name: str = None) -> QTextCharFormat:
        """Creates the Character formatter.

        Args:
            color (QColor): The name of the color to set the characters to.
            style (str): The font style to set the characters to.
            name (str): If name is given, use that instead of color.

        Returns:
            char_format (QTextCharFormat): The prepped character formatter.
        """
        if name:
            format_color = QColor()
            format_color.setNamedColor(color)
        else:
            format_color = color

        char_format = QTextCharFormat()
        char_format.setForeground(format_color)
        if "bold" in style:
            char_format.setFontWeight(QFont.Bold)
        if "italic" in style:
            char_format.setFontItalic(True)

        return char_format

    def get_user_color(self, color_type) -> QColor:
        """Gets the color from the user value.

        Args:
            color_type (str): Keyword of the color to get.

        Returns:
            (QColor): PySide color of the user value.
        """
        try:
            cv = lx.eval(f"user.value {{{self.color_prefix}.{color_type}}} ?").split(" ")
            return QColor(*[int(float(c) * 255) for c in cv])
        except Exception:
            # Kits may not define every color (e.g. whitespace), so use the default text color.
            return QColor(TEXT_COLOR)

    def getStyles(self) -> None:
        """Formats all user defined colors into self.STYLES."""
        self.STYLES = {
            'keyword': self.format(self.get_user_color("keyword"), "bold"),
            'operator': self.format(self.get_user_color("operator")),
            'brace': self.format(self.get_user_color("brace")),
            'def': self.format(self.get_user_color("def"), "bold"),
            'class': self.format(self.get_user_color("class"), "bold"),
            'string': self.format(self.get_user_color("string")),
            'string2': self.format(self.get_user_color("string2")),
            'comment': self.format(self.get_user_color("comment"), "italic"),
            'whitespace': self.format(self.get_user_color("whitespace")),
            'self': self.format(self.get_user_color("self"), "italic"),
            'predef': self.format(self.get_user_color("predef")),
            'numbers': self.format(self.get_user_color("numbers"))
        }

    def makeRules(self) -> None:
        """Compile all the necessary information to search for text to highlight."""
        # Initialize Colors
        self.getStyles()

        # Multi-line strings (expression, flag, style)
        self.tri_single = (QRegExp("'''"), 1, self.STYLES['string2'])
        self.tri_double = (QRegExp('"""'), 2, self.STYLES['string2'])

        rules = []

        # Keyword, operator, and brace rules
        rules += [(r"\b%s\b" % w, 0, self.STYLES['keyword']) for w in self.keywords]
        rules += [(r"\b%s\b" % w, 0, self.STYLES['predef']) for w in self.pre_defs]
        rules += [(r"\b%s\b" % w, 0, self.STYLES['def']) for w in self.pre_funk]
        rules += [(r"\b%s\b" % w, 0, self.STYLES['def']) for w in self.built_ins]
        rules += [(r"%s" % o, 0, self.STYLES['operator']) for o in self.operators]
        rules += [(r"%s" % b, 0, self.STYLES['brace']) for b in self.braces]

        # All other rules
        rules += [
            # 'self'
            (r"\bself\b", 0, self.STYLES['self']),

            # Double-quoted string, possibly containing escape sequences
            (r'"[^"\\]*(\\.[^"\\]*)*"', 0, self.STYLES['string']),
            # Single-quoted string, possibly containing escape sequences
            (r"'[^'\\]*(\\.[^'\\]*)*'", 0, self.STYLES['string']),

            # 'def' followed by an identifier
            (r"\bdef\b\s*(\w+)", 1, self.STYLES['def']),
            # 'class' followed by an identifier
            (r"\bclass\b\s*(\w+)", 1, self.STYLES['class']),

            # Numeric literals
            (r"\b[+-]?[0-9]+[lL]?\b", 0, self.STYLES['numbers']),
            (r"\b[+-]?0[xX][0-9A-Fa-f]+[lL]?\b", 0, self.STYLES['numbers']),
            (r"\b[+-]?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?\b", 0, self.STYLES['numbers']),

            # From '#' until a newline
            (r"#[^\n]*", 0, self.STYLES['comment']),
        ]

        # Add Whitespace last so that we arent recoloring it with another.
        w_rules = [(r"%s" % o, 0, self.STYLES['whitespace']) for o in self.white_space]
        self.white_space_rules = [(QRegExp(pat), index, fmt) for (pat, index, fmt) in w_rules]
        # Build a QRegExp for each pattern
        self.rules = [(QRegExp(pat), index, fmt) for (pat, index, fmt) in rules]

    def match_multiline(self, text, delimiter, in_state, style):
        """Do highlighting of multi-line strings.

        Args:
            text (str): The text to highlight
            delimiter (QRegExp/QRegularExpression): Regex for triple quotes
            in_state (int): State identifier for multi-line strings
            style (QTextCharFormat): The style to apply

        Returns:
            bool: True if still inside a multi-line string
        """
        if self.previousBlockState() == in_state:
            start = 0
            add = 0
        else:
            if hasattr(delimiter, 'match'):  # PySide6
                match = delimiter.match(text)
                start = match.capturedStart() if match.hasMatch() else -1
                add = match.capturedLength() if match.hasMatch() else 0
            else:  # PySide2
                start = delimiter.indexIn(text)
                add = delimiter.matchedLength()

        while start >= 0:
            if hasattr(delimiter, 'match'):  # PySide6
                match = delimiter.match(text, start + add)
                end = match.capturedStart() if match.hasMatch() else -1
                if end >= add:
                    length = end - start + add + match.capturedLength()
                    self.setCurrentBlockState(0)
                else:
                    self.setCurrentBlockState(in_state)
                    length = len(text) - start + add
                # Look for next match
                match = delimiter.match(text, start + length)
                start = match.capturedStart() if match.hasMatch() else -1
            else:  # PySide2
                end = delimiter.indexIn(text, start + add)
                if end >= add:
                    length = end - start + add + delimiter.matchedLength()
                    self.setCurrentBlockState(0)
                else:
                    self.setCurrentBlockState(in_state)
                    length = len(text) - start + add
                # Look for next match
                start = delimiter.indexIn(text, start + length)

            self.setFormat(start, length, style)

        return self.currentBlockState() == in_state


class PyMopDocstring(QMainWindow):
    """Window to display the docstrings of a given method."""

    def __init__(self, docstring: str, name: str = None, parent: QWidget = None):
        """Initialization of the Pymop Docstring window.

        Args:
            docstring (str): The docstring text.
            name (str): The name of object the docstrings are coming from.
            parent (QWidget): The widget to parent the window to.
        """
        super(PyMopDocstring, self).__init__(parent)
        self.window().setAttribute(Qt.WA_DeleteOnClose, True)
        if sys.platform == "darwin":
            # Make the window stay on top (only needed on mac)
            self.setWindowFlags(self.windowFlags() | Qt.Tool)
        # Create new window to display the docstring.
        docstring_edit = QPlainTextEdit()
        docstring_edit.setPlainText(docstring)
        self.setCentralWidget(docstring_edit)
        if name:
            self.setWindowTitle(name)
        self.show()


# line Numbers
class LineNumberArea(QWidget):
    """Widget to display the editors line numbers."""

    def __init__(self, input_widget: QPlainTextEdit, parent: QWidget = None):
        """Initialization of the LIne NUmber Area.

        Args:
            input_widget (QPlainTextEdit): The text editor to add the line numbers to.
            parent (QWidget): The widget to parent to.
        """
        super(LineNumberArea, self).__init__(parent)

        self._scriptInputWidget = input_widget
        self.setStyleSheet(f"text-align: center; background-color: {LINE_EDITOR_BKGND_COLOR};")

    def sizeHint(self) -> QSize:
        """Override: Sets the size of the widget to the width of the visible numbers."""
        return QSize(self._scriptInputWidget.line_number_width(), 0)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Passes the paint event to the input widget."""
        self._scriptInputWidget.line_number_paint_event(event)
