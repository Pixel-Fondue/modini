# python
# This is to add custom classes to load into the python Mesh Op
import lx


class ExampleCustomClass(object):
    """ Example of a custom class for pyMop"""
    def __init__(self, message):
        self.message = message

    def printMessage(self):
        """ Method in custom class to write out the message to the console.

        Returns:
            None
        """
        lx.out(self.message)

    def setMessage(self, message):
        """ Method to store a message in the custom class.

        Args:
            message (str): The message to store in the custom class

        Returns:
            None
        """
        self.message = message
