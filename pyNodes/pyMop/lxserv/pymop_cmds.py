# python
from lx import command, symbol, service, result, bless
from lxu.object import Message
from lxu.command import BasicCommand
from lxifc import SessionListener

from pymop import gui
from pymop import utils
from pymop.command import ModiniCommand

SERVER_NAME = "PythonMeshOpEditor"


class PyMopSessionListener(SessionListener):
    """The session listener provides information about application startup and shutdown.

    Notes:
        A "session" is defined as the time the app is running, from when it starts to when it exits.
    """

    def __init__(self):
        """Initialization of the PyMOp Session Listener."""
        svc_listen = service.Listener()
        svc_listen.AddListener(self)

    def sesl_SystemReady(self) -> None:
        """This is called after any startup commands have executed, and just before the application
            main loop starts, and indicates that the application is fully initialized and ready.
        """
        print("PyMop Bootup")

    def sesl_CheckQuitUI(self, aborted: bool) -> bool:
        """This is called when the app's UI is told to quit.

        Notes:
            This runs usually because the user tried to close the main window or chose Quit from
            the system menu. Most importantly, the main window is still open at this time, and
            the listener can open dialogs and is able to abort the quit by returning LXe_FALSE.

        Args:
            aborted (bool): If the Quit UI was aborted by the user.

        Returns:
            (bool): True is modo can shut down or false if you want to hijack the shutdown.
        """
        # Make sure all of our windows are closed.
        for top in utils.QT_APP.topLevelWidgets():
            if top.windowTitle().startswith("PyMOp Editor"):
                top.close()
        print("PyMop Shutdown")
        return result.OK


class PyMopEditorCommand(ModiniCommand):
    """Basic command that will open the editor window."""

    def __init__(self):
        """Initialization of the PyMOp editor command."""
        super(PyMopEditorCommand, self).__init__()

    def cmd_Flags(self) -> int:
        """Modo Override: Set the internal flags of the command.

        Notes:
            No need to undo or show the command in the event log, so we run it silently.

        Returns:
            (int): The quiet flag
        """
        return symbol.fCMD_QUIET

    def basicEnable(self, msg: Message) -> bool:
        """Modo Override: Determines if the command is enabled or disabled.

        Args:
            msg (Message): The commands message object
        """
        return True

    def basic_Execute(self, msg: Message, flags: int) -> None:
        """Modo Override: Launches the editor for the selected Python Mesh Operator.

        Args:
            msg (Message): The commands message object
            flags (int): The int result of cmd_Flags()
        """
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


class ResetPyMopColors(ModiniCommand):
    """Basic command that will set the editors colors back to default."""

    def __init__(self):
        super(ResetPyMopColors, self).__init__()

    def cmd_Flags(self) -> int:
        """Modo Override: Set the internal flags of the command.

        Notes:
            Allows for command to be undoable.

        Returns:
            (int): The quiet flag
        """
        return symbol.fCMD_MODEL | symbol.fCMD_UNDO

    def basic_Enable(self, msg: Message) -> bool:
        """Modo Override: Determines if the command is enabled or disabled.

        Args:
            msg (Message): The commands message object
        """
        return True

    def basic_Execute(self, msg, flags) -> None:
        """Modo Override: Resets all pymop colors.

        Args:
            msg (Message): The commands message object
            flags (int): The int result of cmd_Flags()
        """
        command("user.value", name="pyMop.Keyword", value="0.5765 0.7804 0.3882")
        command("user.value", name="pyMop.operator", value="0.9098 0.8863 0.7176")
        command("user.value", name="pyMop.brace", value="0.9098 0.8863 0.7177")
        command("user.value", name="pyMop.def", value="0.4039 0.549 0.6941")
        command("user.value", name="pyMop.class", value="0.6275 0.5098 0.7412")
        command("user.value", name="pyMop.string", value="0.9255 0.4628 0.0")
        command("user.value", name="pyMop.string2", value="0.7 0.76 0.82")
        command("user.value", name="pyMop.comment", value="0.4 0.4549 0.4824")
        command("user.value", name="pyMop.whitespace", value="0.2586 0.2972 0.3165")
        command("user.value", name="pyMop.self", value="0.4 0.851 0.9373")
        command("user.value", name="pyMop.predef", value="0.4 0.851 0.9373")
        command("user.value", name="pyMop.numbers", value="1.0 0.8039 0.1333")


class SetPythonCode(ModiniCommand):
    """Basic command that sets code for the given operator."""

    def __init__(self):
        """Initialization of the Set Python Code Command"""
        super(SetPythonCode, self).__init__()

        self.idx_op_id = self.add_arg("meshOpID", symbol.sTYPE_STRING)
        self.idx_code = self.add_arg("pythonCode", symbol.sTYPE_STRING)
        # Make code optional, by default we will set the code on utils.ACTIVE_PYMOP_CODE
        self.dyna_SetFlags(self.idx_code, symbol.fCMDARG_OPTIONAL)

    def cmd_Flags(self) -> int:
        """Modo Override: Set the internal flags of the command.

        Notes:
            Allows for command to be undoable.

        Returns:
            (int): The quiet flag
        """
        return symbol.fCMD_MODEL | symbol.fCMD_UNDO

    def basic_Enable(self, msg: Message) -> bool:
        """Modo Override: Determines if the command is enabled or disabled.

        Args:
            msg (Message): The commands message object
        """
        return True

    def basic_Execute(self, msg: Message, flags: int) -> None:
        """Modo Override: Sets the python code for the PyMOp object.

        Args:
            msg (Message): The commands message object
            flags (int): The int result of cmd_Flags()
        """
        if self.dyna_IsSet(self.idx_op_id):
            # Get the item id to set the code on.
            item_id = self.dyna_String(self.idx_op_id, 0)
            item = utils.get_scene_item(item_id)
            if self.dyna_IsSet(self.idx_code):
                # If we are passing in code, use that instead.
                code = self.dyna_String(self.idx_code, "# python")
            else:
                code = utils.ACTIVE_PYMOP_CODE
            print("setting:", item, item.Ident())
            try:
                utils.set_channel(item, "code", code)
            except Exception as e:
                print(e)


class SetErrorLine(ModiniCommand):
    """Basic command that sets the error line on the given operator."""

    def __init__(self):
        """Initialization of the Set Error Line command."""
        super(SetErrorLine, self).__init__()

        self.idx_op_id = self.add_arg("meshOpID", symbol.sTYPE_STRING)
        self.idx_line_id = self.add_arg("lineID", symbol.sTYPE_STRING)

    def cmd_Flags(self):
        """Modo Override: Set the internal flags of the command.

        Notes:
            Allows for command to be undoable.

        Returns:
            (int): The quiet flag
        """
        return symbol.fCMD_QUIET

    def basic_Enable(self, msg: Message) -> bool:
        """Modo Override: Determines if the command is enabled or disabled.

        Args:
            msg (Message): The commands message object
        """
        return True

    def basic_Execute(self, msg: Message, flags: int) -> None:
        """Modo Override: Sets the error line for the PyMOp object.

        Args:
            msg (Message): The commands message object
            flags (int): The int result of cmd_Flags()
        """
        item_id = self.dyna_String(self.idx_op_id, 0)
        line = self.dyna_String(self.idx_line_id, 0)

        # update the Error dict.
        utils.ERRORS[item_id] = line

        item = utils.get_scene_item(item_id)
        gui.set_editor_error(item.UniqueName(), line)


bless(PyMopEditorCommand, SERVER_NAME)
bless(SetPythonCode, f"{SERVER_NAME}.SetCode")
bless(SetErrorLine, f"{SERVER_NAME}.SetLine")
bless(ResetPyMopColors, f"{SERVER_NAME}.ResetColor")

# Initialize the listener to close any windows
scene_close_listener = PyMopSessionListener()
