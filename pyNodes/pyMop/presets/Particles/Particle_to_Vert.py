# Create Matrix Storage
Matrix_storage = utils.storage_obj("f", 9)
# Create Transform Map
TransMapID = map_obj.New(1481003597, "Transform_mOp")

# loop through each connected particle item
for pSystem in particle_list:
    # loop through each particle
    for particle in pSystem:
        # Get the POS attribute
        pPos = particle["POS"]
        # Get XFRM data and invert it
        ptclMat = utils.invert_xform(particle["XFRM"])
        # Create a new point from that position.
        newVert = point_obj.New(pPos)
        point_obj.Select(newVert)
        # add transform map
        Matrix_storage.set(ptclMat)
        point_obj.SetMapValue(TransMapID, Matrix_storage)
