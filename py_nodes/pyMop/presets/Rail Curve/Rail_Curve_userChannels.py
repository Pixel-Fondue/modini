# Get User Channels
pnt_count = user_channels.get("pCount")
slide_offset = user_channels.get("slideOffset")
normalize = user_channels.get("normal")
use_time = user_channels.get("useTime")
time_mult = user_channels.get("timeMult")

# Create Normal Storage
norm_storage = lx.object.storage("f", 3)
# Create Normal Map
norm_map = map_obj.New(lx.symbol.i_VMAP_NORMAL, "Aim Normal")

# Get input Curves
curve_base = curve_list[0].ByIndex(0)
curve_target = curve_list[1].ByIndex(0)

# Check to see if time is checked and apply
if use_time:
    slide_offset += (scene_time * time_mult)

# Define Point groups
base_points = []
target_points = []
# Get Curve positions
for curve_set in [[base_points, curve_base], [target_points, curve_target]]:
    # loop Through particle Count
    for i in range(0, pnt_count):
        i = i + slide_offset
        # Set the fraction along the curve to get the position from.
        curve_set[1].SetLenFraction(float(i) / (pnt_count - 1) % (1 + (1.0 / (pnt_count - 1))))
        curve_set[0].append(curve_set[1].Position())

# For every point on the base create a new Vert and add the normal
for cnt, pos in enumerate(base_points):
    # Create New Point
    nPoint = point_obj.New(pos)
    point_obj.Select(nPoint)
    # Subtract target point from base point to get Normal
    raw_point_vect = Vector3(target_points[cnt]) - Vector3(pos)
    # Check normalization
    if normalize:
        raw_point_vect.normalize()
    # Add the normal to the NormalMap
    norm_storage.set(raw_point_vect)
    point_obj.SetMapValue(norm_map, norm_storage)
