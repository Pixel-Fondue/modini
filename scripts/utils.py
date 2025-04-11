from pathlib import Path
from shutil import rmtree
from typing import List, Tuple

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
    for cfg_file in kit.configs.iterdir():
        cfg_data = cfg_file.read_text().replace("modini_dev", kit_product)
        cfg_list.append((cfg_file.name, cfg_data))

    return index_data, cfg_list


def cleanup() -> None:
    """Cleans up all build files."""
    if Paths.build.exists():
        rmtree(Paths.build)
    Paths.build.mkdir(parents=True)


def make_index(folder: Path, files: List[Path], message, preset=None, comp=False) -> str:
    """ Method to generate the body of an index.xml for packaging example files.

    Args:
        folder (Path): The name of the folder.
        files (list(Path)): List of files in the folder.
        message (str): The message to display to the user after installing the lpk.
        preset (str): If we are writing out a preset.
        comp (bool): If the python files are being compiled.

    Returns:
        xml (str): the generated index.xml template.
    """
    no_compile = ["help.py", "pymop_extra.py"]
    # Header
    xml = '<?xml version="1.0" encoding="utf-8"?>'
    # Modo 10+
    xml += '\n<package version="1000">'
    # No need to restart
    restart = 'NO' if preset else 'YES'
    xml += f'\n\t<kit name="pythonMeshOp" restart="{restart}">'
    # For each file add target
    for kit_file in files:
        if preset:
            path_source = Path("pythonMeshOp", kit_file.relative_to(folder.parent)).as_posix()
            path_kit = kit_file.relative_to(folder).as_posix()
        else:
            if comp and \
                    "presets" not in kit_file.parts and \
                    kit_file.name.endswith('.py') and \
                    kit_file.name not in no_compile:
                kit_file = kit_file.with_suffix('.pyc')
            path_source = Path("pythonMeshOp", kit_file.relative_to(folder)).as_posix()
            path_kit = kit_file.relative_to(folder).as_posix()

        xml += f'\n\t\t<source target="{path_source}">{path_kit}</source>'
    xml += f'\n\t</kit>\n\t<message button="Help">{message}</message>\n</package>'
    # Return Text
    return xml
