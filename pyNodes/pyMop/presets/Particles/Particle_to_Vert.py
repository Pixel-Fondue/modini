# Create Matrix Storage
matrix_storage = utils.storage_obj("f", 9)
# Create Transform Map
trans_map_id = map_obj.New(1481003597, "Transform_mOp")

# loop through each connected particle item
for ptcl_sys in particle_list:
    # loop through each particle
    for particle in ptcl_sys:
        # Get the position attribute
        ptcl_pos = particle["pos"]
        # Get matrix data
        ptcl_mat = particle["xfrm"]
        # Create a new point from that position.
        new_vert = point_obj.New(ptcl_pos)
        point_obj.Select(new_vert)
        # add transform map
        matrix_storage.set(ptcl_mat)
        point_obj.SetMapValue(trans_map_id, matrix_storage)
