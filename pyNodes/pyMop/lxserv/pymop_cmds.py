# python
import lx
import lxu

from pymop import gui
from pymop import utils
from modo import Item

SERVER_NAME = "PythonMeshOpEditor"


class PyMopEditorCommand(lxu.command.BasicCommand):
    """ Basic command that will open the editor window
    """

    def __init__(self):
        lxu.command.BasicCommand.__init__(self)

    def cmd_Flags(self):
        """ Fire the command as quiet so that it does not show up in hte undo stack """
        return lx.symbol.fCMD_QUIET

    def basicEnable(self, msg):
        # TODO: Add licensing here.
        return True

    def basic_Execute(self, msg, flags):
        # Select the last selected item of pyMeshOp type
        pyMop = utils.get_selected_mop()
        if pyMop:
            # Find modo's main window (Windows specific?)
            modoMain = gui.GetMainWindow()
            # Check to see if the editor window already exists
            editor = gui.get_editor_window(pyMop.UniqueName())
            if editor:
                # close window so that we can create a fresh one
                editor.close()

            # Create a new editor and store it in the lx module.
            lx.pyMopWindow = gui.pyMopEditorGUI(pyMop, modoMain)


class ResetPyMopColors(lxu.command.BasicCommand):
    """ Basic command that will set the editors colors back to default
    """

    def __init__(self):
        lxu.command.BasicCommand.__init__(self)

    def cmd_Flags(self):
        """ Allow for command to be undoable """
        return lx.symbol.fCMD_MODEL | lx.symbol.fCMD_UNDO

    def basic_Enable(self, msg):
        # TODO: Add licensing here.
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

    def cmd_Flags(self):
        """ Allow for command to be undoable """
        return lx.symbol.fCMD_MODEL | lx.symbol.fCMD_UNDO

    def basic_Enable(self, msg):
        # TODO: Add licensing here.
        return True

    def basic_Execute(self, msg, flags):
        if self.dyna_IsSet(0) and self.dyna_IsSet(1):
            itemID = self.dyna_String(0, 0)
            code = self.dyna_String(1, 0)

            item = utils.get_scene_item(itemID)
            # Save the code into the DESC tag.
            utils.set_tag(item, tag="DESC", value=code)
            # update MeshOp
            # print("LOOOOP")
            if utils.get_channel(item, "pythonExecute"):
                utils.set_channel(item, "pythonExecute", False)
                utils.set_channel(item, "pythonExecute", True)


class SetErrorLine(lxu.command.BasicCommand):

    def __init__(self):
        lxu.command.BasicCommand.__init__(self)

        self.dyna_Add("meshOpID", lx.symbol.sTYPE_STRING)
        self.dyna_Add("lineID", lx.symbol.sTYPE_STRING)

    def cmd_Flags(self):
        return lx.symbol.fCMD_QUIET

    def basic_Enable(self, msg):
        # TODO: Add licensing here.
        return True

    def basic_Execute(self, msg, flags):

        if self.dyna_IsSet(0) and self.dyna_IsSet(1):
            itemID = self.dyna_String(0, 0)
            line = self.dyna_String(1, 0)

            item = utils.get_scene_item(itemID)
            # Set the ERRO tag to the line number.
            #utils.set_tag(item, tag="ERRO", value=line)
            #item = Item(itemID)
            #tagErroID = lxu.lxID4('ERRO')
            #tagErro = lx.object.StringTag(item)
            #tagErro.Set(tagErroID, line)
            print(item.UniqueName(), line)
            # Set the line error.
            gui.set_editor_error(item.UniqueName(), line)


lx.bless(PyMopEditorCommand, SERVER_NAME)
lx.bless(SetPythonCode, (SERVER_NAME + ".SetCode"))
lx.bless(SetErrorLine, (SERVER_NAME + ".SetLine"))
lx.bless(ResetPyMopColors, (SERVER_NAME + ".ResetColor"))
