# python
"""
All resources needed to handle a custom logger.
"""
import lx


class LogTypes(object):
    """ Different logging types that can be displayed in the Modo console. """
    MSG_INFO = lx.symbol.e_INFO
    MSG_WARNING = lx.symbol.e_WARNING
    MSG_ERROR = lx.symbol.e_FAILED


class ModiniLog(object):
    # Use this for outputting to the Event Log using a specific system
    def __init__(self, log_name):
        self._log_srv = lx.service.Log()
        self._log_sys = self._log_srv.SubSystemLookup(log_name)
        self._last_entry = None
        self._parent_entry = None

    def log(self, msg, msg_type=LogTypes.MSG_INFO):
        # Make sure our message is a string.
        if isinstance(msg, str):
            msg = str(msg)

        # Add the message as a log entry.
        entry = self._log_srv.CreateEntryMessage(msg_type, msg)
        self._last_entry = entry
        if self._parent_entry is not None:
            self._parent_entry.AddEntry(entry)
        else:
            self._log_sys.AddEntry(entry)

    def log_parent(self, msg, msg_type=LogTypes.MSG_INFO):
        # Submit the log
        self.log(msg, msg_type)
        # Add log as parent
        self._parent_entry = self._last_entry

    def log_last(self, msg, msg_type=LogTypes.MSG_INFO):
        # Submit the log
        self.log(msg, msg_type)
        # Reset the log
        self.clear()

    def clear(self):
        # Remove parent log
        self._parent_entry = None
