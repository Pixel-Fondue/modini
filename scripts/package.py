import json
import argparse
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from rich.console import Console

from .utils import make_index, format_configs, cleanup, stage_kit
from .prefs import Paths, ModiniKit, KITS, SKIP_TYPES, CORE_FILES

console = Console()


def package(kit: ModiniKit) -> None:
    """Packages all kits and presets for Modini.

    Args:
        kit: The kit to package.
    """
    # Stage the kit source with its shared files so the package includes them
    source = stage_kit(kit)
    # Get all files in the kit directory and male sure no pyc files come along
    kit_files = [
        f for f in source.glob("**/*")
        if f.is_file() and not f.name.endswith(SKIP_TYPES)
    ]

    message = f"{kit.name} Kit installation complete."

    # Build Core plugins
    # Build the index.xml file
    index_data = make_index(source, kit_files, message, kit_name=kit.name)
    # Format the name of the lpk package.
    lpk_name = f"{kit.name}_{kit.version}.lpk"
    # Get the full path.
    lpk_path = kit.build / lpk_name
    console.print(f"Building [bold green]kit {kit.name}[/bold green] to [blue]{lpk_path}[/blue]")
    kit.build.mkdir(parents=True, exist_ok=True)
    # Update the index.xml
    index_cfg_data, cfg_data = format_configs(kit, "pro")

    # Build the LPK file.
    with ZipFile(lpk_path, mode="w", compression=ZIP_DEFLATED) as lpk:
        # Add the license
        lpk.write(Paths.license_path, "license")
        # Write out the index.xml file so that the lpk knows how to unpack
        lpk.writestr("index.xml", index_data)
        # Write out the index.config file
        lpk.writestr("index.cfg", index_cfg_data)
        # Format and write out the cfg files
        for cfg_file in cfg_data:
            lpk.writestr(Path("configs", cfg_file[0]).as_posix(), cfg_file[1])

        # Iterate over each file that was in the kit directory and write it into the zip file.
        for kit_file in kit_files:
            kit_file_rel = kit_file.relative_to(source)
            # Skip any files that will be written directly
            if kit_file.name in CORE_FILES or kit_file.parent.name == "configs":
                continue
            # Write the source file into the zip.
            lpk.write(kit_file, kit_file_rel)

    # Build Presets
    if not kit.preset.exists():
        return

    if not kit.preset_build.exists():
        kit.preset_build.mkdir(parents=True)
    else:
        # Presets are already copied over
        return

    message = "Preset will be available after you re-open the Editor."

    for preset_dir in kit.preset.iterdir():
        # Check if valid preset:
        info_file = preset_dir / "info.json"

        if info_file.exists():
            preset_files = [
                f for f in preset_dir.glob("**/*")
                if f.is_file()
                and not f.name.endswith(SKIP_TYPES)
            ]
            # Build the index.xml file
            index_data = make_index(
                preset_dir, preset_files, message, preset=preset_dir.name, kit_name=kit.name
            )
            # Get the version of the preset
            with info_file.open('r') as preset_info:
                preset_version = json.load(preset_info).get("version", "1.0")
            # Format the name of the lpk package.
            lpk_name = f"{preset_dir.name}_{preset_version}.lpk".replace(" ", "_")
            # Get the full path.
            lpk_path = kit.preset_build / lpk_name
            console.print(
                f"Building [yellow]preset {preset_dir.name}[/yellow] to [blue]{lpk_path}[/blue]"
            )
            # kit.preset_build.mkdir(parents=True, exist_ok=True)
            # Build the LPK file.
            with ZipFile(lpk_path, mode="w", compression=ZIP_DEFLATED) as lpk:
                # Write out the index.xml file so that the lpk knows how to unpack
                lpk.writestr("index.xml", index_data)
                # Iterate over each file that was in the preset directory and write it into
                # the zip file.
                for preset_file in preset_files:
                    # Write the file into the zip.
                    lpk.write(preset_file, preset_file.relative_to(preset_dir))


def main():
    """Main entry point for packaging the kits."""
    parser = argparse.ArgumentParser(description="Package Modo kits.")
    parser.add_argument(
        "--node",
        nargs="+",
        choices=tuple(kit.source.name for kit in KITS),
        help="kit source folder(s) to package (default: all)",
    )
    nodes = parser.parse_args().node

    if nodes is None:
        kits = KITS
    else:
        node_names = set(nodes)
        kits_by_node = {kit.source.name: kit for kit in KITS}
        unknown_nodes = node_names - kits_by_node.keys()
        if unknown_nodes:
            raise ValueError(f"Unknown kit source folder(s): {', '.join(sorted(unknown_nodes))}")
        kits = [kit for kit in KITS if kit.source.name in node_names]

    # Cleanup the selected build directories
    cleanup(kits)

    for kit in kits:
        package(kit)


if __name__ == '__main__':
    """Main module entry point."""
    main()
