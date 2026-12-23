pnt_count = mesh_obj.PointCount()
matrix_mult = Matrix4._matrix_vectorMultiply

# loop through each connected particle item
for ptcl_sys in particle_list:
    # loop through each particle
    for particle in ptcl_sys:
        # Get the POS particle attribute
        ptcl_pos = particle.get("pos")
        # Get the XFRM particle attribute
        ptcl_mat = utils.list_to_mat(particle.get("xfrm"))
        # create a transform matrix
        trans_mat = utils.make_transform(ptcl_mat.inverted(), ptcl_pos)
        # Get Point count of mesh Input 0
        mesh_pnt_count = mesh_list[0].PointCount()
        # Merge the mesh into the meshObj
        mesh_obj.Merge(mesh_list[0], lx.symbol.f_MESHMERGE_ALL)
        # Get Id's for setting position
        point_offset = mesh_obj.PointCount() - mesh_pnt_count
        for mesh_pnt in range(mesh_pnt_count):
            # Select the new point
            point_obj.SelectByIndex(point_offset + mesh_pnt)
            # Multiply Ne points position py the particles transform
            new_pos = matrix_mult(trans_mat, point_obj.Pos())
            # Set the new Position
            point_obj.SetPos(new_pos)
