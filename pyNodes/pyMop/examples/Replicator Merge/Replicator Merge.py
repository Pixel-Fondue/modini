sCount = meshObj.PointCount()
matrixMult = Matrix4._matrix_vectorMultiply

# loop through each connected particle item
for pSystem in particleList:
    # loop through each particle
    for particle in pSystem:
        # Get the POS particle attribute
        pPos = particle['POS']
        # Get the XFRM particle attribute
        ptclMat = utils.invertXform(particle['XFRM'], asList=False)
        # create a transform matrix
        transMat = utils.makeTransform(ptclMat.inverted(), pPos)

        # Get Point count of mesh Input 0
        mPCnt = meshList[0].PointCount()
        # Merge the mesh into the meshObj
        meshObj.Merge(meshList[0], lx.symbol.f_MESHMERGE_ALL)
        # Get Id's for setting position
        sID = meshObj.PointCount() - mPCnt
        for mPoint in range(mPCnt):
            # Select the new point
            pointObj.SelectByIndex(sID + mPoint)
            # Multiply Ne points position py the particles transform
            nPos = utils.matrixMult(transMat, pointObj.Pos())
            # Set the new Position
            pointObj.SetPos(nPos)
