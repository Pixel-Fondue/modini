# get user channels
loc_pos = get_vector_chan('pointPos', 'XYZ')
color_a = get_vector_chan("colorA", "RGB")
color_b = get_vector_chan("colorB", "RGB")

# Create Storage Objects
float_storage = utils.storage_obj("f", 1)
vector_storage = utils.storage_obj("f", 3)

# Create RGB Map
color_map_id = map_obj.New(lx.symbol.i_VMAP_RGB, "Color_mOp")
# Create Weight Map
weight_map_id = map_obj.New(lx.symbol.i_VMAP_WEIGHT, "Map_mOp")

for point_idx in range(mesh_obj.PointCount()):
    point_obj.SelectByIndex(point_idx)
    # Get the current point position
    point_pos = point_obj.Pos()
    # Get the Distance between the point an locator
    dist = Vector3(point_pos).distanceBetweenPoints(loc_pos)
    # Remap the value
    remap_val = utils.remap(dist, 0, 1, 0, 1, clamp=True, invert=True)
    # Set remapped weight value
    utils.set_storage(float_storage, remap_val)
    point_obj.SetMapValue(weight_map_id, float_storage)
    # Blend color.
    blend = color_a.lerp(color_b, remap_val)
    # Set lerp input RGB color
    utils.set_storage(vector_storage, list(blend))
    point_obj.SetMapValue(color_map_id, vector_storage)
