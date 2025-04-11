# python
import sys
from pathlib import Path
from shutil import rmtree, copytree


def main() -> None:
    """Main entrypoint for the installer."""
    repo_dir = Path(__file__).parent.parent / "pyNodes"

    if sys.platform == "win32":
        install_path = Path("~/AppData/Roaming/Luxology/Kits").expanduser()
    else:
        install_path = Path("~/Library/Application Support/Luxology/Kits").expanduser()

    # The name of the kit to copy over
    nodes = {"pyMop": "pythonMeshOp", "pyExpress": "pythonExpress"}
    nodes = {"pyMop": "pythonMeshOp"}

    for node, node_name in nodes.items():
        # Get the local path to the kit
        kit_path = repo_dir / node
        # Get the modo install path for kit
        modo_kit_path = install_path / node_name
        # Get the presets path
        preset_path = repo_dir / f"{node}_presets"
        modo_preset_path = install_path / node_name / "presets"

        # If the Kit exists in the modo kit path, remove it before copying the new one.
        if modo_kit_path.exists():
            rmtree(modo_kit_path)

        # Copy the local kit to the modo kit path.
        copytree(src=kit_path, dst=modo_kit_path)
        # Copy over any external presets (Add Ons)
        for preset in preset_path.iterdir():
            pre_dest = modo_kit_path / "presets" / preset.name
            if preset.is_dir():
                copytree(src=preset, dst=pre_dest)
