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
        self.log_srv = lx.service.Log()
        self.log_sys = self.log_srv.SubSystemLookup(log_name)

    def log(self, msg, msg_type=None, parent=None):
        """Logs the message directly to the event log, no parent.

        Args:
            msg (any): The object you wish to add to the event log.
            msg_type (int): The Type of message to display.
            parent (lxu.object.LogEntry): The entry to add this message to.

        Returns:
            entry (lxu.object.LogEntry): The log entry object.
        """
        msg = self.sanitize(msg)
        # Set the message type.
        if parent:
            # Get the type from the parent if not being overwritten.
            msg_type = msg_type if msg_type else parent.Type()
        else:
            # Set the default type if no parent and no type passed in.
            msg_type = msg_type if msg_type else LogTypes.MSG_INFO
        # Add the message as a log entry.
        entry = self.log_srv.CreateEntryMessage(msg_type, msg)
        if parent:
            parent.AddEntry(entry)
        else:
            self.log_sys.AddEntry(entry)

        return entry

    @staticmethod
    def sanitize(msg):
        """Sanitize the message to make sure it can be printed in the event log.

        Args:
            msg (any): The message to sanitize for printing to the log.

        Returns:
            msg (str): The sanitized message.
        """
        # Make sure our message is a string.
        if not isinstance(msg, str):
            # Since we need a string to print in the log and our value is not a string,
            # Get the representation of the object passed in.
            msg = repr(msg)
        return msg
