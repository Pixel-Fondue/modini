# python
import os
from os.path import join, exists, dirname, expanduser
import shutil

repo_dir = join(dirname(__file__), "pyNodes")
install_path = expanduser(r"~\AppData\Roaming\Luxology\Kits")
#install_path = os.path.expanduser("~/Documents/nike_managed_data/modo/Kits")
install_path = "/Users/SFrueh/Library/Application Support/Luxology/Kits"

# The name of the kit to copy over
nodes = {"pyMop": "pythonMeshOp", "pyExpress": "pythonExpress"}

for node, node_name in nodes.items():
    # Get the local path to the kit
    kit_path = join(repo_dir, node)
    # Get the modo install path for kit
    modo_kit_path = join(install_path, node_name)
    # Get the presets path
    preset_path = join(repo_dir, node+"_presets")
    modo_preset_path = join(install_path, node_name, "presets")

    # If the Kit exists in the modo kit path, remove it before copying the new one.
    if exists(modo_kit_path):
        shutil.rmtree(modo_kit_path)

    # Copy the local kit to the modo kit path.
    shutil.copytree(src=kit_path, dst=modo_kit_path)
    # Copy over any external presets (Add Ons)
    for preset in os.listdir(preset_path):
        pre_src = join(preset_path, preset)
        pre_dest = join(modo_kit_path, "presets", preset)
        if os.path.isdir(pre_src):
            shutil.copytree(src=pre_src, dst=pre_dest)
