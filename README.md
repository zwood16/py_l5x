# py_l5x

> A python library for reading and writing Rockwell Automation L5X files

`py_l5x` parses Rockwell Automation L5X exports from Studio 5000 Logix Designer and exposes the contents as a typed Python object hierarchy. It handles many of the file's quirks to create `dict`-like collections of all your export's tags, routines, modules, and the like. It also cross references different parts of the file to expose as much metadata (comments, extended tag properties, etc.) as you'd expect to see in Studio 5000 but is spread across the `.L5X` file structure.

Both **full project exports** (a full PLC project) and **component exports** (a single Program, Routine, AOI, DataType, Module, Rung, etc.) are supported through the same `load()` function.

Studio 5000 versions up to v38 supported. Version below v30 are untested but should largely work similarly so long as the limitations of older versions are kept in mind.

## Installation

Releases starting v0.5.2 (November 2026) are now published to PyPI and can be installed with `pip`, `uv`, etc.

```bash
pip install py_l5x
```

or

```bash
uv add py_l5x
```

### Updating

With pip:

```bash
pip install --upgrade py_l5x
```

In a uv project:

```bash
uv lock --upgrade-package py-l5x
uv sync
```

or in one step:

```bash
uv add py_l5x --upgrade-package py-l5x
```

## Quick start

```python
from py_l5x import load

project = load("my_project.L5X")
print(project)
```

Which prints a brief overview:

```bash
Project('Example_PLC')
  Target:       Full project
  Processor:    5069-L310ERMS3
  Firmware:     37.11
  Data Types:   9
  Modules:      17
  AOIs:         8
  Protected AOIs: 1
  Controller Tags: 35
  Programs:     17
  Tasks:        4
```

`load()` accepts either a `str` path or a `pathlib.Path` object. It raises `FileNotFoundError` if the file does not exist and `ValueError` if the file is not valid XML.

Every collection works like a `dict`, and values can be edited and written back to as shown below. All collections can also be printed to show basic info like the project above.

```python
# Open a project and print a tag from the main program
main_program = project.programs["MainProgram"]
tag = main_program.tags["a_commented_dint"]
print(f"{tag.name} = {tag.value} # {tag.description}")

# Change the tag value and then create an edited project
tag.value = 42
project.write("my_project_edited.L5X")
```

### L5X Project Hierarchy

A loaded project exposes everything through a tree of objects:

```
Project
├── controller          → ControllerInfo
├── data_types          → DataTypesCollection   (keyed by name)
├── aois                → AOICollection         (keyed by name)
├── protected_aois      → ProtectedAOICollection (source-protected AOIs, keyed by name)
├── modules             → ModulesCollection     (keyed by name)
├── tags                → ProjectTagsView       (merged: controller + module I/O tags, keyed by name)
├── controller_tags     → TagsCollection        (controller-scoped only, keyed by name)
├── programs            → ProgramsCollection    (keyed by name)
│   ├── tags            → TagsCollection        (program-local, keyed by name)
│   ├── routines        → RoutinesCollection    (keyed by name)
│   │   ├── rungs       → list[Rung]            (RLL routines)
│   │   └── st_lines    → list[StLine]          (ST routines)
│   └── protected_routines → ProtectedRoutinesCollection (source-protected routines)
└── tasks               → TasksCollection       (keyed by name)
```

## Documentation

The full documentation is at **[zwood16.github.io/py_l5x](https://zwood16.github.io/py_l5x/)** or as markdown files in the `docs/` folder.

- [Navigating a project](https://zwood16.github.io/py_l5x/navigating/): the object hierarchy, printing objects, and working with collections
- [Reading projects](https://zwood16.github.io/py_l5x/reading/tags/): tags, tasks, programs and routines, UDTs, AOIs, modules, and component exports
- [Editing and writing](https://zwood16.github.io/py_l5x/writing/): changing values, building UDTs, AOIs and programs from specs, component export, and templating
- [API reference](https://zwood16.github.io/py_l5x/reference/py_l5x/): every class and function, generated from the docstrings
- [Limitations and road map](https://zwood16.github.io/py_l5x/limitations/)
- [Development](https://zwood16.github.io/py_l5x/development/): building from source, running the tests, and building the docs


A full local copy of the documents can be served from this repository by running:
```bash
uv run zensical serve
```
This will run a local webserver at `localhost:8000`. See [Development](https://zwood16.github.io/py_l5x/development/) for more details.
