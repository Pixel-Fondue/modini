# Get the user falloff input index
falloff_id = user_channels.get("falloff_input")
# Get First Falloff Item
falloff = falloff_list[falloff_id]

# Loop Through all points
for point in range(mesh_obj.PointCount()):
    # Select Point
    point_obj.SelectByIndex(point)
    # Get Position as Vector3.
    cur_pos = point_obj.Pos()
    # Multiply by the meshOps matrix to get world pos.
    mult_pos = mop_matrix.MultiplyVector(cur_pos)
    # Get Falloff weight and add 1.0 to normalize.
    weight = falloff.WeightF(mult_pos, 0, 0) + 1.0
    # Multiply position and weight
    point_obj.SetPos(Vector3(mult_pos) * weight)
