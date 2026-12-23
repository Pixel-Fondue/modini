## Build

Add kit libraries with `uv add --group kit <package>`; this default group is installed by `uv sync`.

Build all configured kits as PRO packages:

```shell
uv run build
```

Build only a specific kit source folder, such as `py_mop`:

```shell
uv run build --node py_mop
```

Pass multiple folder names after `--node` to build more than one kit. The build includes Python source files without compiling them.

```text
LPK info: 
Paths must be present: 
~\AppData\Roaming\Assets
~\AppData\Roaming\Samples
```