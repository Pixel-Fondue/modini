# Build Storage for point data
points_storage = utils.storage_obj("p")

# Create New Points (pointObj already defined)
pointID_1 = point_obj.New((1, 0, 0))
pointID_2 = point_obj.New((0, 1, 0))
pointID_3 = point_obj.New((0, 0, 1))

# Define Face Type
poly_type = lx.symbol.iPTYP_FACE

# Prep Points
new_poly_pts = [pointID_1, pointID_2, pointID_3]
utils.set_storage(points_storage, new_poly_pts)

# Create Poly (polyObj already defined)
new_poly = poly_obj.New(poly_type, points_storage, len(new_poly_pts), 0)
