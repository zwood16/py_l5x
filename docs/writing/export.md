# Component export

`project.export(...)` writes any UDT, AOI, program, routine, rung or tag(s) as a standalone import file, in the same layout as Studio's Export Component. Everything the exported object needs comes along as context, so the file can be imported into another project with Import Component in Studio. See [Component exports](../reading/component-exports.md) for reading these files back.

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```

## Exporting an object

`export()` returns a new in-memory project in the shape of a component export. It is not written anywhere until you call `.write()`.

```python
doc = project.export(project.aois["FanucRobot"])
print(doc)
```

```bash
Project('Example_PLC')
  Target:       AddOnInstructionDefinition 'FanucRobot'
  Processor:    —
  Firmware:     —.—
  Data Types:   4
  Modules:      0
  AOIs:         4
  Controller Tags: 0
  Programs:     0
  Tasks:        0
```

The exported AOI is the target. The other three AOIs and four UDTs it depends on came along as context:

```python
print(doc.target_type, doc.target_name, doc.contains_context)
print(list(doc.aois))
print(list(doc.data_types))
```

```bash
AddOnInstructionDefinition FanucRobot True
['FanucAlarmLookup', 'FanucPNS', 'SeqCtrl', 'FanucRobot']
['robotAlarmCode', 'robotString', 'robotUI', 'robotUO']
```

Write the file with `write()`, which produces the same encoding as Studio (UTF-8 BOM, CRLF, CDATA sections):

```python
doc.write("FanucRobot_AOI.L5X")
```

## Routines and rungs

A routine or rung must belong to a program (an AOI's routines are exported with the AOI). The program holding it is included as context.

```python
prog = project.programs["MainProgram"]
doc = project.export(prog.routines["SequenceRoutine"])
print(doc.target_type, doc.target_name)
print(list(doc.programs["MainProgram"].tags))
print(list(doc.aois))
```

```bash
Routine SequenceRoutine
['sequence']
['SeqCtrl']
```

A rung export has no target name, since rungs have none:

```python
doc = project.export(prog.routines["SequenceRoutine"].rungs[2])
print(doc.target_type, repr(doc.target_name))
print(doc.target)
```

```bash
Rung ''
Rung(number=2, type='N')
```

Several objects of one kind can be exported together by passing a list. Mixed kinds raise `ValueError`.

## Exporting specs

Specs can be exported without adding them to the project first: a `ProgramSpec`, `AOISpec`, `DataTypeSpec` or `TagSpec` (exported as a controller tag). The project is used to resolve the types the spec refers to.

```python
from py_l5x import ProgramSpec, RoutineSpec, RungSpec, TagSpec

spec = ProgramSpec(
    "Motor1",
    tags=[TagSpec("Run", "BOOL"), TagSpec("Delay", "TIMER", value={"PRE": 2500})],
    routines=[RoutineSpec("Main", rungs=[RungSpec("XIC(Run)TON(Delay,?,?);")])],
    main_routine="Main",
)
doc = project.export(spec)
print(doc.target_type, doc.target_name)
doc.write("Motor1_Program.L5X")
```

```bash
Program Motor1
```

An unresolvable tag, member or parameter type raises `ValueError`. See [Programs](programs.md) for building program specs.

## What is included as context

The context is the dependency closure of the exported objects:

- UDTs and AOIs reachable through tag types, UDT members, AOI parameters and AOI local tags, transitively, plus every AOI called in the logic of the targets.
- For programs, routines and rungs, the controller and program tags the logic refers to. Alias tags bring their alias target. Only names that resolve to an existing tag count, so instruction, routine and label names are skipped.
- The I/O modules that module I/O tags (such as `Local:1:I`) used by the logic or aliases belong to.

For example, a routine of the `Robot` program brings along a controller tag, its modules, and the AOIs and UDTs behind its tags:

```python
routine = project.programs["Robot"].routines["RobotExample"]
doc = project.export(routine)
print("Controller tags:", list(doc.controller_tags))
print("Program tags:", list(doc.programs["Robot"].tags))
print("AOIs:", list(doc.aois))
print("Data types:", list(doc.data_types))
print("Modules:", list(doc.modules))
```

```bash
Controller tags: ['ALLOWABLE_ALARMS']
Program tags: ['ShopRobot', 'ShopRobotCtrl', 'ShopRobotSeq']
AOIs: ['FanucAlarmLookup', 'FanucPNS', 'SeqCtrl', 'FanucRobot']
Data types: ['GenericRobotInputs', 'GenericRobotIO', 'GenericRobotOutputs', 'robotAlarmCode', 'robotString', 'robotUI', 'robotUO']
Modules: ['Local', 'ShopRobot']
```

Every UDT and AOI in the file gets a `<Dependencies>` element, which Studio needs on import (see [Import format](../import-format.md)). Product-defined types such as `TIMER` are not written.

!!! note

    Modules are included as references, like Studio does: the target project must already have them, or tags such as `Local:1:I` stay unresolved. Cross-program references (`\Program.Tag`) are not followed.

## Source-protected content

A source-protected AOI used by the target (through a tag type or a call) is copied unchanged in its encoded form, as Studio does when exporting with "Encode protected content". A source-protected routine in an exported program is copied with the program, but its logic cannot be scanned, so the tags and AOIs it uses are not found. Each case issues a `ProtectedContentWarning`:

```python
import warnings

with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    project.export(project.programs["AnotherProgram"])
    for item in caught:
        print(type(item.message).__name__, item.message)
```

```bash
ProtectedContentWarning routine 'SequenceRoutine_Protected' is source-protected; tags and AOIs it uses could not be determined and are not included as context
ProtectedContentWarning AOI 'SeqCtrl_Protected' is source-protected; its encoded definition was copied unchanged (as Studio exports it). On import it is used as is, without its source.
```

A source-protected AOI or routine can't itself be the target of an export; this raises `ValueError`. See [Source-protected AOIs and routines](../reading/protected.md).
