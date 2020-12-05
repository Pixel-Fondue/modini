# get user channels
# python
grad_red = user_channels.get("color_ramp.R")
grad_green = user_channels.get("color_ramp.G")
grad_blue = user_channels.get("color_ramp.B")
min_dist = user_channels.get("min")
max_dist = user_channels.get("max")
loc_pos = Vector3()

# Create Storage Objects
vector_storage = utils.storage_obj("f", 3)

# Create RGB Map
color_map_id = map_obj.New(lx.symbol.i_VMAP_RGB, "Color_mOp")

for point_idx in range(mesh_obj.PointCount()):
    point_obj.SelectByIndex(point_idx)
    # Get the current point position
    point_pos = point_obj.Pos()
    # Get the Distance between the point an locator
    dist = Vector3(point_pos).distanceBetweenPoints(loc_pos)
    # Remap the value
    remap_val = utils.remap(dist, 0, 1, max_dist, min_dist, clamp=True, invert=True)
    # Get color from gradient.
    color = Vector3(grad_red.Generate(remap_val),
                    grad_green.Generate(remap_val),
                    grad_blue.Generate(remap_val))
    # Set gradient RGB color
    utils.set_storage(vector_storage, list(color))
    point_obj.SetMapValue(color_map_id, vector_storage)
