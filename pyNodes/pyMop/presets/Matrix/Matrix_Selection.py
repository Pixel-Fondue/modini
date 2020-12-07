# Get the matrix Channel
transMat = user_channels.get('TransformMat')

# Initialize pointVisitor
point_vis = point_visitor_obj(point_obj)
point_obj.Enumerate(sel_mode, point_vis, 0)
pnt_index = point_vis.point_idx

# Loop over all points and multiply them by the matrix.
for p_idx in pnt_index:
    point_obj.SelectByIndex(p_idx)
    # Get the current point position
    cur_pos = point_obj.Pos()
    # Multiply with Matrix to move points
    new_pos = transMat.MultiplyVector(cur_pos)
    # Set the new point positions
    point_obj.SetPos(new_pos)
