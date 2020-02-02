#!/usr/bin/env python
import os
import traceback, time, re, zipfile
import modo, lx, lxifc, sys
import lxu.select, lxu.command
from PySide import QtGui
from PySide.QtCore import Qt
from pyMop_helpers import dir_walk
from pyMopEditor import *

PLATFORM = sys.platform
SERVER_NAME = "PythonMeshOpEditor"


def GetMainWindow():
    """ Hacky method to loop over all QT windows and pick the main window to set as a parent.

    Returns:
        QMainWindow: MODO's core window
    """
    # Get all widgets that do not have parents
    tops = QtGui.QApplication.topLevelWidgets()

    # Iterate over each top level widget and return the one that matches modo's main window title.
    for top in tops:
        # Double check to make sure there is no parent.
        if top.parentWidget() is None:
            # Get the windows title to compare against.
            name = top.windowTitle()
            if '- modo' in name.lower():
                # High chance this is the main modo window so lets return it.
                return top


class pyModHelpGUI(QtGui.QMainWindow):
    """ The help window that will open when the user selects Help>Syntax in the menubar of the
        editor window.
    """
    def __init__(self, parent=None):
        super(pyModHelpGUI, self).__init__(parent)
        self.helpText = ""

        EditorBase = QtGui.QWidget()
        self.setWindowTitle("PyMOp Help")
        self.setCentralWidget(EditorBase)
        EditorLayout = QtGui.QVBoxLayout()
        EditorLayout.setContentsMargins(4, 4, 4, 4)
        EditorLayout.setSpacing(2)

        style = """QPlainTextEdit{ background-color: #293134; font: 9pt; font-family: Consolas, Arial, monospace; color: rgb(200, 200, 200) }"""

        # Make input widget and set focus
        self.TextEdit = QtGui.QPlainTextEdit()
        self.TextEdit.setSizePolicy(PySide.QtGui.QSizePolicy.Expanding,
                                    PySide.QtGui.QSizePolicy.Expanding)
        self.TextEdit.setTabStopWidth(28)
        self.TextEdit.setUndoRedoEnabled(True)
        self.TextEdit.setFocusPolicy(PySide.QtCore.Qt.StrongFocus)
        self.TextEdit.setFocus(PySide.QtCore.Qt.OtherFocusReason)
        self.TextEdit.setWordWrapMode(QtGui.QTextOption.NoWrap)  # WordWrap
        self.TextDocument = self.TextEdit.document()
        self.TextEdit.setStyleSheet(style)
        self.TextEdit.setReadOnly(True)

        self.getHelp()
        self.TextDocument.setPlainText(self.helpText)

        self.highlighterInput = PythonHighlighter(self.TextDocument, parent=self.TextEdit)

        EditorLayout.addWidget(self.TextEdit)
        EditorBase.setLayout(EditorLayout)

        # Move to top
        self.TextEdit.moveCursor(QtGui.QTextCursor.End)
        cursor = QtGui.QTextCursor(self.TextEdit.document().findBlockByLineNumber(0))
        self.TextEdit.setTextCursor(cursor)
        self.TextEdit.moveCursor(QtGui.QTextCursor.Start)

        self.move(500, 200)
        self.resize(500, 500)

        self.show()

    def getHelp(self):
        # pyMopFile  = __file__
        pyMopFile = os.path.abspath(__file__)
        helpFile = dir_walk(pyMopFile, 1, ["help", "help.txt"])
        with open(helpFile, 'r') as hlpFile:
            self.helpText = hlpFile.read()


class pyModEditorGUI(QtGui.QMainWindow):

    def __init__(self, MOP_Item, parent=None):
        super(pyModEditorGUI, self).__init__(parent)
        self.parent = parent
        # Get folders
        pyMopFile = os.path.abspath(__file__)
        self.exampleFolder = dir_walk(pyMopFile, 1, 'examples')
        self.iconFolder = dir_walk(pyMopFile, 1, 'icons')
        # Initialize self attributes
        self.exampleList = None

        # Color Modifications
        self.StyleModified = 'QPlainTextEdit{ border: 1px solid rgb(253,94,65) ;}'
        self.StyleSaved = 'QPlainTextEdit{ border: 1px solid rgb(0,255,127) ;}'
        self.StyleLoad = 'QPlainTextEdit{ border: 1px solid rgb(0,127,255) ;}'
        self.initText = """# python"""
        self.MOP_Item = MOP_Item

        if not MOP_Item.hasTag('ERRO'):
            tagErrorID = lxu.lxID4('ERRO')
            tagError = lx.object.StringTag(MOP_Item)
            tagError.Set(tagErrorID, str(0))
            self.errorTagLine = 0
        else:
            self.errorTagLine = int(MOP_Item.readTag('ERRO'))

        if not MOP_Item.hasTag('DESC'):  # Tag: CODE
            tagID = lxu.lxID4('DESC')
            tag = lx.object.StringTag(MOP_Item)
            tag.Set(tagID, '')
            cmd = ''
        else:
            cmd = MOP_Item.readTag('DESC')

        self.init = 0

        if cmd == '':
            noteText = self.initText
            colorSheet = self.StyleLoad
            self.init = True
        else:  # :active
            noteText = cmd
            self.initText = cmd
            colorSheet = self.StyleSaved
            self.init = False

        EditorBase = QtGui.QWidget()
        self.setWindowTitle('PyMOp Editor: ' + self.MOP_Item.name)
        self.setCentralWidget(EditorBase)
        EditorLayout = QtGui.QVBoxLayout()
        EditorLayout.setContentsMargins(2, 0, 2, 2)
        EditorLayout.setSpacing(2)

        # Make input widget and set focus
        self.TextEdit = ScriptInputWidget(self, self)
        self.TextEdit.setTabStopWidth(28)
        self.TextEdit.setUndoRedoEnabled(True)
        self.TextEdit.setFocusPolicy(PySide.QtCore.Qt.StrongFocus)
        self.TextEdit.setFocus(PySide.QtCore.Qt.OtherFocusReason)
        self.TextEdit.setWordWrapMode(QtGui.QTextOption.NoWrap)
        self.TextDocument = self.TextEdit.document()
        self.TextDocument.setPlainText(noteText)
        self.TextEdit._errorLine = self.errorTagLine

        self.highlighterInput = PythonHighlighter(self.TextDocument, parent=self.TextEdit)
        self.TextEdit.highlightErrorLine()
        # Menu
        menuBar = self.buildMenu()

        self.setMenuBar(menuBar)

        EditorLayout.addWidget(self.TextEdit)
        EditorBase.setLayout(EditorLayout)

        # Widget for user input
        self.InputWidget = QtGui.QWidget()

        # Make sure scrolling is not at the bottom
        self.TextEdit.moveCursor(QtGui.QTextCursor.End)
        cursor = QtGui.QTextCursor(self.TextEdit.document().findBlockByLineNumber(0))
        self.TextEdit.setTextCursor(cursor)
        self.TextEdit.moveCursor(QtGui.QTextCursor.Start)
        self.TextEdit.setStyleSheet(colorSheet)

        # Position window
        self.move(500, 200)
        self.resize(500, 500)

        # Mac Specific for Menu
        self.menuBar.setNativeMenuBar(False)
        # Display the window
        self.show()

    def getExamples(self):
        # return the directories in the examples folder

        if os.path.isdir(self.exampleFolder):
            exDirList = os.listdir(self.exampleFolder)
            # Check to see if example is a directory
            self.exampleList = [x for x in exDirList if
                                (os.path.isdir(os.path.join(self.exampleFolder, x)))]

        return self.exampleList

    @staticmethod
    def _print(test_edit):
        print repr(test_edit.toPlainText())

    @staticmethod
    def setStatus(test_edit, status):
        if status == 'Edited':
            pass
        elif status == 'Saved':
            pass

    def clearText(self):
        self.TextDocument.setPlainText('')

    def showSyntaxWindow(self):
        pyModHelpGUI(self.parent)

    def changedText(self):
        if self.init:
            if self.TextDocument.toPlainText() == self.initText:
                self.TextEdit.setStyleSheet(self.StyleLoad)
            else:
                self.TextEdit.setStyleSheet(self.StyleModified)
        else:
            self.TextEdit.setStyleSheet(self.StyleSaved)
            self.init = True

    def setLineWrap(self):
        if self.lineWrapAction.isChecked():
            self.TextEdit.setWordWrapMode(QtGui.QTextOption.WordWrap)
        else:
            self.TextEdit.setWordWrapMode(QtGui.QTextOption.NoWrap)

    def showTabsSpaces(self):
        # Get the current document options
        option = self.TextDocument.defaultTextOption()

        if self.tabsSpacesAction.isChecked():
            # Add tabs flag to existing flags
            option.setFlags(option.flags() | QtGui.QTextOption.ShowTabsAndSpaces)
            self.TextDocument.setDefaultTextOption(option)
        else:
            # remove tabs flag from existing flags using & ~
            option.setFlags(option.flags() & ~QtGui.QTextOption.ShowTabsAndSpaces)
            self.TextDocument.setDefaultTextOption(option)

    @staticmethod
    def updatePyMop():
        scene = modo.Scene()
        # scene.EvalModReset('modini.pyMeshOp')
        scene.EvalModInvalidate('modini.pyMeshOp')

    @staticmethod
    def MakeIndex(folder, files, message):
        # Header
        tmp = '<?xml version="1.0" encoding="utf-8"?>'
        # Modo 10+
        tmp += '\n<package version="1000">'
        # No need to restart
        tmp += '\n\t<kit name="pythonMeshOp" restart="NO">'
        # For each file add target
        for i in files:
            tmp += ('\n\t\t<source target="pythonMeshOp/examples/%s/%s">%s</source>' % (
            folder, i, i))
        tmp += ('\n\t</kit>\n\t<message button="Help">%s</message>\n</package>' % (message))
        # Return Text
        return tmp

    def exportPackage(self, type='code'):

        if type == 'example':
            examples = os.listdir(self.exampleFolder)
            selExample, okToSave = QtGui.QInputDialog.getItem(self.InputWidget, "Export Example",
                                                              "Select Example", examples,
                                                              editable=False)
            print selExample
            if okToSave:
                lpkPath = modo.dialogs.customFile('fileSave', 'Export PyMop Package',
                                                  ['Package', 'Zip'], ['Package File', 'Zip File'],
                                                  ext=['lpk', 'zip'])
                print lpkPath
                if lpkPath:
                    exFilesList = []
                    exFileApp = exFilesList.append
                    exFilePaths = []
                    exFilePathsApp = exFilePaths.append

                    exDirectory = os.path.join(self.exampleFolder, selExample)

                    lpkName = lpkPath.split('\\')[-1].split('.')[0]
                    lpkDir = lpkPath.split(lpkName)[0]
                    # exStartDir = lpkDir.split('examples')[0]
                    # Get All Files/Folders in example
                    for exRoot, exDirs, exFiles in os.walk(exDirectory):
                        for name in exFiles:
                            # namePath = os.path.join(exRoot, name)
                            namePath = os.path.join(exRoot, name)
                            print namePath
                            exFilePathsApp(namePath)
                            # Add file and replace \ characters with / for index.xml
                            if PLATFORM == 'darwin':
                                exFileApp(
                                    namePath.split('examples/' + selExample + '/')[1].replace('\\',
                                                                                              '/'))
                            else:
                                exFileApp(
                                    namePath.split('examples\\' + selExample + '\\')[1].replace(
                                        '\\', '/'))

                    # Generate Index Data
                    indexData = self.MakeIndex(selExample, exFilesList,
                                               'Package will be available after you re-open the pyMop Editor.')

                    with zipfile.ZipFile(lpkPath, mode='w',
                                         compression=zipfile.ZIP_DEFLATED) as lpk:
                        lpk.writestr("index.xml", indexData)
                        for i, file in enumerate(exFilePaths):
                            print file
                            lpk.write(file, exFilesList[i])

        else:
            # get user input
            lpkPath = modo.dialogs.customFile('fileSave', 'Export PyMop Package',
                                              ['Package', 'Zip'], ['Package File', 'Zip File'],
                                              ext=['lpk', 'zip'])
            if lpkPath:
                lpkName = lpkPath.split('\\')[-1].split('.')[0]
                lpkDir = lpkPath.split(lpkName)[0]

                if type == 'code':
                    indexData = self.MakeIndex(lpkName, [lpkName + ".py"],
                                               'Package will be available after you re-open the pyMop Editor.')
                    # Write Package
                    with zipfile.ZipFile(lpkPath, mode='w',
                                         compression=zipfile.ZIP_DEFLATED) as lpk:
                        lpk.writestr("index.xml", indexData)
                        lpk.writestr(lpkName + ".py", self.TextDocument.toPlainText())

                elif type == 'scene':
                    # Generate Index Data
                    indexData = self.MakeIndex(lpkName, [lpkName + ".py", lpkName + '.lxo'],
                                               'Package will be available after you re-open the pyMop Editor.')
                    # Save Scene
                    sceneFile = os.path.join(lpkDir, (lpkName + '.lxo'))
                    lx.eval('scene.saveAs "%s" $LXOB false' % sceneFile)
                    # Write Package
                    with zipfile.ZipFile(lpkPath, mode='w',
                                         compression=zipfile.ZIP_DEFLATED) as lpk:
                        lpk.writestr("index.xml", indexData)
                        lpk.writestr(lpkName + ".py", self.TextDocument.toPlainText())
                        lpk.write(sceneFile, lpkName + '.lxo')
                    # Delete Temp Scene File
                    os.remove(sceneFile)

    def saveExample(self, type='code'):
        # get user input
        name, okToSave = QtGui.QInputDialog.getText(self.InputWidget, "Save Example",
                                                    "Example Name:")

        if okToSave:

            # Get Code from document
            code = self.TextDocument.toPlainText()
            exampleDir = os.path.join(self.exampleFolder, name)
            exExists = os.path.exists(exampleDir)

            if not exExists:
                os.makedirs(exampleDir)

            if type == 'code':
                # Save Code
                codeFile = os.path.join(exampleDir, (name + '.py'))
                with open(codeFile, 'w') as exCode:
                    exCode.write(code)

            elif type == 'scene':
                # Save Code
                codeFile = os.path.join(exampleDir, (name + '.py'))
                with open(codeFile, 'w') as exCode:
                    exCode.write(code)
                # Save Scene
                sceneFile = os.path.join(exampleDir, (name + '.lxo'))
                lx.eval('scene.saveAs "%s" $LXOB false' % sceneFile)

    def loadExample(self, example, type='code'):
        # get file path
        exampleFile = os.path.join(self.exampleFolder, example)

        if type == 'code':
            # read in text data
            with open(exampleFile, 'r') as exFile:
                exampleCode = exFile.read()

            self.TextDocument.setPlainText(exampleCode)
        elif type == 'scene':
            lx.eval("scene.open filename:{%s} normal" % exampleFile)

    def saveCode(self, note):
        code = note.toPlainText()
        lx.eval(SERVER_NAME + '.SetCode ' + self.MOP_Item.id + ' {' + code + '}')

        self.TextEdit.setStyleSheet(self.StyleSaved)

    def buildMenu(self):
        self.menuBar = QtGui.QMenuBar()
        self.menuBar.setContentsMargins(0, 0, 0, 0)
        # Mas Specific for menu
        self.menuBar.setNativeMenuBar(True)
        self.menuDict = {}
        # File
        self.menuFile = QtGui.QMenu('File')
        self.saveAction = QtGui.QAction('Apply Code', self.menuBar, checkable=False)
        # File > Export Package
        self.menuFileExport = QtGui.QMenu('Export Package')
        self.packCodeAction = QtGui.QAction('Export Code Package', self.menuBar, checkable=False)
        self.packSceneAction = QtGui.QAction('Export Scene Package', self.menuBar, checkable=False)
        self.packExampleAction = QtGui.QAction('Export Example Package', self.menuBar,
                                               checkable=False)
        # File > Save Example
        self.menuFileSave = QtGui.QMenu('Save Example')
        self.exportCodeAction = QtGui.QAction('Save Code as Example', self.menuBar, checkable=False)
        self.exportSceneAction = QtGui.QAction('Save Scene as Example', self.menuBar,
                                               checkable=False)
        # File
        self.clearAction = QtGui.QAction('Clear Editor', self.menuBar, checkable=False)

        # File Add Actions
        for menuType, menuItem, other in [['A', self.saveAction, []],
                                      ['M', self.menuFileExport,
                                       [self.packCodeAction, self.packSceneAction,
                                        self.packExampleAction]],
                                      ['M', self.menuFileSave,
                                       [self.exportCodeAction, self.exportSceneAction]],
                                      ['A', self.clearAction, []]]:
            if menuType == 'M':
                self.menuFile.addMenu(menuItem)
                for action in other:
                    menuItem.addAction(action)
            if menuType == 'A':
                self.menuFile.addAction(menuItem)

        self.saveAction.setShortcut(QtGui.QKeySequence(Qt.CTRL + Qt.Key_S))

        # Edit
        self.menuEdit = QtGui.QMenu('Edit')
        self.lineWrapAction = QtGui.QAction('Line Wrap', self.menuBar, checkable=True)
        self.tabsSpacesAction = QtGui.QAction('Show tabs', self.menuBar, checkable=True)
        self.chanUpdateAction = QtGui.QAction('Update User Channels', self.menuBar, checkable=False)
        for action in [self.lineWrapAction, self.tabsSpacesAction, self.chanUpdateAction]:
            self.menuEdit.addAction(action)

        # Init Icons
        MODO_ico_Path = os.path.join(self.iconFolder, "MODO_16.png")
        MODO_ico = QtGui.QIcon(MODO_ico_Path)
        pyMop_ico_Path = os.path.join(self.iconFolder, "pyMop_13.png")
        pyMop_ico = QtGui.QIcon(pyMop_ico_Path)
        pySyntax_ico_Path = os.path.join(self.iconFolder, "Python_Icon.png")
        pySyntax_ico = QtGui.QIcon(pySyntax_ico_Path)
        pySave_ico_Path = os.path.join(self.iconFolder, "pyMop_Save.png")
        pySave_ico = QtGui.QIcon(pySave_ico_Path)

        # set icons
        self.saveAction.setIcon(pySave_ico)

        # Get Examples
        self.exampleList = self.getExamples()

        self.menuExample = QtGui.QMenu('Examples')
        # Loop though Examples and add to menu
        for exName in self.exampleList:
            # Check Directory
            exDirList = os.listdir(os.path.join(self.exampleFolder, exName))
            # Create Sub Menu
            exMenu = QtGui.QMenu(exName)
            # check for code
            for exFile in exDirList:
                # Check if file is a .py or .txt
                if exFile.lower().endswith(('.py', '.txt')):
                    # Build Code Actions
                    self.menuDict[exName + '_Code'] = QtGui.QAction('Replace Code: ' + exFile,
                                                                    self.menuBar, icon=pyMop_ico,
                                                                    checkable=False)
                    self.menuDict[exName + '_Code'].triggered.connect(
                        lambda example=os.path.join(exName, exFile): self.loadExample(example,
                                                                                      'code'))
                    exMenu.addAction(self.menuDict[exName + '_Code'])
                elif exFile.lower().endswith('.lxo'):
                    # Build Code Actions
                    self.menuDict[exName + '_Scene'] = QtGui.QAction('Open Scene: ' + exFile,
                                                                     self.menuBar, icon=MODO_ico,
                                                                     checkable=False)
                    self.menuDict[exName + '_Scene'].triggered.connect(
                        lambda example=os.path.join(exName, exFile): self.loadExample(example,
                                                                                      'scene'))
                    exMenu.addAction(self.menuDict[exName + '_Scene'])
                elif exFile.lower().endswith('.png'):
                    # add icon
                    example_ico_Path = os.path.join(self.exampleFolder, exName, exFile)
                    example_ico = QtGui.QIcon(example_ico_Path)
                    exMenu.setIcon(example_ico)
                    # print example_ico_Path

            self.menuExample.addMenu(exMenu)

        # Help
        self.menuHelp = QtGui.QMenu('Help')
        self.syntaxAction = QtGui.QAction('Syntax', self.menuBar, icon=pySyntax_ico,
                                          checkable=False)
        for action in [self.syntaxAction]:
            self.menuHelp.addAction(action)

        # Add items to menu bar
        for menu_item in [self.menuFile, self.menuEdit, self.menuExample, self.menuHelp]:
            self.menuBar.addMenu(menu_item)

        # set menu actions
        self.TextEdit.textChanged.connect(lambda: self.changedText())
        self.clearAction.triggered.connect(lambda: self.clearText())
        self.saveAction.triggered.connect(lambda: self.saveCode(self.TextDocument))
        self.lineWrapAction.triggered.connect(lambda: self.setLineWrap())
        self.tabsSpacesAction.triggered.connect(lambda: self.showTabsSpaces())
        self.chanUpdateAction.triggered.connect(lambda: self.updatePyMop())
        self.syntaxAction.triggered.connect(lambda: self.showSyntaxWindow())

        self.exportCodeAction.triggered.connect(lambda: self.saveExample('code'))
        self.exportSceneAction.triggered.connect(lambda: self.saveExample('scene'))
        self.packCodeAction.triggered.connect(lambda: self.exportPackage('code'))
        self.packSceneAction.triggered.connect(lambda: self.exportPackage('scene'))
        self.packExampleAction.triggered.connect(lambda: self.exportPackage('example'))

        return self.menuBar


class PyMopEditorCommand(lxu.command.BasicCommand):
    """ Basic command that will open the editor window
    """
    def __init__(self):
        lxu.command.BasicCommand.__init__(self)

    def cm_Flags(self):
        return lx.symbol.fCMD_QUIET

    def basicEnable(self, msg):
        return True

    def basic_Execute(self, msg, flags):
        # Get the active scene
        scene = modo.Scene()
        # Select the last selected item of pyMeshOp type
        pyMop = scene.selectedByType("modini.pyMeshOp")[-1]
        # Find modo's main window (Windows specific?)
        modoMain = GetMainWindow()

        # Check to see if windows already exists
        tops = PySide.QtGui.QApplication.topLevelWidgets()
        for top in tops:
            # Find the correct window
            if top.windowTitle() == "PyMOp Editor: " + pyMop.name:
                # close window so that we can create a fresh one
                top.close()

        # Create a new editor
        window = pyModEditorGUI(pyMop, modoMain)


class ResetPyMopColors(lxu.command.BasicCommand):
    """ Basic command that will set the editors colors back to default
    """
    def __init__ (self):
        lxu.command.BasicCommand.__init__(self)

    def cm_Flags (self):
        return lx.symbol.fCMD_MODEL | lx.symbol.fCMD_UNDO

    def basicEnable (self, msg):
        return True

    def basic_Execute(self, msg, flags):
        lx.command("user.value", name="pyMop.Keyword", value="0.5765 0.7804 0.3882")
        lx.command("user.value", name="pyMop.operator", value="0.9098 0.8863 0.7176")
        lx.command("user.value", name="pyMop.brace", value="0.9098 0.8863 0.7177")
        lx.command("user.value", name="pyMop.def", value="0.4039 0.549 0.6941")
        lx.command("user.value", name="pyMop.class", value="0.6275 0.5098 0.7412")
        lx.command("user.value", name="pyMop.string", value="0.9255 0.4628 0.0")
        lx.command("user.value", name="pyMop.string2", value="0.4 0.4549 0.4824")
        lx.command("user.value", name="pyMop.comment", value="0.4 0.4549 0.4824")
        lx.command("user.value", name="pyMop.self", value="0.4 0.851 0.9373")
        lx.command("user.value", name="pyMop.predef", value="0.4 0.851 0.9373")
        lx.command("user.value", name="pyMop.numbers", value="1.0 0.8039 0.1333")


class SetPythonCode(lxu.command.BasicCommand):
    """ Basic command that sets the error line on the given node
    """
    def __init__(self):
        lxu.command.BasicCommand.__init__(self)

        self.dyna_Add('meshOpID', lx.symbol.sTYPE_STRING)
        self.dyna_Add('pythonCode', lx.symbol.sTYPE_STRING)

    def cm_Flags(self):
        return lx.symbol.fCMD_MODEL | lx.symbol.fCMD_UNDO

    def basicEnable(self, msg):
        return True

    def basic_Execute(self, msg, flags):

        if self.dyna_IsSet(0) and self.dyna_IsSet(1):
            itemID = self.dyna_String(0, 0)
            code = self.dyna_String(1, 0)

            scene = modo.Scene()
            item = modo.Item(itemID)

            # Add the code to the DESC tag
            tagID = lxu.lxID4('DESC')
            tag = lx.object.StringTag(item)
            tag.Set(tagID, code)

            # update MeshOp
            pyChannel = item.channel("pythonExecute")
            if pyChannel.get() == 1:
                pyChannel.set(False)
                pyChannel.set(True)


class SetErrorLine(lxu.command.BasicCommand):

    def __init__(self):
        lxu.command.BasicCommand.__init__(self)

        self.dyna_Add("meshOpID", lx.symbol.sTYPE_STRING)
        self.dyna_Add("lineID", lx.symbol.sTYPE_STRING)

    def cd_Flags(self):
        return lx.symbol.fCMD_QUIET

    def basi_Enable(self, msg):
        return True

    def basic_Execute(self, msg, flags):

        if self.dyna_IsSet(0) and self.dyna_IsSet(1):
            itemID = self.dyna_String(0, 0)
            line = self.dyna_String(1, 0)

            item = modo.Item(itemID)
            editor = None

            tagErrorID = lxu.lxID4("ERRO")
            tagError = lx.object.StringTag(item)
            tagError.Set(tagErrorID, line)

            itemName = modo.Item(itemID).name
            tops = PySide.QtGui.QApplication.topLevelWidgets()
            for top in tops:
                if top.windowTitle() == "PyMOp Editor: " + itemName:
                    child = top.children()[2]
                    childCnt = len(child.children())
                    if childCnt > 1:
                        editor = child.children()[1]
                    elif childCnt == 1:
                        editor = child.children()[0]
                    if childCnt >= 1:
                        editor._errorLine = int(line)
                        editor.highlightErrorLine()


lx.bless(PyMopEditorCommand, SERVER_NAME)
lx.bless(SetPythonCode, (SERVER_NAME+'.SetCode'))
lx.bless(SetErrorLine, (SERVER_NAME+'.SetLine'))
lx.bless(ResetPyMopColors, (SERVER_NAME+'.ResetColor'))
