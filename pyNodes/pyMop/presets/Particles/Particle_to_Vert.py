# Create Matrix Storage
Matrix_storage = utils.storageObj("f", 9)
# Create Transform Map
TransMapID = mapObj.New(1481003597, "Transform_mOp")

# loop through each connected particle item
for pSystem in particleList:
    # loop through each particle
    for particle in pSystem:
        # Get the POS attribute
        pPos = particle["POS"]
        # Get XFRM data and invert it
        ptclMat = invertXform(particle["XFRM"])
        # Create a new point from that position.
        newVert = pointObj.New(pPos)
        pointObj.Select(newVert)
        # add transform map
        Matrix_storage.set(ptclMat)
        pointObj.SetMapValue(TransMapID, Matrix_storage)
