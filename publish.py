import os
import sys
import json
from shutil import rmtree
from zipfile import ZipFile, ZIP_DEFLATED
import py_compile
from pymop import utils, __version__

"""
LPK info: 
Paths must be present: 
C:\\Users\shawn\AppData\Roaming\Assets
C:\\Users\shawn\AppData\Roaming\Samples
"""
version_info = sys.version_info
python_version = "{}.{}".format(version_info.major, version_info.minor)

KIT_KEY = "pythonMeshOp_Dev"
VER_KEY = "pyMop_Version"
ALI_KEY = "kit_pythonMeshOp_Dev"

root = os.path.dirname(__file__)
path = os.path.join(root, "pyNodes", "pyMop")
path = os.path.normpath(path)
preset_path = os.path.join(root, "pyNodes", "pyMop_presets")
preset_path = os.path.normpath(preset_path)
license = os.path.join(root, "LICENSE")
index = os.path.join(path, "index.cfg")
icon = os.path.join(path, "configs", "pymop_icons.cfg")
build = os.path.join(root, "build")
build_dir = os.path.join(build, "pyMop")
preset_build_dir = os.path.join(build, "pyMop_presets")
dont_compile = ["help/help.py", "lxserv/pymop_extra.py"]

# Clear the existing files
if os.path.exists(build):
    rmtree(build)

kit_name = "pythonMeshOp"
# (Type, compiled)
build_types = [("indie", True), ("pro", True), ("source", False)]


def get_files(directory, preset=False):
    file_list = []
    abs_list = []
    # r=root, d=directories, f = files
    for r, d, f in os.walk(directory):
        for file_name in f:
            if file_name.endswith(".pyc") or file_name.endswith("DS_Store"):
                continue
            abs_list.append(os.path.join(r, file_name))
            kit_file = os.path.relpath(r, directory)
            kit_file = os.path.join(kit_file, file_name)
            kit_file = kit_file.replace(".\\", "")
            kit_file = kit_file.replace("./", "")
            kit_file = kit_file.replace("\\", "/")

            file_list.append(kit_file)
    return file_list, abs_list


file_list, abs_list = get_files(path)

message = "pythonMeshOp Kit installation complete."

if not os.path.exists(build_dir):
    os.makedirs(build_dir)

# Build Core plugins
for build in build_types:
    kit_prod = "_".join((kit_name, build[0]))
    print("Building:", kit_prod)
    # Build the index.xml file
    index_data = utils.make_index(kit_name, file_list, message=message, preset=False, comp=build[1])
    # Format the type name (indie, pro, source)
    build_name = "_".join((kit_name, build[0]))
    # Format the name of the lpk package.
    lpk_name = "{}_{}_py{}.lpk".format(build_name, __version__, python_version)
    # Get the full path.
    lpk_path = os.path.join(build_dir, lpk_name)
    # Update the index.xml
    with open(index, "r") as index_file:
        cfg_data = index_file.read()
    # Update data with kit values
    cfg_data = cfg_data.replace(KIT_KEY, kit_prod).replace(VER_KEY, __version__)
    # Update the icon relative kit paths.
    with open(icon, "r") as icon_file:
        icon_data = icon_file.read()
    icon_data = icon_data.replace(ALI_KEY, "kit_"+kit_prod)

    # Build the LPK file.
    with ZipFile(lpk_path, mode="w", compression=ZIP_DEFLATED) as lpk:
        # Add the license
        lpk.write("license", license)
        # Write out the index.xml file so that the lpk knows how to unpack
        lpk.writestr("index.xml", index_data)
        # Write out the index.config file
        lpk.writestr("index.cfg", cfg_data)
        # Write out the pymop_icons.cfg file
        lpk.writestr(os.path.join("configs", "pymop_icons.cfg"), icon_data)
        # Iterate over each file that was in the preset directory and write it into
        # the zip file.
        for kit_file, kit_file_abs in zip(file_list, abs_list):
            # Skip any files that will be written directly
            if kit_file in ["index.xml", "index.cfg", "license", "configs/pymop_icons.cfg"]:
                continue
            # Check if we need to compile any code.
            if kit_file in dont_compile:
                # Write the file into the zip.
                lpk.write(kit_file_abs, kit_file)
            elif kit_file.endswith(".py") and build[1] and "presets" not in kit_file_abs:
                # Compile the python file
                py_compile.compile(kit_file_abs, kit_file_abs + "c")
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


# Build Presets
if not os.path.exists(preset_build_dir):
    os.makedirs(preset_build_dir)

message = "Preset will be available after you re-open the Editor."

for preset in os.listdir(preset_path):
    preset_dir = os.path.join(preset_path, preset)
    # Check if valid preset:
    info_file = os.path.join(preset_dir, "info.json")

    if os.path.exists(info_file):
        print("Building:", preset)
        file_list, abs_list = get_files(preset_dir, preset=True)
        # Build the index.xml file
        index_data = utils.make_index(kit_name, file_list, message=message,
                                      name=preset, preset=True)
        # Get the version of the preset
        with open(info_file, "r") as preset_info:
            preset_version = json.load(preset_info).get("version", "1.0")
        # Format the name of the lpk package.
        lpk_name = "{}_{}.lpk".format(preset, preset_version)
        # Remove any spaces
        lpk_name = lpk_name.replace(" ", "_")
        # Get the full path.
        lpk_path = os.path.join(preset_build_dir, lpk_name)
        # Build the LPK file.
        with ZipFile(lpk_path, mode="w", compression=ZIP_DEFLATED) as lpk:
            # Write out the index.xml file so that the lpk knows how to unpack
            lpk.writestr("index.xml", index_data)
            # Iterate over each file that was in the preset directory and write it into
            # the zip file.
            for kit_file, kit_file_abs in zip(file_list, abs_list):
                # Write the file into the zip.
                lpk.write(kit_file_abs, kit_file)
