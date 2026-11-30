# Templating repeated programs

`substitute()` returns a copy of a spec with plain-text replacements applied to every string value, and `stamp()` makes one such copy per mapping. Together with [`to_spec()` and `programs.add()`](programs.md) this turns one program into many, for example one program per motor. Substitution works on any spec: `ProgramSpec`, `AOISpec`, `DataTypeSpec`, `TagSpec`, `RoutineSpec` and so on.

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```

## A template spec

The template is a spec for one instance, with names that follow a pattern. Here it is a small program for motor 1, built directly. For an existing program in a project you would start from `project.programs["Motor1"].to_spec()` instead.

```python
from py_l5x import ProgramSpec, RoutineSpec, RungSpec, TagSpec

base = ProgramSpec(
    "Motor1",
    tags=[
        TagSpec("M1_Run", "BOOL", description="Motor1 run"),
        TagSpec("M1_Delay", "TIMER", value={"PRE": 2500}),
    ],
    routines=[
        RoutineSpec(
            "Main",
            rungs=[
                RungSpec("XIC(M1_Run)TON(M1_Delay,?,?);", comment="Motor1 start delay")
            ],
        )
    ],
    main_routine="Main",
    description="Motor1",
)
```

## Substituting on one spec

`substitute(spec, mapping)` returns a new spec. The input is never modified.

```python
from py_l5x import substitute

motor2 = substitute(base, {"Motor1": "Motor2", "M1_": "M2_"})

print(motor2.name, [t.name for t in motor2.tags])
print(motor2.tags[0].description)
print(motor2.routines[0].rungs[0].text)
print(motor2.routines[0].rungs[0].comment)
print(base.name, base.routines[0].rungs[0].text)
```

```bash
Motor2 ['M2_Run', 'M2_Delay']
Motor2 run
XIC(M2_Run)TON(M2_Delay,?,?);
Motor2 start delay
Motor1 XIC(M1_Run)TON(M1_Delay,?,?);
```

Names, data types, alias targets, rung text and comments, ST lines, descriptions, string tag values and other string values are all substituted. Numbers, booleans and `None` are left alone. Specs also have a `substitute` method, so `base.substitute({...})` is the same call.

## Stamping many copies

`stamp(spec, instances)` makes one copy per mapping. Adding each copy to the project (here scheduled in `MainTask`) gives one program per motor:

```python
from py_l5x import stamp

instances = [{"Motor1": f"Motor{i}", "M1_": f"M{i}_"} for i in range(2, 11)]
for spec in stamp(base, instances):
    project.programs.add(spec, task="MainTask")

print(project.tasks["MainTask"].scheduled_program_names)
```

```bash
('MainProgram', 'AnotherProgram', 'Robot', 'Motor2', 'Motor3', 'Motor4', 'Motor5', 'Motor6', 'Motor7', 'Motor8', 'Motor9', 'Motor10')
```

```python
prog = project.programs["Motor10"]
print(list(prog.tags))
print(prog.routines["Main"].rungs[0].text)
print(prog.tags["M10_Delay"].members["PRE"].value)
```

```bash
['M10_Run', 'M10_Delay']
XIC(M10_Run)TON(M10_Delay,?,?);
2500
```

Only the top-level `name` is validated when substituting, so an invalid result fails early. Duplicate names inside the spec and other problems surface when the spec is added.

## How matching works

Replacements happen in a single pass using all keys at once, longest key first. This makes `{"Motor1": ..., "M1_": ...}` predictable, and results never cascade: `{"A": "B", "B": "C"}` turns `A` into `B` and `B` into `C`, never `A` into `C`. Empty keys raise `ValueError`.

Dict keys in a spec (member names such as `"PRE"`, operand paths) are left alone by default, because they usually belong to a type definition and are not instance specific. A broad mapping such as `{"a_": "m2_"}` must not turn the UDT member `a_Bool` into `m2_Bool`. Dict values are substituted.

```python
print(substitute(base, {"PRE": "PREX"}).tags[1].value)
```

```bash
{'PRE': 2500}
```

Pass `keys=True` to substitute dict keys as well, for example when operand comments are keyed by members whose names follow the instance prefix. If two keys become equal, `ValueError` is raised instead of silently dropping one.

```python
print(substitute(base, {"PRE": "PREX"}, keys=True).tags[1].value)
```

```bash
{'PREX': 2500}
```

!!! warning

    Matching is plain, case-sensitive substring matching with no word boundaries, so choose keys that can't appear in unrelated text. For example, `{"Run": "Go"}` also changes `M1_Run` into `M1_Go`. Prefixes such as `M1_` or whole instance names such as `Motor1` are safer keys than short common words.
