import os
import stat
from pathlib import Path
from shutil import copy2, copytree, ignore_patterns, rmtree
from typing import Callable, Iterable, List, Tuple

from .prefs import Paths, ModiniKit


def remove_readonly(func: Callable, path: Path, exc_info: tuple) -> None:
    """Clear a read-only attribute and retry a failed removal.

    Args:
        func: The function that raised the exception.
        path: The path to the file or directory that failed to be removed.
        exc_info: Information about the exception that was raised.
    """
    error = exc_info[1]
    if not isinstance(error, PermissionError):
        raise error

    # If we get a permission error, it's likely because the file is read-only. Clear the read-only attribute and retry.
    os.chmod(path, os.stat(path).st_mode | stat.S_IWRITE)
    func(path)


def stage_kit(kit: ModiniKit) -> Path:
    """Copies a kit's source and its shared files into the build staging folder.

    Args:
        kit (ModiniKit): The kit to stage.

    Returns:
        The staged kit folder, named after the kit source folder.
    """
    staging = Paths.build / "staging" / kit.source.name
    if staging.exists():
        rmtree(staging, onerror=remove_readonly)
    copytree(kit.source, staging, ignore=ignore_patterns("*.pyc", "DS_Store"))

    for source, destination in kit.shared:
        target = staging / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        copy2(source, target)

    return staging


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
            rmtree(kit.preset_build, onerror=remove_readonly)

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
