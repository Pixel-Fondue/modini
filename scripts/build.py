import argparse
from typing import Optional, Sequence

from .package import main as package_main
from .prefs import KITS


def main(argv: Optional[Sequence[str]] = None) -> None:
    """Build kits for the selected source folders."""
    parser = argparse.ArgumentParser(description="Build Modo kits.")
    parser.add_argument(
        "--node",
        nargs="+",
        choices=tuple(kit.source.name for kit in KITS),
        help="kit source folder(s) to build (default: all)",
    )
    args = parser.parse_args(argv)
    package_main(nodes=args.node)


if __name__ == "__main__":
    """Directly run the build script."""
    main()
