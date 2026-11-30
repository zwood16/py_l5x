# Editing and writing L5X files

!!! note

    Write support is new and verified against Studio 5000 **v37** and **v38**. Values (including whole structures and arrays), documentation, tags, operand metadata, routines and rungs can be edited. UDTs, AOIs, programs, and tags can be built from specs, edited, and migrated. Any object can be exported as a standalone component and specs can be stamped out as templates.

Any loaded project (full or component export) can be edited in place and written back. This page covers changing values and documentation and writing the file out. Adding and removing objects is covered on the pages linked under [Next steps](#next-steps).

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```

## Changing values

Assign to `value` on a tag, a member or an array element. Each of these edits the XML directly, so reading the value back shows the change.

```python
prog = project.programs["MainProgram"]

prog.tags["a_dint"].value = -77
print(prog.tags["a_dint"].value)
```

```bash
-77
```

Members of structures are reached through `members`, and array elements by index (a tuple for multi-dimensional arrays):

```python
prog.tags["a_timer"].members["PRE"].value = 5000  # TIMER preset
prog.tags["a_udt_instance"].members["a_real"].value = 9.5
prog.tags["a_2d_array"][1, 2].value = 42

print(prog.tags["a_timer"].members["PRE"].value)
print(prog.tags["a_udt_instance"].members["a_real"].value)
print(prog.tags["a_2d_array"][1, 2].value)
```

```bash
5000
9.5
42
```

Strings accept Logix escapes (`$l`, `$$`, `$'`, `$HH`). Here a newline in a Python string is stored as `$l` and read back as a newline:

```python
prog.tags["a_string"].value = "Line 1\nLine 2"
print(repr(prog.tags["a_string"].value))
```

```bash
'Line 1\nLine 2'
```

AOI parameter defaults are changed the same way by editing the values in the AOI definition:

```python
project.aois["Debounce"].parameters["onDelay"].value = 250
print(project.aois["Debounce"].parameters["onDelay"].value)
```

```bash
250
```

Values are written in the tag's radix exactly as Studio formats them (for example `16#0000_00ff` for a Hex DINT).

!!! note

    When a value changes, the tag's redundant `L5K` data block is removed, except on tags that contain AOI data (AOI-typed tags, or UDTs with AOI members). Studio keeps AOI local-tag values only in that block, and the edited Decorated values take precedence over it.

!!! note

    Bits of integers (`tag.bit(3)`) are read-only.

## Validation

Out-of-range integers, the wrong Python type, non-finite floats, and strings that are too long or contain characters outside Latin-1 raise `ValueError` or `TypeError`, and the XML is left unchanged.

```python
try:
    prog.tags["a_dint"].value = 2**31
except ValueError as e:
    print(e)

try:
    prog.tags["a_dint"].value = "x"
except TypeError as e:
    print(e)

print(prog.tags["a_dint"].value)  # unchanged
```

```bash
2147483648 out of range for DINT
DINT value must be an int, not str
-77
```

## Time and date values

Time values (`TIME`, `TIME32`, `LTIME`, and the `PRE`/`ACC` members of v38's `TIMER_T`) accept an `int` (microseconds, or nanoseconds for `LTIME`), a `datetime.timedelta`, or a literal string. They are stored in Studio's canonical form, so `"t#1h30m"` is stored as `"T#1h_30m"`.

```python
from datetime import timedelta

duration = prog.tags["duration"]  # TIME

duration.value = timedelta(hours=1, minutes=30)
print(duration.value)

duration.value = "t#1h30m"
print(duration.value)

duration.value = 2_500_000  # microseconds
print(duration.value)
```

```bash
T#1h_30m
T#1h_30m
T#2s_500ms
```

`TimeNode.count` and `as_timedelta()` read a time back as a number:

```python
duration.value = "T#1h30m"
print(duration.count)
print(duration.as_timedelta())
```

```bash
5400000000
1:30:00
```

Literals that Studio would silently discard are rejected with a `ValueError`: units out of order (`T#500ms5s`), units out of range (`T#90m`, `T#1500ms`; only days may exceed their range), and fractions (`T#2.5s`).

```python
for literal in ("T#500ms5s", "T#2.5s"):
    try:
        duration.value = literal
    except ValueError as e:
        print(e)
```

```bash
units out of order or repeated in 'T#500ms5s'
invalid TIME literal: 'T#2.5s'
```

`DT` and `LDT` take a timezone-aware `datetime` or a literal ending in `Z`.

## Structured values

Structures accept a (partial) dict and arrays a list (flat or nested) or a `{index: value}` dict. Members that aren't mentioned keep their current values. `to_python()` reads any node back as plain Python data.

```python
udt = prog.tags["a_udt_instance"]
udt.value = {"a_real": 3.5, "a_nested_UDT": {"lint": 77}, "an_array": {2: 2.5}}

print(udt.to_python()["a_nested_UDT"])
print(udt.to_python()["an_array"])
```

```bash
{'bool1': False, 'bool2': False, 'bool3': False, 'bool4': False, 'Dint': 0, 'real': 0, 'lint': 77}
[0.0, 0.0, 2.5, 0.0]
```

The whole assignment is validated first, so a bad value anywhere leaves the tag unchanged:

```python
try:
    udt.value = {"a_real": 1.0, "a_nested_UDT": {"lint": "bad"}}
except TypeError as e:
    print(e)

print(udt.members["a_real"].value)  # still 3.5, not 1.0
```

```bash
LINT value must be an int, not str
3.5
```

Dicts and lists can also be passed as `value=` when adding a tag. See [Tags, routines and rungs](tags-routines.md).

## Documentation

Descriptions and rung comments are plain string properties:

```python
prog.tags["a_dint"].description = "Edited description"
prog.routines["MainRoutine"].rungs[0].comment = "Edited rung comment"

print(prog.tags["a_dint"].description)
print(prog.routines["MainRoutine"].rungs[0].comment)
```

```bash
Edited description
Edited rung comment
```

## Writing the file

`write()` saves the project to a path. `to_string()` returns the same document as text, and `loads()` parses L5X text directly.

```python
from py_l5x import loads

project.write("my_project_edited.L5X")

text = project.to_string()
again = loads(text)
print(again.programs["MainProgram"].tags["a_dint"].value)
```

```bash
-77
```

The output matches Studio's own export format (UTF-8 BOM, CRLF line endings, CDATA sections), so it can be opened in Studio, or imported with Import Component, and diffs cleanly against the original. The file starts with the BOM and the XML declaration:

```python
print(open("my_project_edited.L5X", "rb").read(80))
```

```bash
b'\xef\xbb\xbf<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n<RSLogix5000Content '
```

## Next steps

- [Tags, routines and rungs](tags-routines.md): add, rename and remove tags, routines and rungs.
- [Data types (UDTs)](data-types.md): build and edit UDTs.
- [Add-On Instructions](aois.md): build and edit AOIs.
- [Programs](programs.md): build and edit programs.
- [Component export](export.md): export any object as a standalone file.
- [Templating repeated programs](templating.md): stamp out specs as templates.
- [Import format](../import-format.md): what Studio accepts on import.
