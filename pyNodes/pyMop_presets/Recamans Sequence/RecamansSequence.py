# python
iterations = user_channels["iterations"]
subdivisions = user_channels["subdivisions"]
# variables A
sequence = [0]
seq_app = sequence.append
in_list = False
n = 1

# Recaman's Sequence
while n <= iterations:
    a = sequence[n - 1] - n
    # if met, stay negative else go positive
    if (a > 0) and (a not in sequence):
        pass
    else:
        a = sequence[n - 1] + n
    # append to list
    seq_app(a)
    n += 1

# variables B
prev_num = 0
prev_distance = 0
direction = 1
angle_increment = math.pi / float(subdivisions)
pnt_store = utils.storage_obj('p')
face_type = lx.symbol.iPTYP_CURVE

# Loop though sequence
for a in sequence:
    if a > 0:
        # Get distance
        dist = a - prev_num
        # if second step in positive direction
        if (dist > 0) and (prev_distance > 0):
            # invert Direction
            direction *= -1.0
        # if second step in negative direction
        if (dist > 0) and (prev_distance > 0):
            # invert Direction
            direction *= -1.0
        # SemiCircle variables
        rad = dist * 0.5
        ctr = Vector3(a - rad, 0, 0)
        pnts = []
        pnt_app = pnts.append
        angle = 0.0

        # SemiCircle calculate
        while angle <= math.pi:
            x = math.cos(angle) * rad
            y = math.sin(angle) * rad * direction
            offset = Vector3(x, y, 0)
            pos = ctr + offset
            # Create New Point
            newPt = point_obj.New(pos)
            pnt_app(newPt)
            # update Angle
            angle += angle_increment

        prev_distance = dist
        # Set Poly Storage
        utils.set_storage(pnt_store, pnts)
        # Build curve
        poly_obj.New(face_type, pnt_store, pnt_store.size(), True)
    # set previous Number
    prev_num = a
