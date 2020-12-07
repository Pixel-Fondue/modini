# python

mesh = self.mesh_list[0]

verts = mesh.PointCount()

setOutput(pyFloatOut, verts)


self.TagOutputs( ["TestChannel", "pyFloatOut"] )

