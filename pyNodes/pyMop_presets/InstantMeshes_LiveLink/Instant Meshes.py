# If you are loading just the code you will need to manually add the user channels
# For the code to run correctly. Otherwise you should load the example scene and 
# copy the PyMop node from there. 

# import thing we need
import subprocess, tempfile, shutil
import ast
import os

# __ USER DATA _____________
instant_meshes = user_channels["InstantMeshLocation"]  # String
hide_dialog = user_channels["HideDialog"]  # Bool
quad_dominant = user_channels["QuadDominant"]  # Bool
num_polys = user_channels["vertCount"]  # Integer
flip_poly = user_channels["FlipPoly"]  # Bool
subd = user_channels["SDS"]  # Bool
smooth_iter = user_channels["SmoothIterations"]  # Integer
deterministic = user_channels["Deterministic"]  # Bool
boundaries = user_channels["Boundaries"]  # Bool
intrinsic = user_channels["Intrinsic"]  # Bool
useRoSy = user_channels["UseRoSy"]  # Bool
RoSy = user_channels["RoSy"]  # Integer
PoSy = user_channels["PoSy"]  # Integer
if not quad_dominant:
    num_polys = user_channels["vertCount"] / 4  # Integer
crease_angle = user_channels["CreaseAngle"]  # Float
# __ END USER DATA ________

# Make temporary file
tempDir = tempfile.mkdtemp(prefix="PyMopTemp_")
in_path = os.path.join(tempDir, "inObj.obj")
out_path = os.path.join(tempDir, "outObj.obj")
# Header for obj file
FileHeader = "# OBJ written from PyMop\n# Units meters"
# Initialize vert dictionary to hold Indices by ID
vertDict = {}
# Build Temp OBJ
with open(in_path, "w") as toInstantObj:
    # Write file header
    toInstantObj.write(FileHeader + os.linesep)
    # Write object name
    toInstantObj.write("o PyMopMesh" + os.linesep)
    # Get Verts
    for point in range(mesh_obj.PointCount()):
        # Select Point
        point_obj.SelectByIndex(point)
        # Get Point Position
        pPos = point_obj.Pos()
        # Set Dict Values
        vertDict[point_obj.ID()] = point_obj.Index()
        # Write vector to file
        toInstantObj.write("v " + " ".join(str(posV) for posV in pPos) + "\n")
    # Get Polys
    # Create Group
    toInstantObj.write("g Default\n")
    for poly in range(mesh_obj.PolygonCount()):
        # Select Poly
        poly_obj.SelectByIndex(poly)
        vertList = []
        for vert in range(poly_obj.VertexCount()):
            pIndex = poly_obj.VertexByIndex(vert)
            vertList.append(str(vertDict[pIndex] + 1) + "//")

        # Write Faces
        toInstantObj.write("f " + " ".join(vertList) + "\n")

# Build Instant Meshes Commandline
cmd = [instant_meshes]
# create an appender for speed
cmdApp = cmd.append
# Flags that are determined by just being there
if quad_dominant:
    cmdApp("-D")
if deterministic:
    cmdApp("-d")
if boundaries:
    cmdApp("-b")
if useRoSy:
    cmdApp("-r")
    cmdApp(str(RoSy))
    cmdApp("-p")
    cmdApp(str(PoSy))
if intrinsic:
    cmdApp("-i")
# Flags that can always be there with values
for flag in ["-f", str(num_polys),
             "-c", str(crease_angle),
             "-S", str(smooth_iter),
             "-o", out_path, in_path]:
    cmdApp(flag)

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
    vertDict = {}

    # Create lists
    vertInList = []
    vertInApp = vertInList.append
    faceInList = []
    faceInApp = faceInList.append

    # Load re-meshed OBJ
    with open(out_path, "r") as fromInstObj:
        # Split data into lines
        geo_data = fromInstObj.readlines()
        # Separate lines into vert and face data
        for geo_Line in geo_data:
            # v is vert data
            if "v " in geo_Line:
                vertInApp(geo_Line)
            # f is Face data
            elif "f " in geo_Line:
                faceInApp(geo_Line)

    # Build Mesh
    for v, vData in enumerate(vertInList):
        # check for nan points (errors)
        if "nan" in vData:
            vertPos = (0, 0, 0)
        else:
            # Prep vert Data
            vData = vData.split(" ")
            # Convert to float
            vertPos = (ast.literal_eval(vData[1]),
                       ast.literal_eval(vData[2]),
                       ast.literal_eval(vData[3]))

        # Create New Pt
        newPt = point_obj.New(vertPos)
        # add to dict
        vertDict[v] = newPt

    # Create storage for facePoints
    pointStorage = utils.storage_obj("p")

    # Initialize Face Type
    if subd:
        faceType = lx.symbol.iPTYP_SUBD
    else:
        faceType = lx.symbol.iPTYP_FACE

    for f, fData in enumerate(faceInList):
        # Prep face Data
        vData = fData[:-2].split(" ")
        # Remove First item
        vData.pop(0)

        # If there is any data
        if len(vData) >= 1:
            # Initialize point array
            fPoint = []
            # Append face verts
            for fPnt in vData:
                fPoint.append(vertDict[int(fPnt.split("/")[0]) - 1])
            # Determine face orientation
            if flip_poly:
                utils.set_storage(pointStorage, list(reversed(fPoint)))
            else:
                utils.set_storage(pointStorage, fPoint)
            # Create new Polygon
            poly_obj.New(faceType, pointStorage, len(fPoint), 1)
else:
    print("Error with Instant mesh Output.")
# clear temp file
shutil.rmtree(tempDir)
