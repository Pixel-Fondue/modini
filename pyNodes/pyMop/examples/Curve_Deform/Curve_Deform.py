# python
def LookAt(aim, up):
    z = aim.normal()
    x = up.cross(z).normal()
    y = z.cross(x)
    return Matrix3([x, y, z])


# Initialize pointVisitor
pointVis = pointVisitorObj(pointObj, 'pass', 'pass')
pointObj.Enumerate(0, pointVis, 0)
pntIndex = pointVis.pointIndex
# Get input Curves
curveBase = curveList[0].ByIndex(0)
curveTarg = curveList[1].ByIndex(0)

bFloat = userChannels['basicFloat']
bOffset = userChannels['offset']

# Get Curve Length
BaseLen = curveBase.Length()
TargLen = curveTarg.Length()

# Get Bounding Box
MeshBB = meshObj.BoundingBox(0)

# Get the size of each axis
# BBX = abs( MeshBB[0][0] - MeshBB[1][0] )
BBY = abs(MeshBB[0][1] - MeshBB[1][1])
# BBZ = abs( MeshBB[0][2] - MeshBB[1][2] )

# Remap the input to match the length of the curve
bFloat = utils.remap(bFloat, 0, BaseLen, 0, 100 + BBY)

yPos = None
pMat4 = None
# Loop through each point
for pInd in pntIndex:
    # Select the point
    pointObj.SelectByIndex(pInd)
    # Get the point position
    pPos = Vector3(pointObj.Pos())
    # Check to see if Ypos has changed
    if pPos.y != yPos:
        # Remap Position for curve fraction
        pFrac = utils.remap(pPos[1] + bFloat, 0, BBY, MeshBB[0][1], MeshBB[1][1], invert=False)
        # Get the base fraction position
        curveBase.SetLenFraction(pFrac / BaseLen)
        basePos = Vector3(curveBase.Position())
        baseTan = Vector3(curveBase.Tangent()).normal()
        # Get the target fraction position
        curveTarg.SetLenFraction(pFrac / (BaseLen + bOffset))
        targPos = Vector3(curveTarg.Position())
        # Get the aim direction vector
        pAim = targPos - basePos
        # Create a rotation matrix from the aim and tangent
        pMat3 = LookAt(pAim, baseTan)
        # Add additional rows
        pMat4 = Matrix4(pMat3)
        # Add Position to Matrix
        pMat4[3][0] = basePos[0]
        pMat4[3][1] = basePos[1]
        pMat4[3][2] = basePos[2]
        # Set Updates
        yPos = pPos.y

    # Flatten Direction Position
    pFlat = Vector3(pPos.x, 0.0, pPos.z)
    # Multiply the Flat Point by the matrix
    pFlat.mulByMatrixAsPoint(pMat4)
    # Update the points position
    pointObj.SetPos(pFlat)
