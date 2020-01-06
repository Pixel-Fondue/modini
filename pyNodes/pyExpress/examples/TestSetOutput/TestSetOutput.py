# python

mesh = self.meshList[0]

verts = mesh.PointCount()

setOutput(pyFloatOut, verts)


self.TagOutputs( ["TestChannel", "pyFloatOut"] )

