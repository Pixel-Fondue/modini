#!/usr/bin/env python
import os
import traceback, time, re, zipfile
import modo, lx, lxifc, sys
import lxu.select, lxu.command
from PySide import QtGui
from PySide.QtCore import Qt
from pyMop_helpers import dir_walk, check_tags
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

        style = """QPlainTextEdit{ background-color: #293134; 
                                   font: 9pt; 
                                   font-family: Consolas, Arial, monospace; 
                                   color: rgb(200, 200, 200); } """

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
        """ Method to get and read the help file.

        Returns:
            None
        """
        pyMopFile = os.path.abspath(__file__)
        helpFile = dir_walk(pyMopFile, 1, ("help", "help.txt"))
        with open(helpFile, 'r') as hlpFile:
            self.helpText = hlpFile.read()


class pyModEditorGUI(QtGui.QMainWindow):

    def __init__(self, mop_item, parent=None):
        super(pyModEditorGUI, self).__init__(parent)
        self.parent = parent
        # Get folders
        pyMopFile = os.path.abspath(__file__)
        self.exampleFolder = dir_walk(pyMopFile, 1, "examples")
        self.iconFolder = dir_walk(pyMopFile, 1, "icons")

        # Initialize self attributes
        self.exampleList = None
        self.menu_bar = None
        self.menu_file = None
        self.menuEdit = None
        self.menuExample = None
        self.menuHelp = None
        self.menu_file_export = None
        self.menu_file_save = None
        self.action_line_wrap = None
        self.action_tabs_spaces = None

        # Color Modifications
        self.StyleModified = "QPlainTextEdit{ border: 1px solid rgb(253,94,65) ;}"
        self.StyleSaved = "QPlainTextEdit{ border: 1px solid rgb(0,255,127) ;}"
        self.StyleLoad = "QPlainTextEdit{ border: 1px solid rgb(0,127,255) ;}"
        self.initText = """# python"""
        self.code = self.initText
        self.MOP_Item = mop_item

        # Check to see if the tags exist on the node
        check_tags(self.MOP_Item)

        cmd = self.MOP_Item.readTag("DESC")
        self.errorTagLine = int(self.MOP_Item.readTag("ERRO"))

        self.init = 0

        if cmd == "":
            colorSheet = self.StyleLoad
            self.init = True
        else:  # :active
            self.code = cmd
            self.initText = cmd
            colorSheet = self.StyleSaved
            self.init = False

        EditorBase = QtGui.QWidget()
        self.setWindowTitle("PyMOp Editor: " + self.MOP_Item.name)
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
        self.TextDocument.setPlainText(self.code)
        self.TextEdit._errorLine = self.errorTagLine

        self.highlighterInput = PythonHighlighter(self.TextDocument, parent=self.TextEdit)
        self.TextEdit.highlightErrorLine()

        # Generate the Menu
        self.buildMenu()
        self.setMenuBar(self.menu_bar)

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
        self.menu_bar.setNativeMenuBar(False)
        # Display the window
        self.show()

    def getExamples(self):
        """ Method the get a list of all examples in the example folder.
        """
        # return the directories in the examples folder
        if os.path.isdir(self.exampleFolder):
            exDirList = os.listdir(self.exampleFolder)
            # Check to see if example is a directory
            self.exampleList = [x for x in exDirList if
                                (os.path.isdir(os.path.join(self.exampleFolder, x)))]

    @staticmethod
    def _print(test_edit):
        """ Method to print the code from the QPlainTextEdit widget

        Args:
            test_edit (QPlainTextEdit): The widget to dump text from.

        Returns:
            None
        """
        lx.out(repr(test_edit.toPlainText()))

    @staticmethod
    def setStatus(test_edit, status):
        if status == "Edited":
            pass
        elif status == "Saved":
            pass

    def clearText(self):
        """ Method to clear the text out of the TextDocument.

        Returns:
            None
        """
        self.TextDocument.setPlainText("")

    def showSyntaxWindow(self):
        """ Method to open the Help window.

        Returns:
            None
        """
        pyModHelpGUI(self.parent)

    def changedText(self):
        """ Method to update the outline of the TextDocument to show if the document has been
            edited since the last save.

        Returns:
            None
        """
        if self.init:
            if self.TextDocument.toPlainText() == self.initText:
                self.TextEdit.setStyleSheet(self.StyleLoad)
            else:
                self.TextEdit.setStyleSheet(self.StyleModified)
        else:
            self.TextEdit.setStyleSheet(self.StyleSaved)
            self.init = True

    def setLineWrap(self):
        """ Method to toggle Word wrap on the TextDocument.

        Returns:
            None
        """
        if self.action_line_wrap.isChecked():
            self.TextEdit.setWordWrapMode(QtGui.QTextOption.WordWrap)
        else:
            self.TextEdit.setWordWrapMode(QtGui.QTextOption.NoWrap)

    def showTabsSpaces(self):
        """ Method to toggle the visibility of tabs and spaces.

        Returns:
            None
        """
        # Get the current document options
        option = self.TextDocument.defaultTextOption()

        if self.action_tabs_spaces.isChecked():
            # Add tabs flag to existing flags
            option.setFlags(option.flags() | QtGui.QTextOption.ShowTabsAndSpaces)
            self.TextDocument.setDefaultTextOption(option)
        else:
            # remove tabs flag from existing flags using & ~
            option.setFlags(option.flags() & ~QtGui.QTextOption.ShowTabsAndSpaces)
            self.TextDocument.setDefaultTextOption(option)

    @staticmethod
    def updatePyMop():
        """ Method to force an update to all pyMop items.

        Returns:
            None
        """
        scene = modo.Scene()
        # scene.EvalModReset('modini.pyMeshOp')
        scene.EvalModInvalidate("modini.pyMeshOp")

    @staticmethod
    def MakeIndex(folder, files, message):
        """ Method to generate the body of an index.xml for packaging example files.

        Args:
            folder (str): The name of the folder.
            files (list(str)): List of files in the folder.
            message (str): The message to display to the user after installing the lpk.

        Returns:
            xml (str): the generated index.xml template.
        """
        # Header
        xml = '<?xml version="1.0" encoding="utf-8"?>'
        # Modo 10+
        xml += '\n<package version="1000">'
        # No need to restart
        xml += '\n\t<kit name="pythonMeshOp" restart="NO">'
        # For each file add target
        for file_name in files:
            xml += ('\n\t\t<source target="pythonMeshOp/examples/%s/%s">%s</source>' % (
                folder, file_name, file_name))
        xml += ('\n\t</kit>\n\t<message button="Help">%s</message>\n</package>' % message)
        # Return Text
        return xml

    def exportPackage(self, export_type="code"):
        """ Method to export an example as a .lxp file.

        Args:
            export_type (str): The type of export to do (code, example)

        Returns:
            None
        """
        if export_type == "example":
            examples = os.listdir(self.exampleFolder)
            # Ask the user where the example files are
            selExample, okToSave = QtGui.QInputDialog.getItem(self.InputWidget, "Export Example",
                                                              "Select Example", examples,
                                                              editable=False)
            lx.out(selExample)
            if okToSave:
                # If the user has selected an example, ask where to save the .lpk file.
                lpkPath = modo.dialogs.customFile("fileSave", "Export PyMop Package",
                                                  ("Package", "Zip"), ("Package File", "Zip File"),
                                                  ext=("lpk", "zip"))
                lx.out(lpkPath)
                if lpkPath:
                    # If the user has chosen an export path, lets generate the lpk

                    exFilesList = []
                    exFileApp = exFilesList.append
                    exFilePaths = []
                    exFilePathsApp = exFilePaths.append

                    exDirectory = os.path.join(self.exampleFolder, selExample)
                    exSep = os.path.join("examples", selExample) + os.path.sep

                    # Get All Files/Folders in example
                    for exRoot, exDirs, exFiles in os.walk(exDirectory):
                        for name in exFiles:
                            namePath = os.path.join(exRoot, name)
                            exFilePathsApp(namePath)
                            # Add file and replace any \ characters with / for index.xml format.
                            exFileApp(namePath.split(exSep)[1].replace("\\", "/"))

                    # Generate Index Data
                    install_msg = "Package will be available after you re-open the pyMop Editor."
                    indexData = self.MakeIndex(selExample, exFilesList, install_msg)

                    # Since an lpk file is just a zip file containing all files and an index.xml
                    # file. We will write our files directly to a zip file.
                    with zipfile.ZipFile(lpkPath, mode='w',
                                         compression=zipfile.ZIP_DEFLATED) as lpk:
                        # Write out the index.xml file so that the lpk knows how to unpack
                        lpk.writestr("index.xml", indexData)
                        # Iterate over each file that was in the example directory and write it into
                        # the zip file.
                        for index_id, exfile in enumerate(exFilePaths):
                            lx.out("Adding: ", exfile)
                            lpk.write(exfile, exFilesList[index_id])

        else:
            # If the user has selected an example, ask where to save the .lpk file.
            lpkPath = modo.dialogs.customFile("fileSave", "Export PyMop Package",
                                              ("Package", "Zip"), ("Package File", "Zip File"),
                                              ext=("lpk", "zip"))
            if lpkPath:

                lpkFile = os.path.basename(lpkPath)
                lpkName = os.path.splitext(lpkFile)[0]
                lpkCode = lpkName + ".py"
                lpkScene = lpkName + ".lxo"
                lpkDir = os.path.dirname(lpkFile)

                install_msg = "Package will be available after you re-open the pyMop Editor."

                if export_type == "code":
                    # Generate Index Data
                    indexData = self.MakeIndex(lpkName, lpkCode, install_msg)

                    # Write Package
                    with zipfile.ZipFile(lpkPath, mode='w',
                                         compression=zipfile.ZIP_DEFLATED) as lpk:
                        lpk.writestr("index.xml", indexData)
                        lpk.writestr(lpkName + ".py", self.TextDocument.toPlainText())

                elif export_type == "scene":
                    # Generate Index Data
                    indexData = self.MakeIndex(lpkName, (lpkCode, lpkScene), install_msg)

                    # Save Scene
                    sceneFile = os.path.join(lpkDir, lpkScene)
                    lx.command("scene.saveAs", filename=sceneFile, format="$LXOB", export=False)

                    # Since an lpk file is just a zip file containing all files and an index.xml
                    # file. We will write our files directly to a zip file.
                    with zipfile.ZipFile(lpkPath, mode="w",
                                         compression=zipfile.ZIP_DEFLATED) as lpk:
                        # Write out the index.xml file so that the lpk knows how to unpack
                        lpk.writestr("index.xml", indexData)
                        # Write out the code into a .py file
                        lpk.writestr(lpkCode, self.TextDocument.toPlainText())
                        # Write out the scene file
                        lpk.write(sceneFile, lpkScene)

                    # Delete Temp Scene File
                    os.remove(sceneFile)

    def saveExample(self, save_type="code"):
        """ Method to save an example to your examples directory.

        Args:
            save_type (str): The type of save to do (code, scene)

        Returns:
            None
        """
        # get user input
        name, okToSave = QtGui.QInputDialog.getText(self.InputWidget, "Save Example",
                                                    "Example Name:")
        # If the user has given a name to save the example as
        if okToSave:
            # Get Code from document
            code = self.TextDocument.toPlainText()
            exampleDir = os.path.join(self.exampleFolder, name)

            # Check to see if the directory exists and make it if it doesnt.
            exExists = os.path.exists(exampleDir)
            if not exExists:
                os.makedirs(exampleDir)

            if save_type == "code":
                # Save Code
                codeFile = os.path.join(exampleDir, (name + ".py"))
                with open(codeFile, 'w') as exCode:
                    exCode.write(code)

            elif save_type == "scene":
                # Save Code
                codeFile = os.path.join(exampleDir, (name + ".py"))
                with open(codeFile, "w") as exCode:
                    exCode.write(code)
                # Save Scene
                sceneFile = os.path.join(exampleDir, (name + ".lxo"))
                lx.command("scene.saveAs", filename=sceneFile, format="$LXOB", export=False)

    def loadExample(self, example, load_type="code"):
        """ Method to load an example into your current editor or scene.

        Args:
            example (str): The name of the example to load.
            load_type (str): The type of save to do (code, scene)

        Returns:
            None
        """
        # Get file path of the example
        exampleFile = os.path.join(self.exampleFolder, example)

        if load_type == "code":
            # read in text data
            with open(exampleFile, "r") as exFile:
                exampleCode = exFile.read()
            # Set the data into the editor
            self.TextDocument.setPlainText(exampleCode)

        elif load_type == "scene":
            # Open the example scene
            lx.command("scene.open", filename=exampleFile, mode="normal")

    def saveCode(self, note):
        """ Method to save the code onto the pyMop item

        Args:
            note (QPlainTextEdit): The editor to get the code from.

        Returns:
            None
        """
        lx.command(SERVER_NAME + ".SetCode", meshOpID=self.MOP_Item.id,
                   pythonCode=note.toPlainText())
        # Set the outline of the editor to show the code is saved.
        self.TextEdit.setStyleSheet(self.StyleSaved)

    def buildMenu(self):
        """ Method to handle the dynamic menu for all the examples in the directory.

        Returns:
            None
        """
        self.menu_bar = QtGui.QMenuBar()
        self.menu_bar.setContentsMargins(0, 0, 0, 0)

        # Mac Specific for menu. Since mac is goofy with menu bars we want to make sure that the
        # menu is ont eh window and not at the top of the monitor. Silly mac :)
        self.menu_bar.setNativeMenuBar(True)
        menu_dict = {}

        # File > Apply
        self.menu_file = QtGui.QMenu("File")
        action_save = QtGui.QAction("Apply Code", self.menu_bar, checkable=False)

        # File > Export Package
        self.menu_file_export = QtGui.QMenu("Export Package")
        action_pack_code = QtGui.QAction("Export Code Package", self.menu_bar, checkable=False)
        action_pack_scene = QtGui.QAction("Export Scene Package", self.menu_bar, checkable=False)
        action_pack_example = QtGui.QAction("Export Example Package", self.menu_bar,
                                            checkable=False)
        # File > Save Example
        self.menu_file_save = QtGui.QMenu("Save Example")
        action_export_code = QtGui.QAction("Save Code as Example", self.menu_bar, checkable=False)
        action_export_scene = QtGui.QAction("Save Scene as Example", self.menu_bar,
                                            checkable=False)
        # File > Clear
        action_clear = QtGui.QAction("Clear Editor", self.menu_bar, checkable=False)

        export_list = (action_pack_code, action_pack_scene, action_pack_example)
        save_list = (action_export_code, action_export_scene)

        # File Add Actions
        for menuType, menuItem, other in (("A", action_save, ()),
                                          ("M", self.menu_file_export, export_list),
                                          ("M", self.menu_file_save, save_list),
                                          ("A", action_clear, ())):
            if menuType == "M":
                self.menu_file.addMenu(menuItem)
                for action in other:
                    menuItem.addAction(action)
            if menuType == "A":
                self.menu_file.addAction(menuItem)

        action_save.setShortcut(QtGui.QKeySequence(Qt.CTRL + Qt.Key_S))

        # Edit Menu
        self.menuEdit = QtGui.QMenu("Edit")
        self.action_line_wrap = QtGui.QAction("Line Wrap", self.menu_bar, checkable=True)
        self.action_tabs_spaces = QtGui.QAction("Show tabs", self.menu_bar, checkable=True)
        action_chan_update = QtGui.QAction("Update User Channels", self.menu_bar, checkable=False)
        for action in [self.action_line_wrap, self.action_tabs_spaces, action_chan_update]:
            self.menuEdit.addAction(action)

        # Init icons for menu items
        MODO_ico_Path = os.path.join(self.iconFolder, "MODO_16.png")
        MODO_ico = QtGui.QIcon(MODO_ico_Path)
        pyMop_ico_Path = os.path.join(self.iconFolder, "pyMop_13.png")
        pyMop_ico = QtGui.QIcon(pyMop_ico_Path)
        pySyntax_ico_Path = os.path.join(self.iconFolder, "Python_Icon.png")
        pySyntax_ico = QtGui.QIcon(pySyntax_ico_Path)
        pySave_ico_Path = os.path.join(self.iconFolder, "pyMop_Save.png")
        pySave_ico = QtGui.QIcon(pySave_ico_Path)

        # set icons
        action_save.setIcon(pySave_ico)

        # Get Examples
        self.getExamples()

        # Examples Menu
        self.menuExample = QtGui.QMenu("Examples")
        # Loop though Examples and add to menu
        for exName in self.exampleList:
            # Check Directory
            exDirList = os.listdir(os.path.join(self.exampleFolder, exName))
            # Create Sub Menu
            exMenu = QtGui.QMenu(exName)
            # check for code
            for exFile in exDirList:
                # Check if file is a .py or .txt
                if exFile.lower().endswith((".py", ".txt")):
                    # Build Code Actions
                    menu_dict[exName + "_Code"] = QtGui.QAction("Replace Code: " + exFile,
                                                                self.menu_bar, icon=pyMop_ico,
                                                                checkable=False)
                    menu_dict[exName + "_Code"].triggered.connect(
                        lambda example=os.path.join(exName, exFile): self.loadExample(example,
                                                                                      "code"))
                    exMenu.addAction(menu_dict[exName + "_Code"])
                elif exFile.lower().endswith(".lxo"):
                    # Build Code Actions
                    menu_dict[exName + "_Scene"] = QtGui.QAction("Open Scene: " + exFile,
                                                                 self.menu_bar, icon=MODO_ico,
                                                                 checkable=False)
                    menu_dict[exName + "_Scene"].triggered.connect(
                        lambda example=os.path.join(exName, exFile): self.loadExample(example,
                                                                                      "scene"))
                    exMenu.addAction(menu_dict[exName + "_Scene"])
                elif exFile.lower().endswith(".png"):
                    # add icon
                    example_ico_Path = os.path.join(self.exampleFolder, exName, exFile)
                    example_ico = QtGui.QIcon(example_ico_Path)
                    exMenu.setIcon(example_ico)
                    # print example_ico_Path

            self.menuExample.addMenu(exMenu)

        # Help menu items
        self.menuHelp = QtGui.QMenu("Help")
        action_syntax = QtGui.QAction("Syntax", self.menu_bar, icon=pySyntax_ico, checkable=False)
        self.menuHelp.addAction(action_syntax)

        # Add items to menu bar
        for menu_item in [self.menu_file, self.menuEdit, self.menuExample, self.menuHelp]:
            self.menu_bar.addMenu(menu_item)

        # set menu actions
        self.TextEdit.textChanged.connect(lambda: self.changedText())
        action_clear.triggered.connect(lambda: self.clearText())
        action_save.triggered.connect(lambda: self.saveCode(self.TextDocument))
        self.action_line_wrap.triggered.connect(lambda: self.setLineWrap())
        self.action_tabs_spaces.triggered.connect(lambda: self.showTabsSpaces())
        action_chan_update.triggered.connect(lambda: self.updatePyMop())
        action_syntax.triggered.connect(lambda: self.showSyntaxWindow())

        action_export_code.triggered.connect(lambda: self.saveExample("code"))
        action_export_scene.triggered.connect(lambda: self.saveExample("scene"))
        action_pack_code.triggered.connect(lambda: self.exportPackage("code"))
        action_pack_scene.triggered.connect(lambda: self.exportPackage("scene"))
        action_pack_example.triggered.connect(lambda: self.exportPackage("example"))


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
    def __init__(self):
        lxu.command.BasicCommand.__init__(self)

    def cm_Flags(self):
        return lx.symbol.fCMD_MODEL | lx.symbol.fCMD_UNDO

    def basicEnable(self, msg):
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

        self.dyna_Add("meshOpID", lx.symbol.sTYPE_STRING)
        self.dyna_Add("pythonCode", lx.symbol.sTYPE_STRING)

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
            tagID = lxu.lxID4("DESC")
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
lx.bless(SetPythonCode, (SERVER_NAME + ".SetCode"))
lx.bless(SetErrorLine, (SERVER_NAME + ".SetLine"))
lx.bless(ResetPyMopColors, (SERVER_NAME + ".ResetColor"))
