import subprocess
from os import getcwd, chdir

from .utils import cleanup


def compile_kits() -> None:
    """Compile python files for each version of python."""
    root_dir = getcwd()
    for python_ver in ('3.7', '3.9'):
        chdir(f"python_{python_ver}_support")
        subprocess.check_call(['pipenv', 'run', 'pack'])
        chdir(root_dir)


if __name__ == "__main__":
    cleanup()
    compile_kits()
