from pathlib import Path
from shutil import rmtree
from typing import Iterable, List, Tuple

from .prefs import Paths, ModiniKit


def format_configs(kit: ModiniKit, prod: str) -> Tuple[str, List[Tuple[str, str]]]:
    """Formats all .cfg data to work with the proper product version.

    Args:
        kit (ModiniKit): The kit to format configs for.
        prod (str): The product the configs belong to.

    Returns:
        The formatted index and config files.
    """
    cfg_list = []
    kit_product = f"{kit.name}_{prod}"
    index_data = kit.index.read_text().replace(
        "modini_dev", kit_product).replace(
        "modini_ver", kit.version
    )
    if kit.configs.exists():
        for cfg_file in kit.configs.iterdir():
            cfg_data = cfg_file.read_text().replace("modini_dev", kit_product)
            cfg_list.append((cfg_file.name, cfg_data))

    return index_data, cfg_list


def cleanup(kits: Iterable[ModiniKit]) -> None:
    """Cleans up generated files for the selected kits."""
    for kit in kits:
        if kit.build.exists():
            for package in kit.build.glob("*.lpk"):
                package.unlink()

        if kit.preset_build.exists():
            rmtree(kit.preset_build)

    Paths.build.mkdir(parents=True, exist_ok=True)


def make_index(folder: Path, files: List[Path], message, preset=None, kit_name="pythonMeshOp") -> str:
    """ Method to generate the body of an index.xml for packaging example files.

    Args:
        folder (Path): The name of the folder.
        files (list(Path)): List of files in the folder.
        message (str): The message to display to the user after installing the lpk.
        preset (str): If we are writing out a preset.
        kit_name (str): The name of the kit to target in the package.
    Returns:
        xml (str): the generated index.xml template.
    """
    # Header
    xml = '<?xml version="1.0" encoding="utf-8"?>'
    # Modo 10+
    xml += '\n<package version="1000">'
    # No need to restart
    restart = 'NO' if preset else 'YES'
    xml += f'\n\t<kit name="{kit_name}" restart="{restart}">'
    # For each file add target
    for kit_file in files:
        if preset:
            path_source = Path(kit_name, kit_file.relative_to(folder.parent)).as_posix()
            path_kit = kit_file.relative_to(folder).as_posix()
        else:
            path_source = Path(kit_name, kit_file.relative_to(folder)).as_posix()
            path_kit = kit_file.relative_to(folder).as_posix()

        xml += f'\n\t\t<source target="{path_source}">{path_kit}</source>'
    xml += f'\n\t</kit>\n\t<message button="Help">{message}</message>\n</package>'
    # Return Text
    return xml
