# python
import modo, lx
import lxu.select, lxu.command

from pyexpress import gui
from pyexpress import utils
from pyexpress.config import KIT, Commands

SERVER_NAME = KIT.server_name


class pyExpressEditorCommand(lxu.command.BasicCommand):

    def __init__ (self):
        lxu.command.BasicCommand.__init__(self)

    def cmd_Flags (self):
        return lx.symbol.fCMD_QUIET


    def basic_Enable (self, msg):
        return True

    def basic_Execute(self, msg, flags):
        scene = modo.Scene()
        self.pyExpress = scene.selectedByType("modini.pyExpress")[-1]
        self.modoMain = gui.get_main_window()

        # Close any existing editor window for this item
        gui.close_editor_window(self.pyExpress.name)

        # Create a new editor
        self.window = gui.PyExpressEditorGUI(self.pyExpress, self.modoMain)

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

            tagID = lxu.lxID4('DESC')
            tag = lx.object.StringTag( utils.raw_item(item) )
            tag.Set(tagID, code)

            if (self.dyna_IsSet(2)):

                outChans = self.dyna_String(2, 0)

                # Get list before setting
                prevOuts = utils.get_tag(utils.raw_item(item), 'UOUT')

                tagID = lxu.lxID4('UOUT')
                tag = lx.object.StringTag( utils.raw_item(item) )
                tag.Set(tagID, outChans)

                # Check to see if channels need updating
                if (outChans != prevOuts):
                    scene.EvalModInvalidate('modini.pyExpress')

            if (self.dyna_IsSet(3)):

                inChans = self.dyna_String(3, 0)

                # Get list before setting
                prevIns = utils.get_tag(utils.raw_item(item), 'UINP')

                tagID = lxu.lxID4('UINP')
                tag = lx.object.StringTag( utils.raw_item(item) )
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
            tagErro = lx.object.StringTag( utils.raw_item(item) )
            tagErro.Set( tagErroID, line )

            itemName = modo.Item(itemID).name
            gui.set_editor_error(itemName, line)


lx.bless(pyExpressEditorCommand, SERVER_NAME)
lx.bless(SetPythonCode, (SERVER_NAME + '.' + Commands.SET_CODE) )
lx.bless(SetErrorLine, (SERVER_NAME + '.' + Commands.SET_LINE) )
lx.bless(resetpyExpressColors, (SERVER_NAME + '.' + Commands.RESET_COLOR) )
