# Build Storage for point data
points_storage = utils.storage_obj('p', 3)

# Get Size Channel
size = user_channels.get("size", 1)

# Create list of all needed points
point_data = [(1, 0, 0), (0, 0, 1), (-1, 0, 0), (0, 0, -1), (0, 1, 0)]
# Create list containing lists of points used by polygons
poly_data = [[0, 1, 2, 3], [4, 1, 0], [4, 2, 1], [4, 3, 2], [4, 0, 3]]

# Store point ID's in list
pnt_ids = []
pnt_id_app = pnt_ids.append

# Loop Through each point position and create a new point
for pnt_pos in point_data:
    # multiply each value in list and return as list
    pnt_mult = [x * size for x in pnt_pos]
    # Create new point and append its ID
    pnt_id_app(point_obj.New(pnt_mult))

# Define Face Type
poly_type = lx.symbol.iPTYP_FACE

# Create Poly from each list within polyList
for poly in poly_data:
    # return the ID for each index in polyList as list
    verts = [pnt_ids[x] for x in poly]
    # Update Storage Object
    utils.set_storage(points_storage, verts)
    # Create New Poly
    new_poly = poly_obj.New(poly_type, points_storage, len(verts), 0)
