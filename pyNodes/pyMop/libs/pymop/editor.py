# python
import sys
import re
import lx
import PySide
from PySide import QtGui, QtCore
from PySide.QtGui import QColor, QSyntaxHighlighter, QPlainTextEdit
from PySide.QtCore import QRegExp
import pydoc
from gui_prefs import Styles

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

    def __init__(self, editor, tabs=False, parent=None):
        super(ScriptInputWidget, self).__init__(parent)

        # Setup vars
        self.editor = editor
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
        self.setSizePolicy(PySide.QtGui.QSizePolicy.Expanding, PySide.QtGui.QSizePolicy.Expanding)

        # Setup line numbers
        self.line_number_area = LineNumberArea(self, parent=self)

        # Set stylesheet - background color and font
        self.set_font_size()

        # Setup completer
        self.completer = PySide.QtGui.QCompleter(self)
        self.completer.setWidget(self)
        self.completer.setCompletionMode(PySide.QtGui.QCompleter.UnfilteredPopupCompletion)
        self.completer.setCaseSensitivity(PySide.QtCore.Qt.CaseSensitive)
        self.completer.setModel(PySide.QtGui.QStringListModel())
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
            Styles.TEXT_EDITOR.format(EDITOR_BKGND_COLOR.name(), self.font_size, self.font_name,
                                      self.font_fallback, TEXT_COLOR.name()))
        if self.show_line_numbers and self.line_number_area:
            self.line_number_area.setStyleSheet(
                Styles.TEXT_EDITOR.format(LINE_EDITOR_BKGND_COLOR.name(), self.font_size,
                                          self.font_name, self.font_fallback, TEXT_COLOR.name()))

    def set_tabs(self, tabs):
        """Sets the tab type for the editor.

        Args:
            tabs (bool): If True, editor will use tabs instead of spaces.
        """
        self.tabs = tabs
        self.tab_value = "\t" if self.tabs else "    "

    def line_number_width(self):
        """Calculates the width of the line number area based on the amount of lines.

        Returns:
            space (int): The width of the line number area.
        """
        if not self.show_line_numbers:
            return 0

        digits = 1
        max_num = max(1, self.blockCount())
        while max_num >= 10:
            max_num /= 10
            digits += 1

        space = 5 + self.fontMetrics().width(str(self.font_size)) * digits + 3
        return space

    def update_line_number_width(self):
        self.setViewportMargins(self.line_number_width(), 0, 0, 0)

    def update_line_number_area(self, rect, dy):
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

    def resizeEvent(self, event):
        """Override: Resizes the line number area if the main window is updated."""
        PySide.QtGui.QPlainTextEdit.resizeEvent(self, event)
        # Get the current size of the window.
        rect = self.contentsRect()
        self.line_number_area.setGeometry(
            PySide.QtCore.QRect(rect.left(), rect.top(), self.line_number_width(), rect.height()))

    def line_number_paint_event(self, event):
        """Paints the line number area based on the current, error and normal."""
        painter = QtGui.QPainter(self.line_number_area)
        width = self.line_number_area.width()
        height = self.line_number_area.height()
        block = self.firstVisibleBlock()
        blockNumber = block.blockNumber()
        top = int(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + int(self.blockBoundingRect(block).height())
        currentLine = self.document().findBlock(self.textCursor().position()).blockNumber()

        font = painter.font()
        painter.setPen(self.palette().color(QtGui.QPalette.Text))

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
                                 QtCore.Qt.AlignRight, number)
            # Move to the next block
            block = block.next()
            top = bottom
            bottom = top + int(self.blockBoundingRect(block).height())
            blockNumber += 1

    def highlightCurrentLine(self):
        """Override: Formats the properties for the active line."""
        extraSelections = []

        if self.show_error and not self.isReadOnly():
            selection = PySide.QtGui.QTextEdit.ExtraSelection()

            selection.format.setBackground(LINE_HIGHLIGHT_COLOR)
            selection.format.setProperty(PySide.QtGui.QTextFormat.FullWidthSelection, True)
            selection.cursor = self.textCursor()
            selection.cursor.clearSelection()

            extraSelections.append(selection)

        self.setExtraSelections(extraSelections)

    def highlightErrorLine(self):
        """Override: Formats the properties for any error lines."""
        extraSelections = []

        if self.show_error and not self.isReadOnly():
            if self.error_line != 0:
                selection = QtGui.QTextEdit.ExtraSelection()

                selection.format.setBackground(LINE_HIGHLIGHT_ERROR_COLOR)
                selection.format.setProperty(QtGui.QTextFormat.OutlinePen,
                                             QtGui.QPen(PySide.QtGui.QColor(127, 0, 0, 0)))
                selection.format.setProperty(QtGui.QTextFormat.FullWidthSelection, True)

                pos = self.document().findBlockByLineNumber(int(self.error_line) - 1).position()
                cursor = self.textCursor()
                cursor.setPosition(pos)

                selection.cursor = cursor
                selection.cursor.clearSelection()
                extraSelections.append(selection)

        self.setExtraSelections(extraSelections)

    def keyPressEvent(self, event):
        """Get the active key being pressed.

        Args:
            event (QtCore.QEvent.KeyPress): The keypress event.
        """
        if sys.platform == "darwin":
            ctrl_toggled = ((event.modifiers() & QtCore.Qt.MetaModifier) != 0) or (
                    (event.modifiers() & QtCore.Qt.ControlModifier) != 0)
        else:
            ctrl_toggled = ((event.modifiers() & QtCore.Qt.ControlModifier) != 0)

        alt_toggled = ((event.modifiers() & QtCore.Qt.AltModifier) != 0)
        shift_toggled = ((event.modifiers() & QtCore.Qt.ShiftModifier) != 0)
        pressed_key = event.key()

        # Get completer state
        self.completer_showing = self.completer.popup().isVisible()

        # If the completer is showing
        if self.completer_showing:
            caret = self.textCursor()
            # If we're hitting enter, do completion
            if pressed_key == QtCore.Qt.Key_Return or pressed_key == QtCore.Qt.Key_Enter:
                self.insert_completion(self.current_completion)
                self.current_completion = ""
                self.completer.popup().hide()
                self.completer_showing = False

            # If you're hitting right or escape, hide the popup
            elif pressed_key == QtCore.Qt.Key_Right or pressed_key == QtCore.Qt.Key_Escape:
                self.completer.popup().hide()
                self.completer_showing = False
            # If you hit tab, escape or ctrl-space, hide the completer
            elif pressed_key == QtCore.Qt.Key_Tab or pressed_key == QtCore.Qt.Key_Escape or \
                    (ctrl_toggled and pressed_key == QtCore.Qt.Key_Space):
                self.current_completion = ""
                self.completer.popup().hide()
                self.completer_showing = False
            # If none of the above, update the completion model
            else:
                QtGui.QPlainTextEdit.keyPressEvent(self, event)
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
                    self.completeTokenUnderCursor(token)
            return

        print(shift_toggled)
        # Handle tab key
        print(pressed_key)
        if shift_toggled and pressed_key == QtCore.Qt.Key_Tab or pressed_key == 16777218:
            print("decrease")
            self.decreaseIndentationSelected()
            return

        # if not shift_toggled and pressed_key == QtCore.Qt.Key_Tab:
        #     self.insertPlainText(self.tab_value)
        #     return

        # Add auto indent on enter if ':' is the last character of the previous line
        if pressed_key == QtCore.Qt.Key_Return or pressed_key == QtCore.Qt.Key_Enter:
            # If shift is held, execute the selected line only
            if shift_toggled:
                return
            else:
                QtGui.QPlainTextEdit.keyPressEvent(self, event)

            caret = self.textCursor()
            caret.movePosition(PySide.QtGui.QTextCursor.Up)
            previousLine = caret.block().text().rstrip()

            previous_prefix = re.match(r"\s*", previousLine).group()
            is_tab = "\t" in previous_prefix
            if is_tab:
                previous_tab_count = previous_prefix.count("\t")
            else:
                previous_tab_count = previous_prefix.count(" ")
                if previous_tab_count:
                    previous_tab_count /= 4
            # insert same amount of tabs to stay in line after hitting enter
            if not previousLine.endswith(":"):
                previous_tab_count -= 1
            # Insert the given amount of tabs
            if is_tab:
                self.insertPlainText("\t" * previous_tab_count)
            else:
                self.insertPlainText("    " * previous_tab_count)
            return

        # Add support for increasing/decreasing indentation on selected
        if ctrl_toggled and pressed_key == QtCore.Qt.Key_BracketLeft:
            self.decreaseIndentationSelected()
            return

        if ctrl_toggled and pressed_key == QtCore.Qt.Key_BracketRight:
            self.increaseIndentationSelected()
            return

        # Add support for commenting out selected code
        if ctrl_toggled and pressed_key == PySide.QtCore.Qt.Key_Slash:
            self.commentSelected()
            return

        # Add support for copy/paste
        if ctrl_toggled and (pressed_key == QtCore.Qt.Key_V or pressed_key == QtCore.Qt.Key_C):
            QtGui.QPlainTextEdit.keyPressEvent(self, event)
            return

        if not ctrl_toggled and not alt_toggled and not shift_toggled and \
                pressed_key == QtCore.Qt.Key_Tab:
            # Get text cursor
            caret = self.textCursor()

            # If there is a selection, increase the indentation and return
            if caret.hasSelection():
                self.increaseIndentationSelected()
                return

            # If there's no selection
            col_num = caret.columnNumber()
            allCode = self.toPlainText()

            # Make sure we have code in the editor.
            if len(allCode.split()) > 0:
                # There is text in the editor
                current_line = caret.block().text()

                # If you're not at the end of the line just add a tab
                if col_num < len(current_line):
                    # If there isn't a ')' directly to the right of the cursor add a tab
                    if current_line[col_num:col_num + 1] != ')':
                        self.insertPlainText(self.tab_value)
                        #QtGui.QPlainTextEdit.keyPressEvent(self, event)
                        return
                    # Else show the completer
                    else:
                        token = current_line[:col_num].split(" ")[-1]
                        if "(" in token:
                            token = token.split("(")[-1]
                        self.completeTokenUnderCursor(token)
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
                    self.completeTokenUnderCursor(token)
                    return

            # ...else just add in a tab
            else:
                QtGui.QPlainTextEdit.keyPressEvent(self, event)
                return

        # If we get to here just accept the keypress
        QtGui.QPlainTextEdit.keyPressEvent(self, event)
        return

    def insertIndent(self, tc):
        print("INDENT", tc)
        tc.beginEditBlock()
        tc.insertText(self.tab_value)
        tc.endEditBlock

    def commentSelected(self):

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
        newSelected = "\n".join(new_lines)

        # Replace text
        if selection_start == selection_end:
            # Delete current block before inserting
            caret.select(QtGui.QTextCursor.BlockUnderCursor)
            caret.insertText("\n" + newSelected)
        else:
            caret.insertText(newSelected)

        # If there was no selection, just move the cursor to the start of the line.
        if selection_start == selection_end:
            if mode == "commenting":
                caret.setPosition(selection_start + 1)
            else:
                caret.setPosition(selection_start - 1)
        else:
            if mode == "commenting":
                caret.setPosition(selection_start)
                caret.setPosition(selection_end + altered_lines_count, QtGui.QTextCursor.KeepAnchor)
            else:
                caret.setPosition(selection_start)
                caret.setPosition(selection_end - altered_lines_count, QtGui.QTextCursor.KeepAnchor)

        self.setTextCursor(caret)

        return

    def increaseIndentationSelected(self):

        caret = self.textCursor()

        # Get selection stats
        selStart = caret.selectionStart()
        selEnd = caret.selectionEnd()

        # Get selection split to lines
        selectedText = caret.selectedText()
        selectedSplit = selectedText.splitlines()

        # Add tab to start of lines
        newLines = []
        for line in selectedSplit:
            newLines.append(self.tab_value + line)

        # Combine all sections
        newSelected = "\n".join(newLines)

        # Replace text
        caret.insertText(newSelected)

        # Reselect
        caret.setPosition(selStart)
        caret.setPosition(selEnd + (len(selectedSplit)), PySide.QtGui.QTextCursor.KeepAnchor)
        self.setTextCursor(caret)
        return

    def decreaseIndentationSelected(self):

        caret = self.textCursor()

        # Get selection stats
        selStart = caret.selectionStart()
        selEnd = caret.selectionEnd()

        # Get selection split to lines
        if selStart == selEnd:
            selectedText = caret.block().text()
        else:
            selectedText = caret.selectedText()
        selectedSplit = selectedText.splitlines()

        # Remove tab from start of lines
        newLines = []
        alteredLinesCount = 0
        for line in selectedSplit:

            # If there is a '\t' at the start of the line, remove it
            if len(line) and line.startswith(self.tab_value):
                alteredLine = line[len(self.tab_value):]
                alteredLinesCount += 1
                newLines.append(alteredLine)
            # Else just leave it as it is
            else:
                newLines.append(line)

        # Combine all sections
        newSelected = "\n".join(newLines)

        # Replace text
        if selStart == selEnd:
            # Delete current block before inserting
            caret.select(QtGui.QTextCursor.BlockUnderCursor)
            caret.insertText("\n" + newSelected)
            return
        caret.insertText(newSelected)

        # Reselect
        caret.setPosition(selStart)
        caret.setPosition(selEnd - alteredLinesCount, QtGui.QTextCursor.KeepAnchor)
        self.setTextCursor(caret)

        return

    def completionsForToken(self, token):
        """Gets a list of modules that a token represents.

        Args:
            token (str): The token to search with.

        Returns:
            matchedModules (list): List of found modules.
        """
        swap_dict = {'pointObj': 'lxu.object.Point.', 'polyObj': 'lxu.object.Polygon.',
                     'mapObj': 'lxu.object.MeshMap.', 'meshObj': 'lxu.object.Mesh.',
                     'pointVisitorObj': 'pymop_operator.pyMopPointVisitor.',
                     'polyVisitorObj': 'pymop_operator.pyMopPolyVisitor.',
                     'mapVisitorObj': 'pymop_operator.pyMopMapVisitor.',
                     'visitorObj': 'pymop_operator.pyMopVisitor.',
                     'meshList': '__builtin__.list.', 'curveList': '__builtin__.list.',
                     'particleList': '__builtin__.list.', 'userChannels': '__builtin__.dict.',
                     'storageObj': 'lx.object.storage.', 'Vector3': 'modo.mathutils.Vector3.',
                     "Matrix3": "modo.mathutils.Matrix3.", "Matrix4": "modo.mathutils.Matrix4.",
                     'scene': 'lxu.object.Scene.', 'MOP_Ident': 'lx.object.Item.',
                     'MOP_Item': 'modo.Item.', 'falloffList': '__builtin__.list.',
                     'utils': 'pymop.utils.', "MESH_SRV": "lxu.service.Mesh.",
                     "SCENE_SRV": "lxu.service.Scene."}

        def findModules(module_token):
            # Make sure we have a string
            if not isinstance(module_token, str):
                return []
            if module_token == "":
                # if nothing to search for, show everything :)
                return dict(sys.modules, **globals())
            else:
                # Check if search is in modules
                found_module = sys.modules.get(module_token, [])
                if not found_module:
                    # If not found in modules check globals.
                    found_module = globals().get(module_token, [])
                return dir(found_module) if found_module else found_module

        # if a tabbed item is predefined swap it out with it's defined class
        token_split = token.split(".")[0]
        if token_split in swap_dict:
            completerText = token.replace(token_split + ".", swap_dict[token_split])
        else:
            completerText = token

        comp_split = completerText.split(".")
        # Get text before last dot
        module_search = ".".join(comp_split[:-1])
        # Get text after last dot
        fragment_search = comp_split[-1] if comp_split[-1] != module_search else ""

        # Get all the modules that match module search string
        allModules = findModules(module_search)

        # If no modules found, do a dir
        if not allModules:
            module_split = module_search.split(".")
            if len(module_split) == 1:
                matched_modules = []
            else:
                try:
                    trimmed_module_search = '.'.join(module_split[:-1])
                    module_dir = dir(getattr(sys.modules[trimmed_module_search], module_split[-1]))
                    matched_modules = [
                        x for x in module_dir if '__' not in x and x.startswith(fragment_search)]
                except:
                    matched_modules = []
        else:
            matched_modules = [
                x for x in allModules if '__' not in x and x.startswith(fragment_search)]

        # If no modules were found, do a dir on the actual object using eval()
        if not matched_modules:
            # Obtain the script editor execution model as name space to search in
            # Admittedly, finding it by name might not be optimal but I don't know another way.

            scriptEditorModuleName = 'cmd_scripteditor_execscript'
            if scriptEditorModuleName in sys.modules:
                mod = sys.modules[scriptEditorModuleName]
                # If the last character is a question mark, print the help string for this
                # object to the script history output panel
                if len(completerText) > 1:
                    if completerText.endswith('?') and completerText[-2] != ')':
                        objectToDocument = None
                        try:
                            # Get python object
                            objectToDocument = eval("mod.%s" % completerText[:-1])

                        except (AttributeError, SyntaxError):
                            # Try evaluate again, without the module prefix.
                            # Cases for this could be the string object or other python built-in's
                            try:
                                objectToDocument = eval(completerText[:-1])
                            except (AttributeError, SyntaxError):
                                pass

                        if objectToDocument:
                            # Get help string
                            helpstring = pydoc.plain(pydoc.render_doc(objectToDocument))

                            # Print to ouput panel
                            # self._output.updateOutput(helpstring)

                            return []

                # For safety measures, don't evaluate when string contains brackets
                has_brackets = ')' in module_search or ']' in module_search
                foundPythonObject = None
                if not has_brackets:
                    try:
                        foundPythonObject = eval(".".join(("mod", module_search)))
                    except (AttributeError, SyntaxError):
                        pass
                    if foundPythonObject:
                        matched_modules = [x for x in dir(foundPythonObject) if
                                           '__' not in x and x.startswith(fragment_search)]

        return matched_modules

    def completeTokenUnderCursor(self, token):

        # Clean token
        token = token.lstrip().rstrip()

        completionList = self.completionsForToken(token)
        # print completionList[0]
        # completionList.append('pointObj')
        if len(completionList) == 0:
            return

        # Set model for _completer to completion list
        self.completer.model().setStringList(completionList)

        # Set the prefix
        self.completer.setCompletionPrefix(token)

        # Check if we need to make it visible
        if self.completer.popup().isVisible():
            rect = self.cursorRect()
            rect.setWidth(self.completer.popup().sizeHintForColumn(
                0) + self.completer.popup().verticalScrollBar().sizeHint().width())
            self.completer.complete(rect)
            return

        # Make it visible
        if len(completionList) == 1:
            self.insert_completion(completionList[0])
        else:
            rect = self.cursorRect()
            rect.setWidth(self.completer.popup().sizeHintForColumn(
                0) + self.completer.popup().verticalScrollBar().sizeHint().width())
            self.completer.complete(rect)

        return

    def insert_completion(self, completion):
        if completion:
            token = self.completer.completionPrefix()
            if len(token.split('.')) == 0:
                tokenFragment = token
            else:
                tokenFragment = token.split('.')[-1]

            textToInsert = completion[len(tokenFragment):]
            tc = self.textCursor()
            tc.insertText(textToInsert)
        return

    def completerHighlightChanged(self, highlighted):
        self.current_completion = highlighted

    def getErrorLineFromTraceback(self, tracebackStr):
        finalLine = None
        for line in tracebackStr.split('\n'):
            if 'File "<string>", line' in line:
                finalLine = line
        if finalLine == None:
            return 0
        try:
            errorLine = finalLine.split(',')[1].split(' ')[2]
            return errorLine
        except:
            return 0


class PythonHighlighter(QSyntaxHighlighter):
    # Syntax highlighter for the Python language.
    # https://wiki.python.org/moin/PyQt/Python%20syntax%20highlighting

    def __init__(self, document, parent=None):
        QSyntaxHighlighter.__init__(self, document)
        # super(PythonHighlighter, self).__init__(parent)

        self.preDefs = [
            "pointObj", "polyObj", "mapObj", 'meshObj', 'meshList',
            'curveList', 'userChannels', 'particleList', 'Time', "MESH_SRV", "SCENE_SRV"
            'pointVisitorObj', 'polyVisitorObj', 'mapVisitorObj' "lxifc"
            'visitorObj', 'Vector3', "Matrix3", "Matrix4", 'mode', 'scene',
            'MOP_Ident', 'MOP_Item', 'falloffList', "utils", "lx", "lxu"
        ]

        # preDefined Functions
        self.preFunk = ['setStorage', 'storageObj', 'userVectorChannels',
                        'getIdent', 'remap', 'invertXform', 'makeTransform',
                        'listToMat', 'quatslerp', 'MatrixToList', 'lerpf',
                        ]

        # Python keywords
        self.keywords = [
            'and', 'assert', 'break', 'class', 'continue', 'def',
            'del', 'elif', 'else', 'except', 'exec', 'finally',
            'for', 'from', 'global', 'if', 'import', 'in',
            'is', 'lambda', 'not', 'or', 'pass', 'print',
            'raise', 'return', 'try', 'while', 'yield',
            'None', 'True', 'False',
        ]

        # Python operators
        self.operators = [
            '=',
            # Comparison
            '==', '!=', '<', '<=', '>', '>=',
            # Arithmetic
            '\+', '-', '\*', '/', '//', '\%', '\*\*',
            # In-place
            '\+=', '-=', '\*=', '/=', '\%=',
            # Bitwise
            '\^', '\|', '\&', '\~', '>>', '<<',
        ]

        # Python braces
        self.braces = [
            '\{', '\}', '\(', '\)', '\[', '\]',
        ]
        # tabs and spaces
        self.tabSpaces = ['\\t', ' ']

        # Initialize the rules for coloring
        self.makeRules()

    def highlightBlock(self, text):
        # Apply syntax highlighting to the given block of text.
        self.selectedText = text
        # Do other syntax formatting
        for expression, nth, format in self.rules:
            index = expression.indexIn(text, 0)

            while index >= 0:
                # We actually want the index of the nth match
                index = expression.pos(nth)
                length = len(expression.cap(nth))
                self.setFormat(index, length, format)
                index = expression.indexIn(text, index + length)

        self.setCurrentBlockState(0)

        # Do multi-line strings
        in_multiline = self.match_multiline(text, *self.tri_single)
        if not in_multiline:
            in_multiline = self.match_multiline(text, *self.tri_double)

    def format(self, color, style='', name=None):
        # Return a QTextCharFormat with the given attributes.
        if name:
            _color = PySide.QtGui.QColor()
            _color.setNamedColor(color)
        else:
            _color = color

        _format = PySide.QtGui.QTextCharFormat()
        _format.setForeground(_color)
        if 'bold' in style:
            _format.setFontWeight(PySide.QtGui.QFont.Bold)
        if 'italic' in style:
            _format.setFontItalic(True)

        return _format

    def getUserColor(self, colorType):
        cv = lx.eval('user.value {pyMop.%s} ?' % (colorType)).split(' ')
        cv = [float(cv[0]), float(cv[1]), float(cv[2])]
        return QColor(int(cv[0] * 255), int(cv[1] * 255), int(cv[2] * 255));

    def getStyles(self):
        self.STYLES = {
            'keyword': self.format(self.getUserColor('keyword'), 'bold'),
            'operator': self.format(self.getUserColor('operator')),
            'brace': self.format(self.getUserColor('brace')	),
            'def'		:	self.format( self.getUserColor('def')  		 , 'bold'),
            'class'	:	self.format( self.getUserColor('class')		 , 'bold'),
            'string'	:	self.format( self.getUserColor('string')		),
            'string2'	:	self.format( self.getUserColor('string2')	),
            'comment'	:	self.format( self.getUserColor('comment') , 'italic'),
            'self'		:	self.format( self.getUserColor('self')		 , 'italic'),
            'predef'	:	self.format( self.getUserColor('predef')	),
            'numbers'	:	self.format( self.getUserColor('numbers')	)
        }

    def makeRules(self):
        # Initialize Colors
        self.getStyles()

        # Multi-line strings (expression, flag, style)
        self.tri_single = (QRegExp("'''"), 1, self.STYLES['string2'])
        self.tri_double = (QRegExp('"""'), 2, self.STYLES['string2'])

        rules = []

        # Keyword, operator, and brace rules
        rules += [(r'\b%s\b' % w, 0, self.STYLES['keyword']) for w in self.keywords]
        rules += [(r'\b%s\b' % w, 0, self.STYLES['predef']) for w in self.preDefs]
        rules += [(r'\b%s\b' % w, 0, self.STYLES['def']) for w in self.preFunk]
        rules += [(r'%s' % o, 0, self.STYLES['operator']) for o in self.operators]
        rules += [(r'%s' % o, 0, self.STYLES['comment']) for o in self.tabSpaces]
        rules += [(r'%s' % b, 0, self.STYLES['brace']) for b in self.braces]

        # All other rules
        rules += [
            # 'self'
            (r'\bself\b', 0, self.STYLES['self']),

            # Double-quoted string, possibly containing escape sequences
            (r'"[^"\\]*(\\.[^"\\]*)*"', 0, self.STYLES['string']),
            # Single-quoted string, possibly containing escape sequences
            (r"'[^'\\]*(\\.[^'\\]*)*'", 0, self.STYLES['string']),

            # 'def' followed by an identifier
            (r'\bdef\b\s*(\w+)', 1, self.STYLES['def']),
            # 'class' followed by an identifier
            (r'\bclass\b\s*(\w+)', 1, self.STYLES['class']),

            # From '#' until a newline
            (r'#[^\n]*', 0, self.STYLES['comment']),

            # Numeric literals
            (r'\b[+-]?[0-9]+[lL]?\b', 0, self.STYLES['numbers']),
            (r'\b[+-]?0[xX][0-9A-Fa-f]+[lL]?\b', 0, self.STYLES['numbers']),
            (r'\b[+-]?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?\b', 0, self.STYLES['numbers']),
        ]

        # Build a QRegExp for each pattern
        self.rules = [(QRegExp(pat), index, fmt) for (pat, index, fmt) in rules]

    def match_multiline(self, text, delimiter, in_state, style):
        """Do highlighting of multi-line strings. ``delimiter`` should be a
        ``QRegExp`` for triple-single-quotes or triple-double-quotes, and
        ``in_state`` should be a unique integer to represent the corresponding
        state changes when inside those strings. Returns True if we're still
        inside a multi-line string when this function is finished.
        """
        # If inside triple-single quotes, start at 0
        if self.previousBlockState() == in_state:
            start = 0
            add = 0
        # Otherwise, look for the delimiter on this line
        else:
            start = delimiter.indexIn(text)
            # Move past this match
            add = delimiter.matchedLength()

        # As long as there's a delimiter match on this line...
        while start >= 0:
            # Look for the ending delimiter
            end = delimiter.indexIn(text, start + add)
            # Ending delimiter on this line?
            if end >= add:
                length = end - start + add + delimiter.matchedLength()
                self.setCurrentBlockState(0)
            # No; multi-line string
            else:
                self.setCurrentBlockState(in_state)
                length = len(text) - start + add
            # Apply formatting
            self.setFormat(start, length, style)
            # Look for the next match
            start = delimiter.indexIn(text, start + length)

        # Return True if still inside a multi-line string, False otherwise
        if self.currentBlockState() == in_state:
            return True
        else:
            return False


# line Numbers
class LineNumberArea(PySide.QtGui.QWidget):
    def __init__(self, scriptInputWidget, parent=None):
        super(LineNumberArea, self).__init__(parent)

        self._scriptInputWidget = scriptInputWidget
        self.setStyleSheet("text-align: center; background-color: %s;" % LINE_EDITOR_BKGND_COLOR)

    def sizeHint(self) :
        return PySide.QtCore.QSize(self._scriptInputWidget.line_number_width(), 0)

    def paintEvent(self, event) :
        self._scriptInputWidget.line_number_paint_event(event)
        return
