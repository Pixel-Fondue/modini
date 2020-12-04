# python
import lx
import lxu
import lxifc

from pymop import gui
from pymop import utils

SERVER_NAME = "PythonMeshOpEditor"


class PyMopSessionListener(lxifc.SessionListener):
    """ The session listener provides information about application startup and shutdown.
        A "session" is defined as the time the app is running, from when it starts to when it exits.
    """

    def __init__(self):
        svc_listen = lx.service.Listener()
        svc_listen.AddListener(self)

    def sesl_SystemReady(self):
        """ This is called after any startup commands have executed, and just before the application
            main loop starts, and indicates that the application is fully initialized and ready.
        """
        print("PyMop Bootup")

    def sesl_CheckQuitUI(self, aborted):
        """This is called when the app's UI is told to quit.

        Notes:
            This runs usually because the user tried to close the main window or chose Quit from
            the system menu. Most importantly, the main window is still open at this time, and
            the listener can open dialogs and is able to abort the quit by returning LXe_FALSE.

        Returns:
            (bool): True is modo can shutdown or false if you want to hijack the shutdown.
        """
        # Make sure all of our windows are closed.
        for top in utils.QT_APP.topLevelWidgets():
            if top.windowTitle().startswith("PyMOp Editor"):
                top.close()
        print("PyMop Shutdown")
        return lx.result.OK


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
        py_mop = utils.get_selected_mop()
        if py_mop:
            # Find Modo's main window (Windows specific?)
            modo_main = gui.get_main_window()
            name = py_mop.UniqueName()
            ident = py_mop.Ident()
            # Check to see if the editor window already exists
            editor = gui.get_editor_window(name, ident)
            if editor:
                # close window so that we can create a fresh one
                editor.close()
            # Create a new editor.
            gui.PyMopEditorGUI(py_mop, modo_main, ident)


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
        lx.command("user.value", name="pyMop.whitespace", value="0.2586 0.2972 0.3165")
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
        # Make code optional, by default we will set the code on utils.ACTIVE_PYMOP_CODE
        self.dyna_SetFlags(1, lx.symbol.fCMDARG_OPTIONAL)

    def cmd_Flags(self):
        """ Allow for command to be undoable """
        return lx.symbol.fCMD_MODEL | lx.symbol.fCMD_UNDO

    def basic_Enable(self, msg):
        # TODO: Add licensing here.
        return True

    def basic_Execute(self, msg, flags):
        if self.dyna_IsSet(0):
            # Get the item id to set the code on.
            item_id = self.dyna_String(0, 0)
            item = utils.get_scene_item(item_id)
            if self.dyna_IsSet(1):
                # If we are passing in code, use that instead.
                code = self.dyna_String(1, "# python")
            else:
                code = utils.ACTIVE_PYMOP_CODE
            # Save the code into the DESC tag.
            # utils.set_tag(item, tag="DESC", value=code)
            print("setting:", item, item.Ident())
            try:
                utils.set_channel(item, "code", code)
            except Exception as e:
                print e


class ExpandPythonCode(lxu.command.BasicCommand):
    """ Basic command that sets the error line on the given node
    """

    def __init__(self):
        lxu.command.BasicCommand.__init__(self)

        self.dyna_Add("expand", lx.symbol.sTYPE_BOOLEAN)
        self.dyna_SetFlags(0, lx.symbol.fCMDARG_QUERY)

    def cmd_Flags(self):
        """ Allow for command to be undoable """
        return lx.symbol.fCMD_UI | lx.symbol.fCMD_UNDO

    def basic_Enable(self, msg):
        # TODO: Add licensing here.
        return True

    def basic_Execute(self, msg, flags):
        # Get the passed in value
        expanded = self.dyna_Bool(0, 0)
        # Update the utils constant
        utils.EXPANDED = expanded

    def cmd_Query(self, index, vaQuery):
        value_array = lx.object.ValueArray(vaQuery)

        value_array.AddInt(utils.EXPANDED)

        return True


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

        item_id = self.dyna_String(0, 0)
        line = self.dyna_String(1, 0)

        # update the Error dict.
        utils.ERRORS[item_id] = line

        item = utils.get_scene_item(item_id)
        gui.set_editor_error(item.UniqueName(), line)


class SetGradient(lxu.command.BasicCommand):
    """ Basic command that sets the keys on a gradient channel.
    """

    def __init__(self):
        lxu.command.BasicCommand.__init__(self)

        self.dyna_Add("item", lx.symbol.sTYPE_STRING)
        self.dyna_Add("channel", lx.symbol.sTYPE_INTEGER)

    def cmd_Flags(self):
        """ Allow for command to be undoable """
        return lx.symbol.fCMD_MODEL | lx.symbol.fCMD_UNDO

    def basic_Enable(self, msg):
        # TODO: Add licensing here.
        return True

    def basic_Execute(self, msg, flags):
        # Get the item id to set the code on.
        item_id = self.dyna_String(0, 0)
        channel_id = self.dyna_String(1, 0)
        item = utils.get_scene_item(item_id)

        gradient_data = utils.ACTIVE_GRADIENT_DATA



lx.bless(PyMopEditorCommand, SERVER_NAME)
lx.bless(SetPythonCode, (SERVER_NAME + ".SetCode"))
lx.bless(SetErrorLine, (SERVER_NAME + ".SetLine"))
lx.bless(ResetPyMopColors, (SERVER_NAME + ".ResetColor"))
lx.bless(ExpandPythonCode, SERVER_NAME + ".expand")
lx.bless(SetGradient, SERVER_NAME + ".SetGradient")

# Initialize the listener to close any windows
scene_close_listener = PyMopSessionListener()
