# This will flip selected edges
def list_rot(l, n):
    n = n % len(l)
    head = l[:n]
    l[:n] = []
    l.extend(head)
    return l

# Create a storage object to store a list of vertex id's
points_storage = utils.storage_obj("p")
spin_count = user_channels["Spin"]  # integer
flip_poly = user_channels["Flip"]  # Bool
# Edge Accessor
edge_obj = lxu.object.Edge(mesh_obj.EdgeAccessor())

# Custom Visitor data.
init_ext = """
self.edge_ids = []
"""
eval_ext = """
self.edge_ids.append(self.item.ID())
"""
# Initialize edge_visitor_obj (For selections)
edge_vis = visitor_obj(edge_obj, init_extra=init_ext, eval_extra=eval_ext)
# Using the poly object, enumerate over selected polygons.
edge_obj.Enumerate(sel_mode, edge_vis, 0)
# Get the list of selected id's from the visitor
edge_ids = edge_vis.edge_ids

# Iterate over each poly id and flip
for edge in edge_ids:
    edge_obj.Select(edge)
    if edge_obj.PolygonCount() == 2:
        # Get edge start and end points
        start_e, end_e = edge_obj.Endpoints()

        poly_a_id = edge_obj.PolygonByIndex(0)
        poly_b_id = edge_obj.PolygonByIndex(1)
        poly_a_verts = []
        poly_b_verts = []

        for poly_id, poly_verts in [[poly_a_id, poly_a_verts], [poly_b_id, poly_b_verts]]:
            poly_obj.Select(poly_id)
            vert_count = poly_obj.VertexCount()
            polyVertApp = poly_verts.append
            for vert in range(vert_count):
                vertID = poly_obj.VertexByIndex(vert)
                point_obj.Select(vertID)
                polyVertApp(int(vertID))

        # reorient points

        list_rot(poly_a_verts, poly_a_verts.index(start_e))
        list_rot(poly_b_verts, poly_b_verts.index(start_e))

        if poly_a_verts[1] == int(end_e):
            poly_a_verts.reverse()
            list_rot(poly_a_verts, poly_a_verts.index(start_e))
        if poly_b_verts[1] == int(end_e):
            poly_b_verts.reverse()
            list_rot(poly_b_verts, poly_b_verts.index(start_e))

        # Check if same start
        if poly_a_verts[0] == poly_b_verts[0]:
            poly_b_verts.reverse()

        # Make master list
        shared_list = list(poly_a_verts)
        for i, p in enumerate(poly_b_verts):
            if i == 0 or i == len(poly_b_verts) - 1:
                pass
            else:
                shared_list.append(p)

        # print sharedList
        list_rot(shared_list, spin_count)
        shared_list.append(shared_list[0])

        # Update Lists
        nPolyAVerts = shared_list[:len(poly_a_verts)]
        nPolyBVerts = shared_list[len(poly_a_verts) - 1:]

        # check Face Dir
        if flip_poly:
            nPolyAVerts.reverse()
            nPolyBVerts.reverse()
        # Update Polygon vert lists
        utils.set_storage(points_storage, nPolyAVerts)
        poly_obj.Select(poly_a_id)
        poly_obj.SetVertexList(points_storage, points_storage.size(), False)

        utils.set_storage(points_storage, nPolyBVerts)
        poly_obj.Select(poly_b_id)
        poly_obj.SetVertexList(points_storage, points_storage.size(), False)


# Tell Pymop to update UVs or it will crash
mesh_obj.SetMeshEdits(lx.symbol.f_MESHEDIT_MAP_UV)