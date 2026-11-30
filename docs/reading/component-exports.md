# Component exports

Studio 5000 can export individual components (a single Program, Routine, AOI, DataType, Module, Rung, or Tag) rather than an entire project. Component exports are wrapped in the same `<RSLogix5000Content>` envelope as full projects but carry a `TargetType` indicating what was exported (e.g., `"Program"`, `"Routine"`, `"Rung"`) and a `<Controller Use="Context">` section containing all dependencies (UDTs, AOIs, parent programs, etc.). `py_l5x` supports component exports through the same `load()` API and provides a `.target` property to quickly access the exported object.

For example, here is a program export. Much of the project/controller info is blank:

```python
project = load("MainProgram_Program.L5X")
print(project)
```

```bash
Project('Example_PLC')
  Target:       Program 'MainProgram'
  Processor:    —
  Firmware:     —.—
  Data Types:   3
  Modules:      2
  AOIs:         3
  Controller Tags: 0
  Programs:     1
  Tasks:        0
```

However, the `target_type` and `target_name` point to this being a program export for a program named `MainProgram`.

```python
print(project.target_type)
print(project.target_name)
print(project.contains_context)
```

```bash
Program
MainProgram
True
```

## Accessing the Exported Object Directly

As a shortcut, `project.target` resolves to the typed wrapper for whichever object was exported:

| `target_type`                  | `project.target` type |
| ------------------------------ | --------------------- |
| `"DataType"`                   | `DataType`            |
| `"AddOnInstructionDefinition"` | `AOIDefinition`       |
| `"Module"`                     | `Module`              |
| `"Program"`                    | `Program`             |
| `"Routine"`                    | `Routine`             |
| `"Rung"`                       | `Rung`                |
| `"Tag"`                        | `Tag`                 |
| `"Controller"` (full project)  | `None`                |

```python
# DataType export
project = load("A_UDT_DataType.L5X")
print(project.target.name)
```

```bash
A_UDT
```

!!! note

    The project may still contain other objects. A program routine may have an AOI definition, for example. The `Project.target` property just shortcuts to the main content of the export. You may need to check other collections in the project to see the full extent of the export.
