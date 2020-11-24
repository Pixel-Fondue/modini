# Get User Channels
pCount = userChannels["pCount"]  # integer
slideOffset = userChannels["slideOffset"]  # Float
normalize = userChannels["normal"]  # integer
useTime = userChannels["useTime"]  # Boolean
timeMult = userChannels["timeMult"]  # Boolean

# Create Normal Storage
NormStorage = lx.object.storage("f", 3)
# Create Normal Map
NormMap = mapObj.New(lx.symbol.i_VMAP_NORMAL, "Aim Normal")

# Get input Curves
curveBase = curveList[0].ByIndex(0)
curveTarget = curveList[1].ByIndex(0)

# If time is checked, apply offset.
slideOffset += (Time * timeMult) if useTime else 0

# Define Point groups
cBasePoints = []
cTargetPoints = []
# Get Curve positions
for curveSet in [[cBasePoints, curveBase], [cTargetPoints, curveTarget]]:
    # loop Through particle Count
    for i in range(0, pCount):
        i = i + slideOffset
        curveSet[1].SetLenFraction(float(i) / (pCount - 1) % (1 + (1.0 / (pCount - 1))))
        curveSet[0].append(curveSet[1].Position())

# For every point on the base create a new Vert and add the normal
for cnt, Pos in enumerate(cBasePoints):
    # Create New Point
    nPoint = pointObj.New(Pos)
    pointObj.Select(nPoint)
    # Subtract target point from base point to get Normal
    rawPointVect = Vector3(cTargetPoints[cnt]) - Vector3(Pos)
    # Check normalization
    if normalize:
        rawPointVect.normalize()
    # Add the normal to the NormalMap
    NormStorage.set(rawPointVect)
    pointObj.SetMapValue(NormMap, NormStorage)
