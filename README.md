# Modini
Modini is a suite of plugins for Modo to provide live editing of the underlying code for unique and custom tools. The
inspiration stems from Houdini's wrangle nodes, which allow for live editing of VEX code to manipulate geometry and
attributes. Modini aims to bring similar functionality to Modo, enabling users to create custom tools and workflows with
ease.

## Current Features
1. PyMop: A Python-based mesh operator that allows users to customize how geometry can be manipulated.
2. PyExpress: A Python-based channel modifier that allows users to manipulate channel values and expressions.

Both node sources are included in the repository, but the automated packaging and installation commands currently
support PyMop (`py_mop`) and PyExpress (`py_express`).

## Future Features
1. PyAuto: A Python-based item that allows the user to run scripts on-demand with channel inputs as variables.
2. pyForce: A Python-based particle force to manipulate particle attributes and behaviors.
3. pyDef: A Python-based deformer to manipulate geometry attributes and behaviors.


## Local Development
This project uses [UV](https://docs.astral.sh/uv/) to manage the local development environment.
Python 3.7–3.9 is required. From the repository root, run `uv sync` to set up the environment.

## Packaging
Add kit 3rd-party libraries with `uv add --group kit <package>`

Available `pack` command and flags:

| Command | Flag(s) | Description |
| --- | --- | --- |
| `uv run pack` | — | Package all configured kits as Modo LPK packages. |
| `uv run pack` | `--node <source> [<source> ...]` | Package only the specified kit source folder(s). One or more configured source names are accepted: `py_editor`, `py_mop` and `py_express`. |
| `uv run pack` | `--help` | Display help and exit. |

Node kits and their presets are packaged as separate LPK files.

## Local installation

Available `install` command and flags:

| Command | Flag(s) | Description |
| --- | --- | --- |
| `uv run install` | — | Install all configured kits into the current user's Modo Kits directory. |
| `uv run install` | `--node <source> [<source> ...]` | Install only the specified kit source folder(s). One or more configured source names are accepted: `py_editor`, `py_mop` and `py_express`. |
| `uv run install` | `--help` | Display help and exit. |

> [!Note]
> To install kits via LPK, you must have the `~\AppData\Roaming\Assets` and `~\AppData\Roaming\Samples`
> directories present. If they are not present, you will need to create them manually before installing
> kits via LPK. (These are normally created by the extra content installation.)


## Contributing
Contributions are welcome and encouraged! If you would like to contribute to Modini, fork the repository and submit a
pull request. There will be a review process to ensure that contributions meet the project's standards and guidelines.
