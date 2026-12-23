## Packaging

Add kit libraries with `uv add --group kit <package>`; this default group is installed by `uv sync`.

Package all configured kits as PRO packages:

```shell
uv run pack
```

Package only a specific kit source folder, such as `py_mop`:

```shell
uv run pack --node py_mop
```

Pass multiple folder names after `--node` to package more than one kit. Node kits and their presets are packaged as separate LPK files.

```text
LPK info: 
Paths must be present: 
~\AppData\Roaming\Assets
~\AppData\Roaming\Samples
```

## Local installation

Install all configured kits into the current user's Modo Kits directory:

```shell
uv run install
```

Pass one or more kit source folder names after `--node` to install only those kits:

```shell
uv run install --node py_mop
```