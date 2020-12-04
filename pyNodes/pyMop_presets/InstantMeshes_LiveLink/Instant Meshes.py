# If you are loading just the code you will need to manually add the user channels
# For the code to run correctly. Otherwise you should load the example scene and 
# copy the PyMop node from there. 

# import thing we need
import subprocess, tempfile, shutil
import ast
import os

# __ USER DATA _____________
instant_meshes = user_channels["InstantMeshLocation"]
hide_dialog = user_channels["HideDialog"]
quad_dominant = user_channels["QuadDominant"]
num_polys = user_channels["vertCount"]
flip_poly = user_channels["FlipPoly"]
subd = user_channels["SDS"]
smooth_iter = user_channels["SmoothIterations"]
deterministic = user_channels["Deterministic"]
boundaries = user_channels["Boundaries"]
intrinsic = user_channels["Intrinsic"]
useRoSy = user_channels["UseRoSy"]
RoSy = user_channels["RoSy"]
PoSy = user_channels["PoSy"]
if not quad_dominant:
    num_polys = user_channels["vertCount"] / 4
crease_angle = user_channels["CreaseAngle"]
# __ END USER DATA ________

# Make temporary files. This is used for the obj file that will
# get generated from instant Meshes
temp_dir = tempfile.mkdtemp(prefix="PyMopTemp_")
in_path = os.path.join(temp_dir, "inObj.obj")
out_path = os.path.join(temp_dir, "outObj.obj")
# Header for obj file
file_header = "# OBJ written from PyMop\n# Units meters"
# Initialize vert dictionary to hold Indices by ID
vert_dict = {}
# Build Temp OBJ
with open(in_path, "w") as to_instant_obj:
    # Write file header
    to_instant_obj.write(file_header + os.linesep)
    # Write object name
    to_instant_obj.write("o PyMopMesh" + os.linesep)
    # Get Verts
    for point in range(mesh_obj.PointCount()):
        # Select Point
        point_obj.SelectByIndex(point)
        # Get Point Position
        pPos = point_obj.Pos()
        # Set Dict Values
        vert_dict[point_obj.ID()] = point_obj.Index()
        # Write vector to file
        to_instant_obj.write("v " + " ".join(str(posV) for posV in pPos) + "\n")
    # Get Polys
    # Create Group
    to_instant_obj.write("g Default\n")
    for poly in range(mesh_obj.PolygonCount()):
        # Select Poly
        poly_obj.SelectByIndex(poly)
        vertList = []
        for vert in range(poly_obj.VertexCount()):
            pIndex = poly_obj.VertexByIndex(vert)
            vertList.append(str(vert_dict[pIndex] + 1) + "//")

        # Write Faces
        to_instant_obj.write("f " + " ".join(vertList) + "\n")

# Build Instant Meshes Commandline
cmd = [instant_meshes]
# create an appender for speed
cmd_app = cmd.append
# Flags that are determined by just being there
if quad_dominant:
    cmd_app("-D")
if deterministic:
    cmd_app("-d")
if boundaries:
    cmd_app("-b")
if useRoSy:
    cmd_app("-r")
    cmd_app(str(RoSy))
    cmd_app("-p")
    cmd_app(str(PoSy))
if intrinsic:
    cmd_app("-i")
# Flags that can always be there with values
for flag in ["-f", str(num_polys),
             "-c", str(crease_angle),
             "-S", str(smooth_iter),
             "-o", out_path, in_path]:
    cmd_app(flag)

# disable IM dialog box
# Not sure if macOS needs this
si = None
if os.name == "nt":
    si = subprocess.STARTUPINFO()
    if hide_dialog:
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW

# Run command
subprocess.call(cmd, startupinfo=si)

# Check if file exists (Didnt error out)
if os.path.isfile(out_path):
    # Clear Mesh
    mesh_obj.Clear()

    # Clear vert Dictionary
    vert_dict = {}

    # Create lists
    verts_in = []
    verts_in_app = verts_in.append
    polys_in_list = []
    polys_in_app = polys_in_list.append

    # Load re-meshed OBJ
    with open(out_path, "r") as from_inst_obj:
        # Split data into lines
        geo_data = from_inst_obj.readlines()
        # Separate lines into vert and face data
        for geo_Line in geo_data:
            # v is vert data
            if "v " in geo_Line:
                verts_in_app(geo_Line)
            # f is Face data
            elif "f " in geo_Line:
                polys_in_app(geo_Line)

    # Build Mesh
    for v, v_data in enumerate(verts_in):
        # check for nan points (errors)
        if "nan" in v_data:
            vert_pos = (0, 0, 0)
        else:
            # Prep vert Data
            v_data = v_data.split(" ")
            # Convert to float
            vert_pos = (ast.literal_eval(v_data[1]),
                        ast.literal_eval(v_data[2]),
                        ast.literal_eval(v_data[3]))

        # Create New Pt
        newPt = point_obj.New(vert_pos)
        # add to dict
        vert_dict[v] = newPt

    # Create storage for facePoints
    point_storage = utils.storage_obj("p")

    # Initialize Face Type
    if subd:
        face_type = lx.symbol.iPTYP_SUBD
    else:
        face_type = lx.symbol.iPTYP_FACE

    for f, f_data in enumerate(polys_in_list):
        # Prep face Data
        v_data = f_data[:-2].split(" ")
        # Remove First item
        v_data.pop(0)

        # If there is any data
        if len(v_data) >= 1:
            # Initialize point array
            f_points = []
            # Append face verts
            for fPnt in v_data:
                f_points.append(vert_dict[int(fPnt.split("/")[0]) - 1])
            # Determine face orientation
            if flip_poly:
                utils.set_storage(point_storage, list(reversed(f_points)))
            else:
                utils.set_storage(point_storage, f_points)
            # Create new Polygon
            poly_obj.New(face_type, point_storage, len(f_points), 1)
else:
    print("Error with Instant mesh Output.")
# clear temp file
shutil.rmtree(temp_dir)
