# Build Storage for point data
points_storage = utils.storage_obj("p")

# Create New Points (pointObj already defined)
pointID_1 = point_obj.New((1, 0, 0))
pointID_2 = point_obj.New((0, 1, 0))
pointID_3 = point_obj.New((0, 0, 1))

# Define Face Type
polyType = lx.symbol.iPTYP_FACE

# Prep Points
newPolyPts = [pointID_1, pointID_2, pointID_3]
utils.set_storage(points_storage, newPolyPts)

# Create Poly (polyObj already defined)
newPoly = poly_obj.New(polyType, points_storage, len(newPolyPts), 0)
