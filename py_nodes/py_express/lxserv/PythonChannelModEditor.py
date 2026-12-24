#!/usr/bin/env python
import traceback, time, re, os, zipfile
import modo, lx, lxifc
import lxu.select, lxu.command
from types import SimpleNamespace
try:
    from PySide6 import QtCore, QtGui as QtGuiModule, QtWidgets
except ImportError:
    from PySide2 import QtCore, QtGui as QtGuiModule, QtWidgets
from .editor import ScriptInputWidget, PythonHighlighter

Qt = QtCore.Qt


def QAction(text, parent, icon=None, checkable=False):
    action = QtWidgets.QAction(text, parent)
    if icon is not None:
        action.setIcon(icon)
    action.setCheckable(checkable)
    return action


def setTabWidth(widget, width):
    # Qt 6 renamed setTabStopWidth to setTabStopDistance.
    if hasattr(widget, "setTabStopDistance"):
        widget.setTabStopDistance(width)
    else:
        widget.setTabStopWidth(width)


def raw_item(item):
    # The tag interface needs the raw lx item, not a Python wrapper of it.
    scene = lxu.select.SceneSelection().current()
    return scene.ItemLookup(item.id)


def get_tag(item, tag):
    # Read a string tag the same way the pymop kit does. Returns None when the tag is missing.
    try:
        return lx.object.StringTag(item).Get(lxu.lxID4(tag))
    except Exception:
        return None


class _QtGuiCompat(object):
    # PySide 1 exposed the widget classes under QtGui; PySide2 moved them to QtWidgets.
    def __getattr__(self, name):
        if name == "QAction":
            return QAction
        for module in (QtWidgets, QtGuiModule):
            if hasattr(module, name):
                return getattr(module, name)
        raise AttributeError(name)


QtGui = _QtGuiCompat()
PySide = SimpleNamespace(QtCore=QtCore, QtGui=QtGui)


SERVER_NAME = "PythonChannelModEditor"
pySideApp = QtWidgets.QApplication.instance()

def GetMainWindow(app):
    tops = app.topLevelWidgets()

    for top in tops:
        if top.parentWidget() == None:
            name = top.windowTitle()
            if '- modo' in name.lower():

                return top

class pyModHelpGUI(QtGui.QMainWindow):
    def __init__(self, parent = None):
        super(pyModHelpGUI, self).__init__(parent)
        appInstance = QtWidgets.QApplication.instance()
        self.helpText = ''

        EditorBase = QtGui.QWidget()
        self.setWindowTitle('PyMOd Help')
        self.setCentralWidget(EditorBase)
        EditorLayout = QtGui.QVBoxLayout()
        EditorLayout.setContentsMargins(4,4,4,4)
        EditorLayout.setSpacing(2)

        style = """QPlainTextEdit{ background-color: #293134; font: 9pt; font-family: Consolas, Arial, monospace; color: rgb(200, 200, 200) }"""

        #Make input widget and set focus
        self.TextEdit = QtGui.QPlainTextEdit()
        self.TextEdit.setSizePolicy(PySide.QtGui.QSizePolicy.Expanding, PySide.QtGui.QSizePolicy.Expanding)
        setTabWidth(self.TextEdit, 28)
        self.TextEdit.setUndoRedoEnabled(True)
        self.TextEdit.setFocusPolicy(PySide.QtCore.Qt.StrongFocus)
        self.TextEdit.setFocus(PySide.QtCore.Qt.OtherFocusReason)
        self.TextEdit.setWordWrapMode(QtGui.QTextOption.NoWrap) # WordWrap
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

        # setup Close event
        appInstance.aboutToQuit.connect(self.close)

        self.move(500,200)
        self.resize(500,500)

        self.show()

    def getHelp(self):
        # pyExpressFile  = __file__
        pyExpressFile = os.path.abspath(__file__)
        helpFile = os.path.join(os.path.split( os.path.split( pyExpressFile )[0] )[0], 'help', 'help.txt')
        if os.path.isfile(helpFile):
            with open( helpFile, 'r') as hlpFile:
                self.helpText = hlpFile.read()
        else:
            self.helpText = 'Help file not found: %s' % helpFile


class pyModEditorGUI(QtGui.QMainWindow):

    def __init__(self, cMOD_Item, parent = None):
        super(pyModEditorGUI, self).__init__(parent)
        self.parent = parent
        # Get folders
        pyExpressFile = os.path.abspath(__file__)
        self.exampleFolder = os.path.join(os.path.split( os.path.split( pyExpressFile )[0] )[0], 'examples')
        self.iconFolder =  os.path.join(os.path.split( os.path.split( pyExpressFile )[0] )[0], 'icons')

        # Color Modifications
        self.StyleModified =	'QPlainTextEdit{ border: 1px solid rgb(253,94,65) ;}'
        self.StyleSaved = 	'QPlainTextEdit{ border: 1px solid rgb(0,255,127) ;}'
        self.StyleLoad =		'QPlainTextEdit{ border: 1px solid rgb(0,127,255) ;}'
        self.initText = """# python"""
        self.cMOD_Item = cMOD_Item

        tag_item = raw_item(cMOD_Item)
        error_line = get_tag(tag_item, 'ERRO')
        if error_line is None:
            tagErro = lx.object.StringTag( tag_item )
            tagErro.Set( lxu.lxID4('ERRO'), str(0) )
            self.errorTagLine = 0
        else:
            self.errorTagLine = int(error_line) if error_line else 0

        cmd = get_tag(tag_item, 'DESC')
        if cmd is None: # Tag: CODE
            tag = lx.object.StringTag( tag_item )
            tag.Set(lxu.lxID4('DESC'), '')
            cmd = ''

        self.init = 0

        if cmd == '':
            noteText = self.initText
            colorSheet = self.StyleLoad
            self.init = True
        else: # :active
            noteText = cmd
            self.initText = cmd
            colorSheet = self.StyleSaved
            self.init = False

        EditorBase = QtGui.QWidget()
        self.setWindowTitle('PyExpress Editor: '+ self.cMOD_Item.name)
        self.setCentralWidget(EditorBase)
        EditorLayout = QtGui.QVBoxLayout()
        EditorLayout.setContentsMargins(2,0,2,2)
        EditorLayout.setSpacing(2)

        #Make input widget and set focus
        self.TextEdit = ScriptInputWidget(self, parent=self)
        setTabWidth(self.TextEdit, 28)
        self.TextEdit.setUndoRedoEnabled(True)
        self.TextEdit.setFocusPolicy(PySide.QtCore.Qt.StrongFocus)
        self.TextEdit.setFocus(PySide.QtCore.Qt.OtherFocusReason)
        self.TextEdit.setWordWrapMode(QtGui.QTextOption.NoWrap)
        self.TextDocument = self.TextEdit.document()
        self.TextDocument.setPlainText(noteText)
        self.TextEdit.error_line = self.errorTagLine

        #self.highlighterInput = InputHighlighter(self.TextDocument, parent=self.TextEdit)
        self.highlighterInput = PythonHighlighter(self.TextDocument, parent=self.TextEdit, color_prefix="pyExp")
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

        # setup Anim
        self.move(500,200)
        self.resize(500,500)
        self.show()
        #self.createAnim()
        #self.startAnim()
        self.TextEdit.setStyleSheet(colorSheet)

    def getExamples(self):
        # return the directories in the examples folder
        self.exampleList = []

        if os.path.isdir( self.exampleFolder):
            exDirList = os.listdir( self.exampleFolder)
            # Check to see if example is a directory
            self.exampleList = [x for x in exDirList if (os.path.isdir(os.path.join(self.exampleFolder,x)))]

        return self.exampleList

    def _print(self, TextEdit):
        print(repr(TextEdit.toPlainText()))

    def setStatus(self, TextEdit, Status):
        if Status == 'Edited':
            pass
        elif Status == 'Saved':
            pass

    def clearText(self):
        self.TextDocument.setPlainText('')

    def showSyntaxWindow(self):
        pyModHelpGUI(self.parent)

    def changedText(self):
        if self.init:
            if self.TextDocument.toPlainText() == self.initText:
                self.TextEdit.setStyleSheet( self.StyleLoad )
            else: self.TextEdit.setStyleSheet( self.StyleModified )
        else:
            self.TextEdit.setStyleSheet( self.StyleSaved )
            self.init = True

    def setLineWrap(self):
        if self.lineWrapAction.isChecked():
            self.TextEdit.setWordWrapMode( QtGui.QTextOption.WordWrap )
        else:
            self.TextEdit.setWordWrapMode( QtGui.QTextOption.NoWrap )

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

    def updatepyExpress(self):
        scene = modo.Scene()
        #scene.EvalModReset('modini.pyExpress')
        scene.EvalModInvalidate('modini.pyExpress')

    def MakeIndex(self, folder, files, message):
        # Header
        tmp = '<?xml version="1.0" encoding="utf-8"?>'
        # Modo 10+
        tmp += '\n<package version="1000">'
        # No need to restart
        tmp += '\n\t<kit name="PythonChannelMod" restart="NO">'
        # For each file add target
        for i in files:
            tmp += ('\n\t\t<source target="PythonChannelMod/examples/%s/%s">%s</source>' % (folder, i, i))
        tmp += ('\n\t</kit>\n\t<message button="Help">%s</message>\n</package>' % (message))
        # Return Text
        return tmp

    def exportPackage(self, type = 'code'):

        if type == 'example':
            examples = os.listdir(self.exampleFolder)
            selExample, okToSave = QtGui.QInputDialog.getItem(self.InputWidget, "Export Example", "Select Example", examples, editable  = False)
            print(selExample)
            if okToSave:
                lpkPath = modo.dialogs.customFile('fileSave', 'Export PyExpress Package', ['Package', 'Zip'], ['Package File', 'Zip File'], ext=['lpk', 'zip'])
                print(lpkPath)
                if lpkPath:
                    exFilesList = []
                    exFileApp = exFilesList.append
                    exFilePaths = []
                    exFilePathsApp = exFilePaths.append

                    exDirectory = os.path.join(self.exampleFolder, selExample)

                    lpkName = lpkPath.split('\\')[-1].split('.')[0]
                    lpkDir = lpkPath.split(lpkName)[0]
                    #exStartDir = lpkDir.split('presets')[0]
                    # Get All Files/Folders in example
                    for exRoot, exDirs, exFiles in os.walk(exDirectory):
                        for name in exFiles:
                            #namePath = os.path.join(exRoot, name)
                            namePath = os.path.join(exRoot, name)
                            print(namePath)
                            exFilePathsApp( namePath )
                            # Add file and replace \ characters with / for index.xml
                            exFileApp( os.path.relpath(namePath, exDirectory).replace('\\', '/') )

                    # Generate Index Data
                    indexData = self.MakeIndex( selExample, exFilesList, 'Package will be available after you re-open the pyExpress Editor.')

                    with zipfile.ZipFile(lpkPath, mode='w', compression=zipfile.ZIP_DEFLATED) as lpk:
                        lpk.writestr("index.xml", indexData)
                        for i, file in enumerate(exFilePaths):
                            print(file)
                            lpk.write(file, exFilesList[i])

        else:
            # get user input
            lpkPath = modo.dialogs.customFile('fileSave', 'Export PyExpress Package', ['Package', 'Zip'], ['Package File', 'Zip File'], ext=['lpk', 'zip'])
            if lpkPath:
                lpkName = lpkPath.split('\\')[-1].split('.')[0]
                lpkDir = lpkPath.split(lpkName)[0]

                if type == 'code':
                    indexData = self.MakeIndex( lpkName, [ lpkName+".py" ], 'Package will be available after you re-open the pyExpress Editor.')
                    # Write Package
                    with zipfile.ZipFile(lpkPath, mode='w', compression=zipfile.ZIP_DEFLATED) as lpk:
                        lpk.writestr("index.xml", indexData)
                        lpk.writestr(lpkName+".py", self.TextDocument.toPlainText() )

                elif type == 'scene':
                    # Generate Index Data
                    indexData = self.MakeIndex( lpkName, [ lpkName+".py", lpkName+'.lxo' ], 'Package will be available after you re-open the pyExpress Editor.')
                    # Save Scene
                    sceneFile = os.path.join(lpkDir, (lpkName+'.lxo') )
                    lx.eval('scene.saveAs "%s" $LXOB false' % sceneFile)
                    # Write Package
                    with zipfile.ZipFile(lpkPath, mode='w', compression=zipfile.ZIP_DEFLATED) as lpk:
                        lpk.writestr("index.xml", indexData)
                        lpk.writestr(lpkName+".py", self.TextDocument.toPlainText() )
                        lpk.write(sceneFile, lpkName+'.lxo')
                    # Delete Temp Scene File
                    os.remove(sceneFile)

    def saveExample(self, type = 'code'):
        # get user input
        name, okToSave = QtGui.QInputDialog.getText(self.InputWidget, "Save Example", "Example Name:")

        if okToSave:

            # Get Code from document
            code = self.TextDocument.toPlainText()
            exampleDir = os.path.join( self.exampleFolder, name )
            exExists = os.path.exists(exampleDir)

            if not exExists:
                os.makedirs(exampleDir)

            if type == 'code':
                # Save Code
                codeFile = os.path.join(exampleDir, (name+'.py') )
                with open(codeFile, 'w') as exCode:
                    exCode.write(code)

            elif type == 'scene':
                # Save Code
                codeFile = os.path.join(exampleDir, (name+'.py') )
                with open(codeFile, 'w') as exCode:
                    exCode.write(code)
                # Save Scene
                sceneFile = os.path.join(exampleDir, (name+'.lxo') )
                lx.eval('scene.saveAs "%s" $LXOB false' % sceneFile)

    def loadExample(self, example, type = 'code'):
        # get file path
        exampleFile = os.path.join( self.exampleFolder, example )

        if type == 'code':
            # read in text data
            with open( exampleFile, 'r') as exFile:
                exampleCode = exFile.read()

            self.TextDocument.setPlainText(exampleCode)
        elif type == 'scene':
            lx.eval("scene.open filename:{%s} normal" % exampleFile)

    def saveCode(self, note):
        code = note.toPlainText()
        outputList = ''
        inputList = ''

        match = re.search('^(.*?)tagOutputs\((.*)\)', code, re.M)
        if (match):
            outputList = match.group(2).replace("\"", '').replace(' ', '')

        match = re.search('^(.*?)tagInputs\((.*)\)', code, re.M)
        if (match):
            inputList = match.group(2).replace("\"", '').replace(' ', '')

        lx.eval(SERVER_NAME +'.SetCode ' + self.cMOD_Item.id + ' {' + code + '}' + ' {' + outputList + '}' + ' {' + inputList + '}')

        self.TextEdit.setStyleSheet( self.StyleSaved )

    def buildMenu(self):
        self.menuBar = QtGui.QMenuBar()

        self.menuBar.setContentsMargins(0,0,0,0)
        self.menuDict = {}
        # File
        self.menuFile = QtGui.QMenu('&File')
        self.saveAction = QtGui.QAction('Apply Code', self.menuBar, checkable=False)
        # File > Eport Package
        self.menuFileExport = QtGui.QMenu('&Export Package')
        self.packCodeAction = QtGui.QAction('Export Code Package', self.menuBar, checkable=False)
        self.packSceneAction = QtGui.QAction('Export Scene Package', self.menuBar, checkable=False)
        self.packExampleAction = QtGui.QAction('Export Example Package', self.menuBar, checkable=False)
        # File > Save Example
        self.menuFileSave = QtGui.QMenu('&Save Example')
        self.exportCodeAction = QtGui.QAction('Save Code as Example', self.menuBar, checkable=False)
        self.exportSceneAction = QtGui.QAction('Save Scene as Example', self.menuBar, checkable=False)
        # File
        self.clearAction = QtGui.QAction('Clear Editor', self.menuBar, checkable=False)

        # File Add Actions
        for type, menuItem, other in	[['A', self.saveAction,		[]],
                                         ['M', self.menuFileExport,	[self.packCodeAction, self.packSceneAction, self.packExampleAction]],
                                         ['M', self.menuFileSave,	[self.exportCodeAction, self.exportSceneAction]],
                                         ['A', self.clearAction,		[]] ]:
            if type == 'M':
                self.menuFile.addMenu(menuItem)
                for action in other:
                    menuItem.addAction(action)
            if type == 'A':
                self.menuFile.addAction(menuItem)

        self.saveAction.setShortcut( QtGui.QKeySequence(Qt.CTRL + Qt.Key_S) )

        # Edit
        self.menuEdit = QtGui.QMenu('&Edit')
        self.lineWrapAction = QtGui.QAction('Line Wrap', self.menuBar, checkable=True)
        self.tabsSpacesAction = QtGui.QAction('Show tabs', self.menuBar, checkable=True)
        self.chanUpdateAction = QtGui.QAction('Update User Channels', self.menuBar, checkable=False)
        for action in [self.lineWrapAction, self.tabsSpacesAction, self.chanUpdateAction]:
            self.menuEdit.addAction(action)

        # Init Icons
        MODO_ico_Path = os.path.join(self.iconFolder, "MODO_16.png")
        MODO_ico = QtGui.QIcon(MODO_ico_Path)
        pyExpress_ico_Path = os.path.join(self.iconFolder, "pyExp_13.png")
        pyExpress_ico = QtGui.QIcon(pyExpress_ico_Path)
        pySyntax_ico_Path = os.path.join(self.iconFolder, "Python_Icon.png")
        pySyntax_ico = QtGui.QIcon(pySyntax_ico_Path)
        pySave_ico_Path = os.path.join(self.iconFolder, "pyMop_Save.png")
        pySave_ico = QtGui.QIcon(pySave_ico_Path)

        # set icons
        self.saveAction.setIcon(pySave_ico)

        # Get Examples
        self.getExamples()

        self.menuExample = QtGui.QMenu('&Examples')
        # Loop though Examples and add to menu
        for exName in self.exampleList:
            # Check Directory
            exDirList = os.listdir( os.path.join( self.exampleFolder, exName ) )
            # Create Sub Menu
            exMenu = QtGui.QMenu('&'+exName)
            # check for code
            for exFile in exDirList:
                # Check if file is a .py or .txt
                if exFile.lower().endswith( ('.py', '.txt') ):
                    # Build Code Actions
                    self.menuDict[ exName+'_Code' ] = QtGui.QAction( 'Replace Code: '+ exFile, self.menuBar, icon = pyExpress_ico, checkable=False)
                    self.menuDict[ exName+'_Code' ].triggered.connect( lambda checked=False, example = os.path.join(exName, exFile): self.loadExample( example, 'code' ) )
                    exMenu.addAction( self.menuDict[ exName+'_Code' ] )
                elif exFile.lower().endswith('.lxo'):
                    # Build Code Actions
                    self.menuDict[ exName+'_Scene' ] = QtGui.QAction( 'Open Scene: '+ exFile , self.menuBar, icon = MODO_ico, checkable=False)
                    self.menuDict[ exName+'_Scene' ].triggered.connect( lambda checked=False, example = os.path.join(exName, exFile): self.loadExample( example, 'scene' ) )
                    exMenu.addAction( self.menuDict[ exName+'_Scene' ] )
                elif exFile.lower().endswith( '.png' ):
                    # add icon
                    example_ico_Path = os.path.join(self.exampleFolder, exName, exFile)
                    example_ico =  QtGui.QIcon(example_ico_Path)
                    exMenu.setIcon(example_ico)
                    #print example_ico_Path

            self.menuExample.addMenu(exMenu)

        # Help
        self.menuHelp = QtGui.QMenu('&Help')
        self.syntaxAction = QtGui.QAction('Syntax', self.menuBar, icon = pySyntax_ico, checkable=False)
        for action in [self.syntaxAction]:
            self.menuHelp.addAction(action)

        self.menuBar.addMenu(self.menuFile)
        self.menuBar.addMenu(self.menuEdit)
        self.menuBar.addMenu(self.menuExample)
        self.menuBar.addMenu(self.menuHelp)

        # set Menu Actions
        self.TextEdit.textChanged.connect(			lambda: self.changedText() )
        self.clearAction.triggered.connect(			lambda: self.clearText() )
        self.saveAction.triggered.connect(			lambda: self.saveCode(self.TextDocument) )
        self.lineWrapAction.triggered.connect(		lambda: self.setLineWrap() )
        self.tabsSpacesAction.triggered.connect(	lambda: self.showTabsSpaces() )
        self.chanUpdateAction.triggered.connect(	lambda: self.updatepyExpress() )
        self.syntaxAction.triggered.connect(		lambda: self.showSyntaxWindow() )
        self.exportCodeAction.triggered.connect(	lambda: self.saveExample('code'))
        self.exportSceneAction.triggered.connect(	lambda: self.saveExample('scene'))
        self.packCodeAction.triggered.connect(		lambda: self.exportPackage('code'))
        self.packSceneAction.triggered.connect(	lambda: self.exportPackage('scene'))
        self.packExampleAction.triggered.connect(	lambda: self.exportPackage('example'))
        return self.menuBar

    def closeEvent(self, event):
        event.accept()

    def createAnim(self):
        self.anim = QtCore.QPropertyAnimation(self, 'size', self)
        width = self.frameGeometry().width()
        height = self.frameGeometry().height()

        self.anim.setDuration(500)
        self.anim.setStartValue(QtCore.QSize(width, height))
        self.anim.setEndValue(QtCore.QSize(500,530))
        self.anim.setEasingCurve(QtCore.QEasingCurve.OutCubic)

    def startAnim(self):
        self.anim.start()


class pyExpressEditorCommand(lxu.command.BasicCommand):

    def __init__ (self):
        lxu.command.BasicCommand.__init__(self)

    def cmd_Flags (self):
        return lx.symbol.fCMD_QUIET


    def basic_Enable (self, msg):
        return True

    def basic_Execute(self, msg, flags):
        scene = modo.Scene()
        windowOpen = False
        self.pyExpress = scene.selectedByType("modini.pyExpress")[-1]
        self.modoMain = GetMainWindow(pySideApp)

        # Check to see if windows already exists
        tops = pySideApp.topLevelWidgets()
        for top in tops:
            # Find the correct window
            if top.windowTitle() == "PyExpress Editor: " + self.pyExpress.name :
                # close window
                top.close()

        # Create a new editor
        self.window = pyModEditorGUI(self.pyExpress, self.modoMain)

class resetpyExpressColors(lxu.command.BasicCommand):

    def __init__ (self):
        lxu.command.BasicCommand.__init__(self)

    def cmd_Flags (self):
        return lx.symbol.fCMD_MODEL | lx.symbol.fCMD_UNDO

    def basic_Enable (self, msg):
        return True

    def basic_Execute(self, msg, flags):
        lx.eval("user.value pyExp.keyword {0.5765 0.7804 0.3882}")
        lx.eval("user.value pyExp.operator { 0.9098 0.8863 0.7176 }")
        lx.eval("user.value pyExp.brace { 0.9098 0.8863 0.7177 }")
        lx.eval("user.value pyExp.def { 0.4039 0.549 0.6941 }")
        lx.eval("user.value pyExp.class { 0.6275 0.5098 0.7412 }")
        lx.eval("user.value pyExp.string { 0.9255 0.4628 0.0 }")
        lx.eval("user.value pyExp.string2 { 0.4 0.4549 0.4824 }")
        lx.eval("user.value pyExp.comment { 0.4 0.4549 0.4824 }")
        lx.eval("user.value pyExp.self { 0.4 0.851 0.9373 }")
        lx.eval("user.value pyExp.predef { 0.4 0.851 0.9373 }")
        lx.eval("user.value pyExp.numbers { 1.0 0.8039 0.1333 }")

class SetPythonCode(lxu.command.BasicCommand):

    def __init__ (self):
        lxu.command.BasicCommand.__init__(self)
        self.dyna_Add('meshOpID', lx.symbol.sTYPE_STRING)
        self.dyna_Add('pythonCode', lx.symbol.sTYPE_STRING)
        self.dyna_Add('userChanList', lx.symbol.sTYPE_STRING)
        self.dyna_Add('userChanIn', lx.symbol.sTYPE_STRING)

    def cmd_Flags (self):

        return lx.symbol.fCMD_MODEL | lx.symbol.fCMD_UNDO

    def basic_Enable (self, msg):
        return True

    def basic_Execute(self, msg, flags):

        if self.dyna_IsSet(0) and self.dyna_IsSet(1):
            itemID = self.dyna_String(0, 0)
            code = self.dyna_String(1, 0)

            scene = modo.Scene()
            item = modo.Item(itemID)

            #code = "Testing"
            tagID = lxu.lxID4('DESC')
            tag = lx.object.StringTag( raw_item(item) )
            tag.Set(tagID, code)



            if (self.dyna_IsSet(2)):

                outChans = self.dyna_String(2, 0)

                # Get list before setting
                prevOuts = get_tag(raw_item(item), 'UOUT')

                tagID = lxu.lxID4('UOUT')
                tag = lx.object.StringTag( raw_item(item) )
                tag.Set(tagID, outChans)

                # Check to see if channels need updating
                if (outChans != prevOuts):
                    scene.EvalModInvalidate('modini.pyExpress')

            if (self.dyna_IsSet(3)):

                inChans = self.dyna_String(3, 0)

                # Get list before setting
                prevIns = get_tag(raw_item(item), 'UINP')

                tagID = lxu.lxID4('UINP')
                tag = lx.object.StringTag( raw_item(item) )
                tag.Set(tagID, inChans)

                # Check to see if channels need updating
                if (inChans != prevIns):
                    scene.EvalModInvalidate('modini.pyExpress')

            # update MeshOp
            pyChannel = item.channel("pythonExecute")
            if (pyChannel.get() == 1):
                pyChannel.set(False)
                pyChannel.set(True)

class SetErrorLine(lxu.command.BasicCommand):

    def __init__ (self):
        lxu.command.BasicCommand.__init__(self)
        self.dyna_Add('meshOpID', lx.symbol.sTYPE_STRING)
        self.dyna_Add('lineID', lx.symbol.sTYPE_STRING)

    def cmd_Flags (self):

        return lx.symbol.fCMD_QUIET

    def basic_Enable (self, msg):
        return True

    def basic_Execute(self, msg, flags):

        if self.dyna_IsSet(0) and self.dyna_IsSet(1):
            itemID = self.dyna_String(0, 0)
            line = self.dyna_String(1, 0)

            scene = modo.Scene()
            item = modo.Item(itemID)

            tagErroID = lxu.lxID4('ERRO')
            tagErro = lx.object.StringTag( raw_item(item) )
            tagErro.Set( tagErroID, line )

            itemName = modo.Item(itemID).name
            tops = QtWidgets.QApplication.topLevelWidgets()
            for top in tops:
                if top.windowTitle() == "PyExpress Editor: " + itemName :
                    editor = top.findChild(ScriptInputWidget)
                    if editor is not None:
                        editor.error_line = int(line)
                        editor.highlightErrorLine()


lx.bless(pyExpressEditorCommand, SERVER_NAME)
lx.bless(SetPythonCode, (SERVER_NAME+'.SetCode') )
lx.bless(SetErrorLine, (SERVER_NAME+'.SetLine') )
lx.bless(resetpyExpressColors, (SERVER_NAME+'.ResetColor') )