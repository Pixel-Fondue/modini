# Set Points to matrix

# Get the matrix Channel
transMat = userChannels.get('TransformMat')

# Initialize pointVisitor
pointVis = pointVisitorObj(pointObj, 'pass', 'pass')
pointObj.Enumerate(mode, pointVis, 0)
pntIndex = pointVis.pointIndex

# Loop over all points and multiply them by the matrix.
for pInd in pntIndex:
    pointObj.SelectByIndex(pInd)
    # Get the current point position
    pPos = pointObj.Pos()
    # Multiply with Matrix to move points
    nPos = transMat.MultiplyVector(pPos)
    # Set the new point positions
    pointObj.SetPos(nPos)
