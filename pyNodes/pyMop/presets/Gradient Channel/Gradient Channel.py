# python
lift_grad = user_channels.get("lift")
multiplier = user_channels.get("multiplier")

# Loop Through all points
for point in range(mesh_obj.PointCount()):
    # Select Point
    point_obj.SelectByIndex(point)
    # Get Position as Vector3.
    cur_pos = point_obj.Pos()
    pnt_dist = Vector3().distanceBetweenPoints(cur_pos)
    pnt_weight = lift_grad.Generate(pnt_dist) + 1

    new_height = (pnt_weight + cur_pos[1]) * multiplier
    point_obj.SetPos((cur_pos[0], new_height, cur_pos[2]))
