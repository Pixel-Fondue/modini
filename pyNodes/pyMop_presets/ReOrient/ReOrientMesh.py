# Convert 3 points into matrix 3
def get_matrix(pnt_0, pnt_1, pnt_2):
    sub_1 = pnt_1 - pnt_0
    sub_2 = pnt_2 - pnt_0

    norm_1 = sub_1.normal()
    norm_2 = sub_2.normal()
    cross_1_2 = norm_1.cross(norm_2)
    norm_1_cross = cross_1_2.normal()
    cross_1_2_1 = norm_1.cross(norm_1_cross)

    mat = Matrix3([norm_1, norm_1_cross, cross_1_2_1])
    return mat


# Get Vector User Channels
vert_a = user_channels["vert_a"]
vert_b = user_channels["vert_b"]
vert_c = user_channels["vert_c"]
flip = user_channels["flip"]

# Initialize pointVisitor to use with selections
point_vis = point_visitor_obj(point_obj)
point_obj.Enumerate(sel_mode, point_vis, 0)
pnt_idx = point_vis.point_idx

# Get Target Points	
p_list = []
v_list = [vert_a, vert_b, vert_c]
if flip:
    v_list = reversed(v_list)
for p in v_list:
    point_obj.SelectByIndex(p)
    p_list.append(Vector3(point_obj.Pos()))

# Create Target vectors
targ_vect_A = Vector3(p_list[0].distanceBetweenPoints(p_list[1]), 0, 0)
targ_vect_b = Vector3(0, 0, 0)
targ_vect_c = Vector3(0, 0, p_list[2].distanceBetweenPoints(p_list[1]))

# Matrix to match
static_mat = get_matrix(targ_vect_A, targ_vect_b, targ_vect_c)
static_mat_inv = static_mat.inverted()
# Matrix of mesh
target_mat = get_matrix(p_list[0], p_list[1], p_list[2])
# Get Rotation Matrix
rot_mat = static_mat_inv * target_mat
# Get center of Static and Target
center = p_list[0] - targ_vect_A  # Vector3(0, 0, 0)
# Get Half Offset
offset_a = p_list[1].distanceBetweenPoints(p_list[0]) * 0.5
offset_b = p_list[1].distanceBetweenPoints(p_list[2]) * 0.5
# Add transforms to Rotation Matrix
mat_const = utils.make_transform(rot_mat, center)
mat_const[3][3] = 1.0  # PyMop Bug temp fix
# Invert Matrix
mat_const_inv = mat_const.inverted()
# Create a pivot matrix to offset matrix
piv_mat = utils.make_transform(Matrix3(), targ_vect_A)
piv_mat[3][3] = 1.0  # PyMop Bug temp fix
# Combine Matrices to finalize transform
trans_mat = mat_const * piv_mat
# Get the inverse
trans_mat_inv = trans_mat.inverted()

# Init Matrix multiplier
matrix_multiply = Matrix4._matrix_vectorMultiply

# Loop over all selected points
for p_idx in pnt_idx:
    point_obj.SelectByIndex(p_idx)
    # Get thje current point position
    new_pos = Vector3(point_obj.Pos())
    # Multiply with Matrix to move points and add offset to center
    new_pos = matrix_multiply(trans_mat_inv, new_pos) + Vector3(offset_a, 0, -offset_b)
    # Set the new point positions
    point_obj.SetPos(new_pos)
