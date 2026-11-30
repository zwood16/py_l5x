---
icon: lucide/rocket
---

# Getting started

## Installation

Releases starting v0.5.2 (November 2026) are now published to Pypi and can be installed wiht `pip`, `uv`, etc.

```bash
pip install py_l5
```

or

```bash
uv add py_l5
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
  AOIs:         6
  Controller Tags: 9
  Programs:     7
  Tasks:        4
```

`load()` accepts either a `str` path or a `pathlib.Path`. It raises `FileNotFoundError` if the file does not exist and `ValueError` if the file is not valid XML.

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

## Next steps

- [Navigating a project](navigating.md) explains the object hierarchy and how collections work.
- [Reading projects](reading/tags/index.md) covers each part of a project in detail.
- [Editing and writing](writing/index.md) shows how to change a project and write it back out.
