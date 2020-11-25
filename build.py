# python
import os
import shutil

install_path = os.path.expanduser(r"~\AppData\Roaming\Luxology\Kits")
#install_path = os.path.expanduser("~/Documents/nike_managed_data/modo/Kits")

# The name of the kit to copy over
nodes = {"pyMop": "pythonMeshOperator", "pyExpress": "pythonExpress"}

for node, node_name in nodes.items():
    # Get the local path to the kit
    kit_path = os.path.join(os.path.dirname(__file__), "pyNodes", node)
    # Append the kit name to the path
    modo_kit_path = os.path.join(install_path, node_name)

    # If the Kit exists in the modo kit path, remove it before copying the new one.
    if os.path.exists(modo_kit_path):
        shutil.rmtree(modo_kit_path)

    # Copy the local kit to the modo kit path.
    shutil.copytree(src=kit_path, dst=modo_kit_path)
