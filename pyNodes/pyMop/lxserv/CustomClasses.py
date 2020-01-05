# python
# This is to add custom classes to load into the python Mesh Op
import lx


class ExampleCustClass(object):

    def __init__(self, message):
        self.message = message

    def getMessage(self):
        lx.out(self.message)

    def setMessage(self, message):
        self.message = message
