# Build Storage for point data
points_storage = lx.object.storage()
points_storage.setType('p')

# Create New Points (pointObj already defined)
pointID_1 = pointObj.New((1, 0, 0))
pointID_2 = pointObj.New((0, 1, 0))
pointID_3 = pointObj.New((0, 0, 1))

# Define Face Type
polyType = lx.symbol.iPTYP_FACE

# Prep Points
newPolyPts = [pointID_1 , pointID_2 , pointID_3]
points_storage.setSize(len(newPolyPts ))
points_storage.set(newPolyPts)

# Create Poly (polyObj already defined)
newPoly = polyObj.New(polyType, points_storage, len(newPolyPts ),0)