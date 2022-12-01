# python
# This is to add custom classes to load into the python Mesh Op
from lx import out


class ExampleCustomClass(object):
    """Example of a custom class for pyMop"""
    def __init__(self, message: str):
        self.message = message

    def printMessage(self) -> None:
        """ Method in custom class to write out the message to the console.

        Returns:
            None
        """
        out(self.message)

    def setMessage(self, message: str) -> None:
        """ Method to store a message in the custom class.

        Args:
            message (str): The message to store in the custom class

        Returns:
            None
        """
        self.message = message
