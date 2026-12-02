# Programs

Programs can be built from a `ProgramSpec`, added to a project, scheduled in a task, rebuilt from an existing program with `to_spec()` / `replace()`, and renamed. This page covers writing; see [Programs, routines, and rungs](../reading/programs.md) for reading them. Tags and routines of an existing program are edited in place as described in [Tags, routines and rungs](tags-routines.md).

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```

## Building a program from a spec

A program spec holds the program's tags and routines. Tags are `TagSpec`s: one with a data type and optional value, and one that is an alias for another tag.

```python
from py_l5x import ProgramSpec, RoutineSpec, RungSpec, TagSpec

tags = [
    TagSpec("Run", "BOOL"),
    TagSpec("Delay", "TIMER", value={"PRE": 2500}),
    TagSpec("Run_Alias", alias_for="Run"),
]
```

Routines are `RoutineSpec`s. A ladder routine takes `RungSpec`s (text plus an optional comment), and an ST routine takes `type_="ST"` and a list of lines.

```python
routines = [
    RoutineSpec(
        "Main", rungs=[RungSpec("XIC(Run)TON(Delay,?,?);", comment="start delay")]
    ),
    RoutineSpec(
        "Calc", type_="ST", lines=["IF Delay.DN THEN", "    Run := 0;", "END_IF;"]
    ),
]

spec = ProgramSpec(
    "Motor1",
    tags=tags,
    routines=routines,
    main_routine="Main",
    description="Motor 1",
)
```

`main_routine` names the routine the program runs as its entry point. `programs.add()` inserts the program in name order, as Studio lists them, and returns it:

```python
prog = project.programs.add(spec)

print(prog.main_routine_name)
print(list(prog.routines))
print(list(prog.tags))
print(prog.tags["Delay"].members["PRE"].value)
print(prog.routines["Main"].rungs[0].text)
```

```bash
Main
['Calc', 'Main']
['Run', 'Delay', 'Run_Alias']
2500
XIC(Run)TON(Delay,?,?);
```

The alias reads back like any other alias tag:

```python
print(prog.tags["Run_Alias"])
```

```bash
AliasTag('Run_Alias', '')
  name = 'Run_Alias'
  tag_type = 'Alias'
  alias_for: 'Run'
```

The name must be free (ignoring case) and every tag type must resolve, otherwise `add()` raises `ValueError`. Calls made by the logic are not checked: a missing AOI cannot be told from an unknown instruction mnemonic, so only tag types are resolved.

## Scheduling

Without a `task`, the new program is unscheduled, which is what Studio does on import. Pass `task=` to schedule it as it is added:

```python
task = project.tasks["MainTask"]
print("Motor1" in task.scheduled_program_names)

project.programs.remove("Motor1")  # start over, to add it scheduled
project.programs.add(spec, task="MainTask")
print(task.scheduled_program_names[-3:])  # new programs are scheduled last
```

```bash
False
('Heat_M2', 'Recipe_Ops', 'Motor1')
```

`unschedule()` removes a program from its task and returns the task's name (or `None` if it was not scheduled, in which case nothing changes). `schedule()` puts it back.

```python
print(project.programs.unschedule("Motor1"))
print("Motor1" in task.scheduled_program_names)

project.programs.schedule("Motor1", "MainTask")
print(task.scheduled_program_names[-3:])
```

```bash
MainTask
False
('Heat_M2', 'Recipe_Ops', 'Motor1')
```

A program can be scheduled in at most one task: `schedule()` raises `ValueError` if it already is, and `KeyError` if the program or task does not exist. `remove()` deletes a program together with its scheduling.

## Round-tripping existing programs

`to_spec()` turns a loaded program back into a spec, so it can be changed as data and written back with `replace()`. The program keeps its position and task scheduling.

```python
main = project.programs["MainProgram"]
main.tags["a_timer"].members["PRE"].value = 1234

spec = main.to_spec()
print(spec.name, len(spec.tags))

project.programs.replace(spec)
print(project.programs["MainProgram"].tags["a_timer"].members["PRE"].value)
print("MainProgram" in task.scheduled_program_names)
```

```bash
MainProgram 37
1234
True
```

`replace()` keeps the current data of tags whose type and dimensions are unchanged and whose spec has no value. Studio's own program overwrite resets them. If the type or dimensions changed, or the spec has a value, the data comes from the spec. The change is all or nothing.

!!! note

    Produced/consumed tags and MESSAGE/AXIS/MOTION_GROUP tags can't be turned into specs yet. A source-protected routine (or a tag of a source-protected AOI type) can't either; see [Source-protected AOIs and routines](../reading/protected.md). `to_spec()` raises `ValueError` for these:

    ```python
    project.programs["AnotherProgram"].to_spec()
    ```

    ```bash
    ValueError: program 'AnotherProgram': routine 'SequenceRoutine_Protected' is source-protected; it cannot be converted to a spec
    ```

## FBD and SFC routines

FBD and SFC routines are carried as XML: `RoutineSpec("Name", type_="FBD", content=...)` takes the routine's `<FBDContent>` (or `<SFCContent>`) element as L5X text, exactly as Studio writes it, and `Routine.to_spec()` fills it in verbatim. Children of each FBD sheet and of SFC content are put into schema order automatically (Studio rejects out-of-order children); content already in order is unchanged. `parse_graphical_content(type_, content)` is the public parser that validates and orders a diagram. Programs accept RLL, ST, FBD and SFC routines. Because `content` is a plain string, it survives `to_dict()`/`from_dict()`, and `substitute()` renames tag names inside a diagram (see [Templating](templating.md)).

!!! note

    Add-On Instructions accept RLL, ST and FBD routines, but not SFC, because Studio does not allow SFC in an AOI.

## Renaming

`rename()` changes the program's name and updates its task scheduling entries. A case-only change of the program's own name works.

```python
project.programs.rename("PeriodicProgram", "Periodic")
print(project.tasks["PeriodicTask"].scheduled_program_names)
```

```bash
('Periodic', 'TankLevel', 'ProcessSimulation')
```

!!! warning

    References to the program's tags from other programs' logic (`\Program.Tag` style) are not rewritten.
