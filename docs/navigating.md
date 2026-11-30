# Navigating a project

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```

## Project Hierarchy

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
│   │   ├── st_lines    → list[StLine]          (ST routines)
│   │   ├── fbd         → FBDContent | None     (FBD routines)
│   │   └── sfc         → SFCContent | None     (SFC routines)
│   └── protected_routines → ProtectedRoutinesCollection (source-protected routines)
└── tasks               → TasksCollection       (keyed by name)
```

All collections implement `Mapping[str, T]` so they support the usual `dict`-like access: `project.programs["MainProgram"]`, `"A_UDT" in project.data_types`, `list(project.tags)`, etc.

## Inspecting Objects

Most objects (tags, data types and data type members, AOI parameters, Controller Info, etc.) print a multi-line summary. For example:

```python
tag = project.programs["MainProgram"].tags["an_int"]
print(tag)
```

```bash
IntegerTag('an_int', 'INT')
  name = 'an_int'
  tag_type = 'Base'
  data_type = 'INT'
  external_access = 'Read/Write'
  opc_ua_access = 'None'
  value: 0
  radix: 'Decimal'
```

Attributes that are present in the XML but not modeled by a field or property are listed under `Extra Attributes:` if they are present. This will be more common on large structures like Servo Axes where it is hard to cover all possible members in all versions of Studio 5000.

## Using Collections

As mentioned, most objects in the project tree are collections that implement a Mapping. This means that all collections behave much like a normal python dictionary.

For example: you can iterate through all keys (names) of every program in a project:

```python
for name in project.programs:
    print(name)  # loops over all keys
```

```bash
Add_Cream_M2
Add_Egg_M2
Add_Milk_M2
Add_Sugar_M2
Agitate_M2
AnotherProgram
EventProgram
Heat_M2
MainProgram
PeriodicProgram
ProcessSimulation
Recipe_Ops
Robot
SafetyProgram
SFC_GearChange
TankLevel
Unscheduled
```

Or iterate through all values (program objects):

```python
for program in project.programs.values():
    print(program.name)  # prints the same thing as the previous example
```

To access a single member of a collection you can use the name of the program, tag, etc. as the key. For example, here we pull the `MainProgram` out into a variable.

```python
# Get the main program object
main_program = project.programs["MainProgram"]

# or you can use get() in case MainProgram isn't a valid key
main_program = project.programs.get("MainProgram")
```

Many collections are nested in other objects following the [hierarchy shown above](#project-hierarchy). So using `main_program`, we can list all tags in that program or access a single one in the exact same way that programs were accessed:

```python
# print all tags in MainProgram
print(main_program.tags)
```

```bash
TagsCollection([
    'an_alias_tag',
    'an_input_param',
    'an_int',
    'an_output_param',
    'an_unsigned_dint',
    'an_unsigned_int',
    'an_unsigned_lint',
    'an_unsigned_sint',
    'a_2d_array',
    'a_3d_array',
    'a_bool',
    'a_bool_with_properties',
    'a_character',
    'a_commented_dint',
    ...
])
```

Then to access a single tag and get the `description` defined on that tag:

```python
# Get the description from `a_commented_dint`
print(main_program.tags["a_commented_dint"].description)
```

```bash
a dint with bit comments
```

Or more directly you can chain together access:

```python
print(project.programs["MainProgram"].tags["a_commented_dint"].description)
# prints the same thing as the previous example
```
