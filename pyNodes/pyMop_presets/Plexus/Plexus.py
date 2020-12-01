import random
from random import shuffle


def calc_dist(p1, p2):
    import math
    return math.sqrt((p2[0] - p1[0]) ** 2 +
                     (p2[1] - p1[1]) ** 2 +
                     (p2[2] - p1[2]) ** 2)


# Get user channels
seed = user_channels["seed"]
dist = user_channels["dist"]
count = user_channels["count"]

# create point storage
pnt_store = utils.storage_obj("p", 3)
vert_list = []
vert_list_app = vert_list.append
vert_pos = []
vert_pos_app = vert_pos.append
vert_dict = {}

# loop through each connected particle item
for pSystem in particle_list:
    # loop through each particle
    for particle in pSystem:
        # Get the POS attribute
        pPos = particle["pos"]
        # Create a new point from that position.
        nPnt = point_obj.New(pPos)
        vert_list_app(nPnt)
        vert_pos_app(pPos)
        vert_dict[nPnt] = 0


# Set Random Seed
random.seed(seed)

if len(vert_list):
    # Pack lists into single list
    zip_shuffle = list(zip(vert_list, vert_pos))
    # Randomize Single List
    shuffle(zip_shuffle)
    # Unpack Lists
    vert_list, vert_pos = zip(*zip_shuffle)

    # Loop over all verts
    for i, vert in enumerate(vert_list):
        m_count = 0
        # Get stored position
        pos = vert_pos[i]
        # Get connection count
        p_count = vert_dict[vert]
        # If connection limit reached
        if p_count <= count:
            for s, s_vert in enumerate(vert_list):
                # if available slots for connection and not same vert
                if m_count < count and vert != s_vert:
                    p_count = vert_dict[vert]
                    s_p_count = vert_dict[s_vert]
                    # If slots available
                    if s_p_count < count:
                        # Get Position
                        s_pos = vert_pos[s]
                        # Get the distance
                        p_dist = calc_dist(pos, s_pos)
                        # If within distance
                        if p_dist <= dist:
                            # Set Storage
                            pnt_store.set([vert, s_vert, s_vert])
                            poly_obj.New(lx.symbol.iPTYP_CURV, pnt_store, 3, 1)
                            # append connection count
                            vert_dict[vert] += 1
                            vert_dict[s_vert] += 1
                            m_count += 1
