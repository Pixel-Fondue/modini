# Create a storage object to store a list of vertex id's
points_storage = utils.storage_obj("p")

# Initialize poly_visitor_obj (For selections)
poly_vis = poly_visitor_obj(poly_obj)
# Using the poly object, enumerate over selected polygons.
poly_obj.Enumerate(sel_mode, poly_vis, 0)
# Get the list of selected id's from the visitor
poly_ids = poly_vis.poly_id

# Iterate over each poly id and flip
for poly in poly_ids:
    # select poly by id
    poly_obj.Select(int(poly))
    vert_list = []
    # Get poly verts associated with the selected polygon.
    for vert_idx in range(poly_obj.VertexCount()):
        point_obj.SelectPolygonVertex(poly, vert_idx)
        vert_list.append(point_obj.ID())
    # Store Vert ID's
    utils.set_storage(points_storage, vert_list)
    # Update polygons vertex list and reverse it
    poly_obj.SetVertexList(points_storage, len(vert_list), True)
