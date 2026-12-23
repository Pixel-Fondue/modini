# Create method to convert direction and up vector to a matrix.
def LookAt(aim, up):
    z = aim.normal()
    x = up.cross(z).normal()
    y = z.cross(x)
    return Matrix3([x, y, z])


# Initialize pointVisitor
point_vis = point_visitor_obj(point_obj)
point_obj.Enumerate(0, point_vis, 0)
pnt_idx = point_vis.point_idx
# Get input curves
curve_base = curve_list[0].ByIndex(0)
curve_targ = curve_list[1].ByIndex(0)

b_float = user_channels["basicFloat"]
b_offset = user_channels["offset"]

# Get Curve Length
base_len = curve_base.Length()
targ_len = curve_targ.Length()

# Get Bounding Box
mesh_bb = mesh_obj.BoundingBox(0)

# Get the size of each axis (just using y in this case)
# bb_x = abs( mesh_bb[0][0] - mesh_bb[1][0] )
bb_y = abs(mesh_bb[0][1] - mesh_bb[1][1])
# bb_z = abs( mesh_bb[0][2] - mesh_bb[1][2] )

# Remap the input to match the length of the curve
b_float = utils.remap(b_float, 0, base_len, 0, 100 + bb_y)

y_pos = None
p_mat4 = None
# Loop through each point
for p_idx in pnt_idx:
    # Select the point
    point_obj.SelectByIndex(p_idx)
    # Get the point position
    cur_pos = Vector3(point_obj.Pos())
    # Check to see if Ypos has changed
    if cur_pos.y != y_pos:
        # Remap position for curve fraction
        pnt_frac = utils.remap(cur_pos[1] + b_float, 0, bb_y, mesh_bb[0][1], mesh_bb[1][1])
        # Get the base fraction position
        curve_base.SetLenFraction(pnt_frac / base_len)
        base_pos = Vector3(curve_base.Position())
        base_tan = Vector3(curve_base.Tangent()).normal()
        # Get the target fraction position
        curve_targ.SetLenFraction(pnt_frac / (base_len + b_offset))
        targ_pos = Vector3(curve_targ.Position())
        # Get the aim direction vector
        pnt_aim = targ_pos - base_pos
        # Create a rotation matrix from the aim and tangent
        p_mat3 = LookAt(pnt_aim, base_tan)
        # Add additional rows
        p_mat4 = Matrix4(p_mat3)
        # Add Position to Matrix
        p_mat4[3][0] = base_pos[0]
        p_mat4[3][1] = base_pos[1]
        p_mat4[3][2] = base_pos[2]
        # Set Updates
        y_pos = cur_pos.y

    # Flatten Direction Position
    pnt_flat = Vector3(cur_pos.x, 0.0, cur_pos.z)
    # Multiply the Flat Point by the matrix
    pnt_flat.mulByMatrixAsPoint(p_mat4)
    # Update the points position
    point_obj.SetPos(pnt_flat)
