from itertools import combinations

# Get the size to build the Icosahedron with.
edge_len = user_channels.get("size", 1)
# Get is the user wants to see the debugging info.
info = user_channels.get("info", 0)
# Create storage object to hold point information.
pnt_store = utils.storage_obj("p", 3)
# Get the poly types needed for creation.
face_type = lx.symbol.iPTYP_FACE
line_type = lx.symbol.iPTYP_LINE


def rotate(vector, value):
    """ Rotate the order of a list by the value amount. """
    return Vector3(vector[-value:] + vector[:-value])


def are_close(*values):
    """ Determine if all values are within a small range. """
    diffs = []
    for i, j in combinations(values, 2):
        diffs.append(abs(i - j))
    if max(diffs) <= 0.001:
        return True
    else:
        return False


def is_flipped(v1, v2, v3):
    """ Using the vectors, determine if the order of flipped
    by checking the angles.
    """
    edge1 = v1 - v2
    edge2 = v1 - v3
    # Get the normal of the tri using the cross product.
    normal = edge1.cross(edge2)
    # If the angle is over 90, the poly is flipped.
    return math.degrees(normal.angle(i)) >= 90


# Get the edge information
edge_half = edge_len * 0.5

# Get golden ratio.
golden = (1 + 5 ** 0.5) / 2.0
golden_edge = edge_len * (golden - 1)
golden_half = golden_edge * 0.5
# Golden rectangle start vector
rec_vector = (edge_half, golden_half, 0)
# Coordinate multipliers
coords = [(-1,  1, 0),
          ( 1,  1, 0),
          ( 1, -1, 0),
          (-1, -1, 0)]


points = []
verts = []
# Build Golden Rectangles.
for axis in range(3):
    # Get the current axis rotation.
    cur_vector = rotate(rec_vector, axis)
    # Use the coords to multiply the new vector.
    for coord in coords:
        # Rotate the coord to match the axis and multiply.
        cur_coord = rotate(coord, axis) * cur_vector
        # Store information for Icosahedron construction.
        points.append(cur_coord)
        verts.append(point_obj.New(cur_coord))
    if info:
        # If we are displaying the info, show the golden rectangles.
        utils.set_storage(pnt_store, verts[-4:])
        poly_obj.New(face_type, pnt_store, pnt_store.size(), True)

if info:
    pairs = []
    # Get each possible combination of 2 points.
    for i, j in combinations(points, 2):
        # Get the distance between the two points
        dist = (i-j).length()
        # If the distance is close to the short edge.
        if are_close(dist, golden_edge):
            # These match, get the verts
            vert_pair = [verts[points.index(v)] for v in [i, j]]
            # Update the storage object with the point ID's
            utils.set_storage(pnt_store, vert_pair)
            # Create a new polygon line to connect the points.
            poly_obj.New(line_type, pnt_store, pnt_store.size(), False)
else:
    tri_pair = []
    # Get each possible combination of 3 points.
    for i, j, k in combinations(points, 3):
        # Get the length of each pair.
        dist1 = (i-j).length()
        dist2 = (j-k).length()
        dist3 = (k-i).length()
        # Check if all match along with the golden edge.
        if are_close(dist1, dist2, dist3, golden_edge):
            # Check the winding of the points.
            flip = is_flipped(i, j, k)
            # Get the vert from the points.
            vert_pair = [verts[points.index(v)] for v in [i, j, k]]
            # Update the storage with the new points.
            utils.set_storage(pnt_store, vert_pair)
            # Create a new Icosahedron face.
            poly_obj.New(face_type, pnt_store, pnt_store.size(), flip)
