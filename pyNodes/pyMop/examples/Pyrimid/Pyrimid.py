# Build Storage for point data
points_storage = storageObj("p", 3)

# Get Size Channel
size = userChannels["size"]

# Create list of all needed points
pntPosList = [(1, 0, 0), (0, 0, 1), (-1, 0, 0), (0, 0, -1), (0, 1, 0)]
# Create list containing lists of points used by polygons
polyList = [[0, 1, 2, 3], [4, 1, 0], [4, 2, 1], [4, 3, 2], [4, 0, 3]]

# Store point ID's in list
pntIDList = []
pntIDapp = pntIDList.append

# Loop Through each point position and create a new point
for pntPos in pntPosList:
    # multiply each value in list and return as list
    pntMult = [x * size for x in pntPos]
    # Create new point and append its ID
    pntIDapp(pointObj.New(pntMult))

# Define Face Type
polyType = lx.symbol.iPTYP_FACE

# Create Poly from each list within polyList
for poly in polyList:
    # return the ID for each index in polyList as list
    vertList = [pntIDList[x] for x in poly]
    # Update Storage Object
    utils.setStorage(points_storage, vertList)
    # Create New Poly
    newPoly = polyObj.New(polyType, points_storage, len(vertList), 0)
