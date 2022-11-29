import os
import sys
import json
import py_compile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED


from utils import make_index, format_configs
from prefs import Paths, ModiniKit, KITS, SKIP_TYPES, CORE_FILES


version_info = sys.version_info
python_version = f"{version_info.major}.{version_info.minor}"


def package(kit: ModiniKit):
    # (Type, compiled)
    build_types = [("indie", True), ("pro", True), ("source", False)]
    # Get all files in the kit directory and male sure no pyc files come along
    kit_files = [
        f for f in kit.source.glob("**/*")
        if f.is_file()
        and not f.name.endswith(SKIP_TYPES)
    ]

    message = f"{kit.name} Kit installation complete."

    # Build Core plugins
    for build_type in build_types:
        kit_prod = f"{kit.name}_{build_type[0]}"
        print("Building:", kit_prod)
        # Build the index.xml file
        index_data = make_index(kit.name, kit.source, kit_files, message, comp=build_type[1])
        # Format the name of the lpk package.
        lpk_name = f"{kit_prod}_{kit.version}_py{python_version}.lpk"
        # Get the full path.
        lpk_path = kit.build / lpk_name
        kit.build.mkdir(parents=True, exist_ok=True)
        # Update the index.xml
        index_cfg_data, cfg_data = format_configs(kit, build_type[0])

        # Build the LPK file.
        with ZipFile(lpk_path, mode="w", compression=ZIP_DEFLATED) as lpk:
            # Add the license
            lpk.write("license", Paths.license_path)
            # Write out the index.xml file so that the lpk knows how to unpack
            lpk.writestr("index.xml", index_data)
            # Write out the index.config file
            lpk.writestr("index.cfg", index_cfg_data)
            # Format and write out the cfg files
            for cfg_file in cfg_data:
                lpk.writestr(Path("configs", cfg_file[0]).as_posix(), cfg_file[1])

            # Iterate over each file that was in the kit directory and write it into the zip file.
            for kit_file in kit_files:
                kit_file_rel = kit_file.relative_to(kit.source)
                # Skip any files that will be written directly
                if kit_file.name in CORE_FILES or kit_file.parent.name == "configs":
                    continue
                # Check if we need to compile any code.
                if kit_file.name in kit.safe_files:
                    # Write the file into the zip.
                    lpk.write(kit_file, kit_file_rel)
                elif kit_file.suffix == ".py" and build_type[1] and "presets" not in kit_file.parts:
                    kit_file_comp = kit_file.with_suffix('.pyc')
                    kit_file_rel_comp = kit_file_rel.with_suffix('.pyc')
                    # Compile the python file
                    py_compile.compile(str(kit_file), str(kit_file_comp))
                    # Write the compiled file to the zip file.
                    lpk.write(kit_file_comp, kit_file_rel_comp)
                    # Clear compiled files.
                    kit_file_comp.unlink()
                else:
                    # Write the file into the zip.
                    lpk.write(kit_file, kit_file.relative_to(kit.source))

    # Build Presets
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
            print("Building:", preset_dir.name)
            preset_files = [
                f for f in preset_dir.glob("**/*")
                if f.is_file()
                and not f.name.endswith(SKIP_TYPES)
            ]
            # Build the index.xml file
            index_data = make_index(preset_dir.name, preset_dir, preset_files,
                                    message=message, preset=preset_dir.name)
            # Get the version of the preset
            with info_file.open('r') as preset_info:
                preset_version = json.load(preset_info).get("version", "1.0")
            # Format the name of the lpk package.
            lpk_name = f"{preset_dir.name}_{preset_version}.lpk".replace(" ", "_")
            # Get the full path.
            lpk_path = kit.preset_build / lpk_name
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


if __name__ == '__main__':
    # Set CWD to the root
    cwd = os.getcwd()
    if not cwd.endswith('modini'):
        path_parts = Path(cwd).parts
        root = Path(*path_parts[:path_parts.index('modini')+1])
        os.chdir(root)
    print(os.getcwd())
    for kit in KITS:
        package(kit)

