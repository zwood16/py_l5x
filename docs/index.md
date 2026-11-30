---
icon: lucide/file-code
---

# py_l5x

> A python library for reading and writing Rockwell Automation L5X files

`py_l5x` parses Rockwell Automation L5X exports from Studio 5000 Logix Designer and exposes the contents as a typed Python object hierarchy. It handles many of the file's quirks to create `dict`-like collections of all your export's tags, routines, modules, and the like. It also cross references different parts of the file to expose as much metadata (comments, extended tag properties, etc.) as you'd expect to see in Studio 5000 but is spread across the `.L5X` file structure.

Both **full project exports** (a full PLC project) and **component exports** (a single Program, Routine, AOI, DataType, Module, Rung, etc.) are supported through the same `load()` function.

```python
from py_l5x import load

project = load("my_project.L5X")
tag = project.programs["MainProgram"].tags["a_commented_dint"]
print(f"{tag.name} = {tag.value} # {tag.description}")
```

!!! note

    Studio 5000 versions up to v38 supported. Versions below v30 are untested but should largely work similarly so long as the limitations of older versions are kept in mind.

## Where to go next

<div class="grid cards" markdown>

- :lucide-rocket: **[Getting started](getting-started.md)**

    Install the package and load your first project.

- :lucide-folder-tree: **[Navigating a project](navigating.md)**

    The object hierarchy, printing objects, and working with collections.

- :lucide-book-open: **[Reading projects](reading/tags/index.md)**

    Tags, programs, routines, UDTs, AOIs, modules and component exports.

- :lucide-pencil: **[Editing and writing](writing/index.md)**

    Change values, build UDTs, AOIs and programs from specs, and export components.

- :lucide-code: **[API reference](reference/py_l5x/index.md)**

    Every class and function, generated from the docstrings.

- :lucide-triangle-alert: **[Limitations](limitations.md)**

    What isn't supported yet or has limits based on the file structure.

</div>

## Related projects

- [Studio 5000 Doc MCP](https://github.com/zwood16/studio5000-docs-mcp): an MCP server to allow AI to read through all Studio 5000 docs installed on your PC
- [L5X MCP](https://github.com/zwood16/l5x-mcp): an extension of this project that exposes reading and editing tools to an AI agent
- [ACD Auto Export](https://github.com/zwood16/acd-auto-export): a companion script that automatically exports your active Studio 5000 project (`.acd` file) to the more usable `.l5x` file format using the Studio 5000 SDK every time you save.
