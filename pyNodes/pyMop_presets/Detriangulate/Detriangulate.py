# This will create an edge selection set that you can 
# then use with a delete node and select by selection set.

# Create Empty Storage object
edge_store = utils.storage_obj("f", 0)
# Get the name of the selection set, if not set, use default
set_name = user_channels.get("selection_set", "TriEdgeSel_mOp")

# Create Selection Set
edge_sel_set = map_obj.New(lx.symbol.i_VMAP_EPCK, set_name)

# Initialize pointVisitor (For selections)
poly_vis = poly_visitor_obj(poly_obj)
poly_obj.Enumerate(sel_mode, poly_vis, 0)
ply_id = poly_vis.poly_id
ply_app = ply_id.append

# Loop through polys
while len(ply_id) > 0:
    try:  # Error if there are no more polys
        poly_a = ply_id.pop()
        poly_b = ply_id.pop()
    except IndexError:
        break
    # Select the first poly
    poly_obj.Select(int(poly_a))
    # Get the edge that is between them
    shared_edge = poly_obj.SharedEdge(poly_b)
    # If Shared edge exists
    if shared_edge:
        # Select the edge
        edge_obj.Select(shared_edge)
        # Add Edge to pick map
        edge_obj.SetMapValue(edge_sel_set, edge_store)
    else:
        # Otherwise Re-Add poly_b to the list
        ply_app(poly_b)
