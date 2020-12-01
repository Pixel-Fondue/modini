import os
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED
import py_compile
from pymop import utils, __version__

root = os.path.dirname(__file__)
path = os.path.join(root, "pyNodes", "pyMop")
path = os.path.normpath(path)
index = os.path.join(path, "index.cfg")
build_dir = os.path.join(root, "build", "pyMop")

kit_name = "pythonMeshOp"
# (Type, compiled)
build_types = [("indie", True), ("pro", True), ("source", False)]

file_list = []
abs_list = []
# r=root, d=directories, f = files
for r, d, f in os.walk(path):
    for file_name in f:
        if file_name.endswith(".pyc") or file_name in ["index.cfg", "index.xml"]:
            continue
        abs_list.append(os.path.join(r, file_name))
        kit_file = os.path.relpath(r, path)
        kit_file = os.path.join(kit_file, file_name)
        kit_file = kit_file.replace(".\\", "")
        kit_file = kit_file.replace("\\", "/")
        file_list.append(kit_file)

message = "pythonMeshOp Kit installation complete."

index_data = utils.make_index(kit_name, file_list, message=message, preset=False)

if not os.path.exists(build_dir):
    os.makedirs(build_dir)

for build in build_types:
    # Format the type name (indie, pro, source)
    build_name = "_".join((kit_name, build[0]))
    # Format the name of the lpk package.
    lpk_name = build_name+"_"+__version__+".lpk"
    # Get the full path.
    lpk_path = os.path.join(build_dir, lpk_name)
    # Update the index.xml
    tree = ET.parse(index)
    root = tree.getroot()
    root.set("kit", build_name)
    root.set("version", __version__)
    cfg_data = ET.tostring(root).replace("<import />", "<import></import>")

    with ZipFile(lpk_path, mode="w", compression=ZIP_DEFLATED) as lpk:
        # Write out the index.xml file so that the lpk knows how to unpack
        lpk.writestr("index.xml", index_data)
        # Write out the index.config file
        lpk.writestr("index.cfg", cfg_data)
        # Iterate over each file that was in the example directory and write it into
        # the zip file.
        for kit_file, kit_file_abs in zip(file_list, abs_list):
            if kit_file.endswith(".py") and build[1]:
                # Compile the python file
                py_compile.compile(kit_file_abs)
                # Get the compiled versions. .py -> .pyc
                kit_file = kit_file + "c"
                kit_file_abs = kit_file_abs + "c"
                # Write the compiled file to the zip file.
                lpk.write(kit_file_abs, kit_file)
                # Clear compiled files.
                os.remove(kit_file_abs)
            else:
                # Write the file into the zip.
                lpk.write(kit_file_abs, kit_file)
