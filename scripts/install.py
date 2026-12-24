import argparse
import sys
from pathlib import Path
from shutil import copytree, rmtree
from typing import Optional, Union

from rich.console import Console

from .prefs import KITS, ModiniKit, Paths
from .utils import remove_readonly, stage_kit

console = Console()


def install(kit: ModiniKit, install_path: Optional[Path] = None) -> None:
    """Install a kit and its external presets into Modo.

    Args:
        kit: The kit to install.
        install_path: The Modo Kits directory. Defaults to the current user's directory.
    """
    if install_path is None:
        install_path = Paths.install_path.get(sys.platform)
    if install_path is None:
        raise RuntimeError(f"No Modo installation path configured for platform '{sys.platform}'.")

    modo_kit_path = install_path / kit.name

    install_path.mkdir(parents=True, exist_ok=True)
    if modo_kit_path.exists():
        rmtree(modo_kit_path, onerror=remove_readonly)

    console.print(f"Installing [bold green]kit {kit.name}[/bold green] to [blue]{modo_kit_path}[/blue]")
    copytree(src=stage_kit(kit), dst=modo_kit_path)

    if kit.preset.exists():
        for preset in kit.preset.iterdir():
            if preset.is_dir():
                modo_preset_path = modo_kit_path / "presets"
                modo_preset_path.mkdir(parents=True, exist_ok=True)
                console.print(
                    f"Installing [bold yellow]preset {preset.name}[/bold yellow] to "
                    f"[blue]{modo_preset_path / preset.name}[/blue]"
                )
                copytree(src=preset, dst=modo_preset_path / preset.name)


def select_kits(nodes: Union[None, list[str]]) -> list[ModiniKit]:
    """Select configured kits by source folder name.

    Args:
        nodes: A list of source folder names to select. If None, all kits are selected.

    Returns:
        A list of selected ModiniKit instances.
    """
    if nodes is None:
        return KITS

    node_names = set(nodes)
    return [kit for kit in KITS if kit.source.name in node_names]


def main() -> None:
    """Main entrypoint for the installer."""
    parser = argparse.ArgumentParser(description="Install Modo kits.")
    parser.add_argument(
        "--node",
        nargs="+",
        choices=tuple(kit.source.name for kit in KITS),
        help="kit source folder(s) to install (default: all)",
    )
    nodes = parser.parse_args().node

    for kit in select_kits(nodes):
        install(kit)


if __name__ == "__main__":
    """Main module entry script."""
    main()
