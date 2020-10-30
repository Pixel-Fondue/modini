# python
import sys
import lx
import PySide.QtGui
from PySide.QtGui import QColor, QSyntaxHighlighter, QPlainTextEdit
import PySide.QtCore
from PySide.QtCore import QRegExp
import pydoc

ICONSIZE = 22
FN_CTRLKEYNAME = "Ctrl"
FN_SPACESINTAB = 4

EDITOR_BKGND_COLOR = PySide.QtGui.QColor(41, 49, 52)
LINE_EDITOR_BKGND_COLOR = PySide.QtGui.QColor(52, 63, 65)
TEXT_COLOR = PySide.QtGui.QColor(200, 200, 200)
LINE_NUMBER_COLOR = PySide.QtGui.QColor(100, 100, 100)
LINE_NUMBER_CURRENT_COLOR = PySide.QtGui.QColor(160, 160, 160)
LINE_NUMBER_ERROR_COLOR = PySide.QtGui.QColor(127, 0, 0)
LINE_HIGHLIGHT_COLOR = PySide.QtGui.QColor(255, 255, 255, 12)
LINE_HIGHLIGHT_ERROR_COLOR = PySide.QtGui.QColor(255, 0, 0, 40)


class ScriptInputWidget(QPlainTextEdit):

    def __init__(self, editor, parent=None):
        super(ScriptInputWidget, self).__init__(parent)

        # Setup vars
        self._editor = editor
        self._errorLine = 0
        self._showErrorHighlight = True
        self._completer = None
        self._currentCompletion = None
        self._completerShowing = False
        self._showLineNumbers = True
        # Font on Windows
        self._fontSize = 9
        self._fontName = 'Consolas'
        self._fontFallback = 'Arial'
        # Font on Mac
        if sys.platform == 'darwin':
            self._fontSize = 10
            self._fontName = 'Menlo'
            self._fontFallback = 'Andale Mono'
        self.setSizePolicy(PySide.QtGui.QSizePolicy.Expanding, PySide.QtGui.QSizePolicy.Expanding)

        # Setup line numbers
        self._lineNumberArea = LineNumberArea(self, parent=self)

        # Set stylesheet - background color and font
        self.setFontSize()

        # Setup completer
        self._completer = PySide.QtGui.QCompleter(self)
        self._completer.setWidget(self)
        self._completer.setCompletionMode(PySide.QtGui.QCompleter.UnfilteredPopupCompletion)
        self._completer.setCaseSensitivity(PySide.QtCore.Qt.CaseSensitive)
        self._completer.setModel(PySide.QtGui.QStringListModel())
        self._completer.setMaxVisibleItems(12)
        # Setup connections
        self.cursorPositionChanged.connect(self.highlightCurrentLine)
        self._completer.activated.connect(self.insertCompletion)
        self._completer.highlighted.connect(self.completerHighlightChanged)
        self.blockCountChanged.connect(self.updateLineNumberAreaWidth)
        self.updateRequest.connect(self.updateLineNumberArea)

        self.updateLineNumberAreaWidth()
        self._lineNumberArea.setVisible(self._showLineNumbers)

    def setFontSize(self):

        self._editor.setStyleSheet("QPlainTextEdit{ background-color: %s; "
                                   "font: %dpt; "
                                   "font-family: %s, %s, monospace; "
                                   "color:%s}" % (EDITOR_BKGND_COLOR.name(), self._fontSize,
                                                  self._fontName, self._fontFallback,
                                                  TEXT_COLOR.name()))
        if self._showLineNumbers and self._lineNumberArea:
            self._lineNumberArea.setStyleSheet("QWidget{ background-color: %s; "
                                               "font: %dpt; "
                                               "font-family: %s, %s, monospace; "
                                               "color:%s}" % (LINE_EDITOR_BKGND_COLOR.name(),
                                                              self._fontSize, self._fontName,
                                                              self._fontFallback,
                                                              TEXT_COLOR.name()))

    def lineNumberAreaWidth(self):

        if not self._showLineNumbers:
            return 0

        digits = 1
        maxNum = max(1, self.blockCount())
        while (maxNum >= 10):
            maxNum /= 10
            digits += 1

        space = 5 + self.fontMetrics().width('9') * digits + 3
        return space

    def updateLineNumberAreaWidth(self):
        self.setViewportMargins(self.lineNumberAreaWidth(), 0, 0, 0)

    def updateLineNumberArea(self, rect, dy):
        if dy:
            self._lineNumberArea.scroll(0, dy)
        else:
            self._lineNumberArea.update(0, rect.y(), self._lineNumberArea.width(), rect.height())

        if rect.contains(self.viewport().rect()):
            self.updateLineNumberAreaWidth()

    def resizeEvent(self, event):
        PySide.QtGui.QPlainTextEdit.resizeEvent(self, event)

        cr = self.contentsRect()
        self._lineNumberArea.setGeometry(
            PySide.QtCore.QRect(cr.left(), cr.top(), self.lineNumberAreaWidth(), cr.height()))

    def lineNumberAreaPaintEvent(self, event):

        painter = PySide.QtGui.QPainter(self._lineNumberArea)
        # painter.fillRect(event.rect(), self.palette().base())

        block = self.firstVisibleBlock()
        blockNumber = block.blockNumber()
        top = int(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + int(self.blockBoundingRect(block).height())
        currentLine = self.document().findBlock(self.textCursor().position()).blockNumber()

        font = painter.font()
        pen = painter.pen()
        painter.setPen(self.palette().color(PySide.QtGui.QPalette.Text))

        painter.fillRect(0, 0, self._lineNumberArea.width(), self._lineNumberArea.height(),
                         QColor(52, 63, 65))
        while (block.isValid() and top <= event.rect().bottom()):

            if (block.isVisible() and bottom >= event.rect().top()):

                if (blockNumber == currentLine):
                    painter.setPen(LINE_NUMBER_CURRENT_COLOR)
                    font.setBold(True)
                    painter.setFont(font)

                elif (blockNumber == int(self._errorLine) - 1):
                    painter.setPen(LINE_NUMBER_ERROR_COLOR)
                    font.setBold(True)
                    painter.setFont(font)

                else:
                    painter.setPen(LINE_NUMBER_COLOR)
                    font.setBold(False)
                    painter.setFont(font)

                # Numbers
                number = "%s" % str(blockNumber + 1)
                painter.drawText(0, top, self._lineNumberArea.width() - 3,
                                 self.fontMetrics().height(), PySide.QtCore.Qt.AlignRight, number)

            # Move to the next block
            block = block.next()
            top = bottom
            bottom = top + int(self.blockBoundingRect(block).height())
            blockNumber += 1

    def highlightCurrentLine(self):

        extraSelections = []

        if (self._showErrorHighlight and not self.isReadOnly()):
            selection = PySide.QtGui.QTextEdit.ExtraSelection()

            selection.format.setBackground(LINE_HIGHLIGHT_COLOR)
            selection.format.setProperty(PySide.QtGui.QTextFormat.FullWidthSelection, True)
            selection.cursor = self.textCursor()
            selection.cursor.clearSelection()

            extraSelections.append(selection)

        self.setExtraSelections(extraSelections)
        # self._errorLine = 0

    def highlightErrorLine(self):

        extraSelections = []

        if (self._showErrorHighlight and not self.isReadOnly()):
            if (self._errorLine != 0):
                selection = PySide.QtGui.QTextEdit.ExtraSelection()

                selection.format.setBackground(LINE_HIGHLIGHT_ERROR_COLOR)
                selection.format.setProperty(PySide.QtGui.QTextFormat.OutlinePen,
                                             PySide.QtGui.QPen(PySide.QtGui.QColor(127, 0, 0, 0)))
                selection.format.setProperty(PySide.QtGui.QTextFormat.FullWidthSelection, True)

                pos = self.document().findBlockByLineNumber(int(self._errorLine) - 1).position()
                cursor = self.textCursor()
                cursor.setPosition(pos)

                selection.cursor = cursor
                selection.cursor.clearSelection()
                extraSelections.append(selection)

        self.setExtraSelections(extraSelections)

    def keyPressEvent(self, event):

        # Get the key being pressed

        # Fix for 47290: On mac the ctrl key corresponds to Qt.MetaModifier instead of Qt.ControlModifier
        # We accept ctrl and command as modifier keys alike on Mac now.
        # source: http://doc.qt.io/qt-4.8/mac-differences.html (search for the Special Keys paragraph)
        if sys.platform == 'darwin':
            ctrlToggled = ((event.modifiers() & (PySide.QtCore.Qt.MetaModifier)) != 0) or (
                    (event.modifiers() & (PySide.QtCore.Qt.ControlModifier)) != 0)
        else:
            ctrlToggled = ((event.modifiers() & (PySide.QtCore.Qt.ControlModifier)) != 0)

        altToggled = ((event.modifiers() & (PySide.QtCore.Qt.AltModifier)) != 0)
        shiftToggled = ((event.modifiers() & (PySide.QtCore.Qt.ShiftModifier)) != 0)
        keyBeingPressed = event.key()

        # Get completer state
        self._completerShowing = self._completer.popup().isVisible()

        # If the completer is showing
        if self._completerShowing:
            tc = self.textCursor()
            # If we're hitting enter, do completion
            if keyBeingPressed == PySide.QtCore.Qt.Key_Return or keyBeingPressed == PySide.QtCore.Qt.Key_Enter:
                self.insertCompletion(self._currentCompletion)
                self._currentCompletion = ""
                self._completer.popup().hide()
                self._completerShowing = False

            # If you're hitting right or escape, hide the popup
            elif keyBeingPressed == PySide.QtCore.Qt.Key_Right or keyBeingPressed == PySide.QtCore.Qt.Key_Escape:
                self._completer.popup().hide()
                self._completerShowing = False
            # If you hit tab, escape or ctrl-space, hide the completer
            elif keyBeingPressed == PySide.QtCore.Qt.Key_Tab or \
                    keyBeingPressed == PySide.QtCore.Qt.Key_Escape or (
                        ctrlToggled and keyBeingPressed == PySide.QtCore.Qt.Key_Space):
                self._currentCompletion = ""
                self._completer.popup().hide()
                self._completerShowing = False
            # If none of the above, update the completion model
            else:
                PySide.QtGui.QPlainTextEdit.keyPressEvent(self, event)
                # Edit completion model
                colNum = tc.columnNumber()
                posNum = tc.position()
                inputText = self.toPlainText()
                inputTextSplit = inputText.splitlines()
                runningLength = 0
                currentLine = None
                for line in inputTextSplit:
                    length = len(line)
                    runningLength += length
                    if runningLength >= posNum:
                        currentLine = line
                        break
                    runningLength += 1
                if currentLine:
                    token = currentLine.split(" ")[-1]
                    if "(" in token:
                        token = token.split("(")[-1]
                    self.completeTokenUnderCursor(token)
            return

        # Add auto indent on enter if ':' is the last character of the previous line
        if keyBeingPressed == PySide.QtCore.Qt.Key_Return or keyBeingPressed == PySide.QtCore.Qt.Key_Enter:

            # If shift is held, execute the selected line only
            if shiftToggled:

                return

            else:
                PySide.QtGui.QPlainTextEdit.keyPressEvent(self, event)

            tc = self.textCursor()
            tc.movePosition(PySide.QtGui.QTextCursor.Up)
            previousLine = tc.block().text()

            # Results in number of tabs of previous line plus one - will add a new tab indentation
            previousLineTabCount = len(previousLine.split('\t'))
            # Fix for Bug 47292: If previous line does not end with a colon,
            # insert same amount of tabs to stay in line after hitting enter
            if not (previousLine.endswith(':') or previousLine.endswith(': ')):
                previousLineTabCount -= 1
            # Insert the given amount of tabs
            self.insertPlainText('\t' * previousLineTabCount)

            return

        # Add support for increasing/decreasing indentation on selected
        if ctrlToggled and keyBeingPressed == PySide.QtCore.Qt.Key_BracketLeft:
            self.decreaseIndentationSelected()

            return

        if ctrlToggled and keyBeingPressed == PySide.QtCore.Qt.Key_BracketRight:
            self.increaseIndentationSelected()

            return

        # Add support for commenting out selected code
        if ctrlToggled and keyBeingPressed == PySide.QtCore.Qt.Key_Slash:
            self.commentSelected()

            return

        # Add support for copy/paste
        if ctrlToggled and (
                keyBeingPressed == PySide.QtCore.Qt.Key_V or keyBeingPressed == PySide.QtCore.Qt.Key_C):
            PySide.QtGui.QPlainTextEdit.keyPressEvent(self, event)
            return

        # Now add tab key support
        # if (ctrlToggled or shiftToggled) and keyBeingPressed == PySide.QtCore.Qt.Key_Tab :
        if shiftToggled and keyBeingPressed == PySide.QtCore.Qt.Key_Tab:
            self.decreaseIndentationSelected()

            return

        if not ctrlToggled and not altToggled and not shiftToggled and keyBeingPressed == PySide.QtCore.Qt.Key_Tab:
            # Get text cursor
            tc = self.textCursor()

            # If there is a selection, increase the indentation and return
            if tc.hasSelection():
                self.increaseIndentationSelected()

                return

            # If there's no selection
            colNum = tc.columnNumber()
            posNum = tc.position()

            allCode = self.toPlainText()

            # ...and if there's text in the editor
            if len(allCode.split()) > 0:
                # There is text in the editor
                currentLine = tc.block().text()

                # If you're not at the end of the line just add a tab
                if colNum < len(currentLine):
                    # If there isn't a ')' directly to the right of the cursor add a tab
                    if currentLine[colNum:colNum + 1] != ')':
                        PySide.QtGui.QPlainTextEdit.keyPressEvent(self, event)

                        return
                    # Else show the completer
                    else:
                        token = currentLine[:colNum].split(" ")[-1]
                        if "(" in token:
                            token = token.split("(")[-1]

                        self.completeTokenUnderCursor(token)

                        return

                # If you are at the end of the line,
                else:
                    # If there's nothing to the right of you add a tab
                    if currentLine[colNum - 1:] in ["", "\t"]:
                        PySide.QtGui.QPlainTextEdit.keyPressEvent(self, event)

                        return

                    # Else update token and show the completer
                    token = currentLine.split(" ")[-1]
                    if "(" in token:
                        token = token.split("(")[-1]

                    self.completeTokenUnderCursor(token)

                    return

            # ...else just add in a tab
            else:
                PySide.QtGui.QPlainTextEdit.keyPressEvent(self, event)

                return

        # If we get to here just accept the keypress
        PySide.QtGui.QPlainTextEdit.keyPressEvent(self, event)

        return

    def insertIndent(self, tc):

        tc.beginEditBlock()
        tc.insertText("\t")
        tc.endEditBlock

    def commentSelected(self):

        tc = self.textCursor()

        # Get selection stats
        selStart = tc.selectionStart()
        selEnd = tc.selectionEnd()

        # Get selection split to lines
        if selStart == selEnd:
            selectedText = tc.block().text()
        else:
            selectedText = tc.selectedText()

        selectedSplit = selectedText.splitlines()
        if not selectedSplit:
            return

        # Are we commenting/uncommenting
        if selectedSplit[0].startswith('#'):
            mode = 'uncommenting'
        else:
            mode = 'commenting'

        print mode

        newLines = []
        alteredLinesCount = 0
        for line in selectedSplit:
            # If there is a '\t' at the start of the line, remove it
            if mode == 'commenting':
                newLines.append('#%s' % line)
                alteredLinesCount += 1
            else:
                alteredLine = line.replace('#', '', 1)
                alteredLinesCount += 1
                newLines.append(alteredLine)

        # Combine all sections
        newSelected = '\n'.join(newLines)

        # Replace text
        if selStart == selEnd:
            # Delete current block before inserting
            tc.select(PySide.QtGui.QTextCursor.BlockUnderCursor)
            tc.insertText('\n%s' % newSelected)
        else:
            tc.insertText(newSelected)

        # If there was no selection, just move cursor
        if selStart == selEnd:
            if mode == 'commenting':
                tc.setPosition(selStart + 1)
            else:
                tc.setPosition(selStart - 1)
        else:
            if mode == 'commenting':
                tc.setPosition(selStart)
                tc.setPosition(selEnd + alteredLinesCount, PySide.QtGui.QTextCursor.KeepAnchor)
            else:
                tc.setPosition(selStart)
                tc.setPosition(selEnd - alteredLinesCount, PySide.QtGui.QTextCursor.KeepAnchor)

        self.setTextCursor(tc)

        return

    def increaseIndentationSelected(self):

        tc = self.textCursor()

        # Get selection stats
        selStart = tc.selectionStart()
        selEnd = tc.selectionEnd()

        # Get selection split to lines
        selectedText = tc.selectedText()
        selectedSplit = selectedText.splitlines()

        # Add tab to start of lines
        newLines = []
        for line in selectedSplit:
            newLines.append('\t%s' % line)

        # Combine all sections
        newSelected = '\n'.join(newLines)

        # Replace text
        tc.insertText(newSelected)

        # Reselect
        tc.setPosition(selStart)
        tc.setPosition(selEnd + (len(selectedSplit)), PySide.QtGui.QTextCursor.KeepAnchor)
        self.setTextCursor(tc)

        return

    def decreaseIndentationSelected(self):

        tc = self.textCursor()

        # Get selection stats
        selStart = tc.selectionStart()
        selEnd = tc.selectionEnd()

        # Get selection split to lines
        if selStart == selEnd:
            selectedText = tc.block().text()
        else:
            selectedText = tc.selectedText()

        selectedSplit = selectedText.splitlines()

        # Remove tab from start of lines
        newLines = []
        alteredLinesCount = 0
        for line in selectedSplit:
            # If there is a '\t' at the start of the line, remove it
            if line.startswith('\t'):
                alteredLine = line.replace('\t', '', 1)
                alteredLinesCount += 1
                newLines.append(alteredLine)
            elif line.startswith(' ' * FN_SPACESINTAB):
                alteredLine = line.replace(' ' * FN_SPACESINTAB, '', 1)
                alteredLinesCount += 1
                newLines.append(alteredLine)
            # Else just leave it as it is
            else:
                newLines.append(line)

        # Combine all sections
        newSelected = '\n'.join(newLines)

        # Replace text
        if selStart == selEnd:
            # Delete current block before inserting
            tc.select(PySide.QtGui.QTextCursor.BlockUnderCursor)
            tc.insertText('\n%s' % newSelected)
            return
        tc.insertText(newSelected)

        # Reselect
        tc.setPosition(selStart)
        tc.setPosition(selEnd - alteredLinesCount, PySide.QtGui.QTextCursor.KeepAnchor)
        self.setTextCursor(tc)

        return

    def completionsForToken(self, token):

        swapDict = {'pointObj': 'lxu.object.Point.', 'polyObj': 'lxu.object.Polygon.',
                    'mapObj': 'lxu.object.MeshMap.',
                    'pointVisitorObj': 'hyPythonMeshOp.pyMopPointVisitor.',
                    'polyVisitorObj': 'hyPythonMeshOp.pyMopPolyVisitor.',
                    'mapVisitorObj': 'hyPythonMeshOp.pyMopMapVisitor.',
                    'visitorObj': 'hyPythonMeshOp.pyMopVisitor.',
                    'meshObj': 'lxu.object.Mesh.', 'meshList': '__builtin__.list.',
                    'curveList': '__builtin__.list.',
                    'particleList': '__builtin__.list.', 'userChannels': '__builtin__.dict.',
                    'storageObj': 'lx.object.storage.',
                    'Vector3': 'modo.mathutils.Vector3.', 'scene': 'lxu.object.Scene.',
                    'MOP_Ident': 'lx.object.Item.',
                    'MOP_Item': 'modo.Item.', 'falloffList': '__builtin__.list.',
                    'utils': 'pymop.utils.'}

        def findModules(searchString):
            sysModules = sys.modules
            globalModules = globals()
            allModules = dict(sysModules, **globalModules)
            allKeys = list(set(globals().keys() + sys.modules.keys()))
            allKeysSorted = [x for x in sorted(set(allKeys))]

            if searchString == '':
                matching = []
                for x in allModules:
                    if x.startswith(searchString):
                        matching.append(x)
                return matching
            else:
                try:
                    if searchString in sys.modules:
                        return dir(sys.modules['%s' % searchString])
                    elif searchString in globals():
                        return dir(globals()['%s' % searchString])
                    else:
                        return []
                except:
                    return None

        # if a tabbed item is predefined swap it out with it's defined class
        tokenSplit = token.split('.')[0]
        if tokenSplit in swapDict:
            completerText = token.replace(tokenSplit + '.', swapDict[tokenSplit])
        else:
            completerText = token

        # print completerText

        # Get text before last dot
        moduleSearchString = '.'.join(completerText.split('.')[:-1])

        # Get text after last dot
        fragmentSearchString = completerText.split('.')[-1] if completerText.split('.')[
                                                                   -1] != moduleSearchString else ''

        # Get all the modules that match module search string
        allModules = findModules(moduleSearchString)

        # If no modules found, do a dir
        if not allModules:
            if len(moduleSearchString.split('.')) == 1:
                matchedModules = []
            else:
                try:
                    trimmedModuleSearchString = '.'.join(moduleSearchString.split('.')[:-1])

                    matchedModules = [x for x in dir(getattr(sys.modules[trimmedModuleSearchString],
                                                             moduleSearchString.split('.')[-1])) if
                                      '__' not in x and x.startswith(fragmentSearchString)]
                except:
                    matchedModules = []
        else:
            matchedModules = [x for x in allModules if
                              '__' not in x and x.startswith(fragmentSearchString)]

        # If no modules were found, do a dir on the actual object using eval()
        if not matchedModules:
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
                has_brackets = ')' in moduleSearchString or ']' in moduleSearchString
                foundPythonObject = None
                if not has_brackets:
                    try:
                        foundPythonObject = eval("mod.%s" % moduleSearchString)
                    except (AttributeError, SyntaxError):
                        pass
                    if foundPythonObject:
                        matchedModules = [x for x in dir(foundPythonObject) if
                                          '__' not in x and x.startswith(fragmentSearchString)]

        return matchedModules

    def completeTokenUnderCursor(self, token):

        # Clean token
        token = token.lstrip().rstrip()

        completionList = self.completionsForToken(token)
        # print completionList[0]
        # completionList.append('pointObj')
        if len(completionList) == 0:
            return

        # Set model for _completer to completion list
        self._completer.model().setStringList(completionList)

        # Set the prefix
        self._completer.setCompletionPrefix(token)

        # Check if we need to make it visible
        if self._completer.popup().isVisible():
            rect = self.cursorRect()
            rect.setWidth(self._completer.popup().sizeHintForColumn(
                0) + self._completer.popup().verticalScrollBar().sizeHint().width())
            self._completer.complete(rect)
            return

        # Make it visible
        if len(completionList) == 1:
            self.insertCompletion(completionList[0])
        else:
            rect = self.cursorRect()
            rect.setWidth(self._completer.popup().sizeHintForColumn(
                0) + self._completer.popup().verticalScrollBar().sizeHint().width())
            self._completer.complete(rect)

        return

    def insertCompletion(self, completion):
        if completion:
            token = self._completer.completionPrefix()
            if len(token.split('.')) == 0:
                tokenFragment = token
            else:
                tokenFragment = token.split('.')[-1]

            textToInsert = completion[len(tokenFragment):]
            tc = self.textCursor()
            tc.insertText(textToInsert)
        return

    def completerHighlightChanged(self, highlighted):
        self._currentCompletion = highlighted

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
            'pointObj', 'polyObj', 'mapObj', 'meshObj', 'meshList',
            'curveList', 'userChannels', 'particleList', 'Time',
            'pointVisitorObj', 'polyVisitorObj', 'mapVisitorObj',
            'visitorObj', 'Vector3', 'mode', 'scene',
            'MOP_Ident', 'MOP_Item', 'falloffList', 'utils'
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
        return PySide.QtCore.QSize(self._scriptInputWidget.lineNumberAreaWidth(), 0)

    def paintEvent(self, event) :
        self._scriptInputWidget.lineNumberAreaPaintEvent(event)
        return
