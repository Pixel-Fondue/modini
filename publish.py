import os
from zipfile import ZipFile, ZIP_DEFLATED
import py_compile
from pymop import utils

root = os.path.dirname(__file__)
path = os.path.join(root, "pyNodes", "pyMop")
path = os.path.normpath(path)
build_dir = os.path.join(root, "build", "pyMop")

file_list = []
abs_list = []
# r=root, d=directories, f = files
for r, d, f in os.walk(path):
    for file_name in f:
        if file_name.endswith(".pyc"):
            continue
        abs_list.append(os.path.join(r, file_name))
        kit_file = os.path.relpath(r, path)
        kit_file = os.path.join(kit_file, file_name)
        kit_file = kit_file.replace(".\\", "")
        kit_file = kit_file.replace("\\", "/")
        file_list.append(kit_file)

message = "pythonMeshOp Kit installation complete."

index_data = utils.make_index("pythonMeshOp", file_list, message=message, preset=False)

if not os.path.exists(build_dir):
    os.makedirs(build_dir)

lpk_path = os.path.join(build_dir, "pythonMeshOp.lpk")
with ZipFile(lpk_path, mode="w", compression=ZIP_DEFLATED) as lpk:
    # Write out the index.xml file so that the lpk knows how to unpack
    lpk.writestr("index.xml", index_data)
    # Iterate over each file that was in the example directory and write it into
    # the zip file.
    for kit_file, kit_file_abs in zip(file_list, abs_list):
        if kit_file.endswith(".py"):
            py_compile(kit_file_abs)
            kit_file = kit_file + "c"
            kit_file_abs = kit_file_abs + "c"
            lpk.write(kit_file_abs, kit_file)
            os.remove(kit_file_abs)
        else:
            lpk.write(kit_file_abs, kit_file)
