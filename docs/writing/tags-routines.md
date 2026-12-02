# Tags, routines and rungs

Tags, routines and rungs can be added, renamed, removed and documented on a loaded project. Everything here works on a full project or a component export. Changing the values of existing tags is covered in [Editing and writing](index.md).

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```


## Adding tags

Tag collections (`project.controller_tags`, or `program.tags` for program scope) have an `add()` method taking a name and a data type. Names are validated (Logix naming rules, case-insensitive duplicates).

```python
tags = project.controller_tags  # or program.tags
tags.add("Motor1_Run", "BOOL", description="Run command")
print(tags["Motor1_Run"])
```

```bash
BoolTag('Motor1_Run', 'BOOL')
  name = 'Motor1_Run'
  tag_type = 'Base'
  data_type = 'BOOL'
  description = 'Run command'
  radix: 'Decimal'
```

```python
try:
    tags.add("motor1_run", "BOOL")
except ValueError as e:
    print(e)

try:
    tags.add("1bad", "BOOL")
except ValueError as e:
    print(e)
```

```bash
tag 'motor1_run' already exists as 'Motor1_Run' (tag names are case-insensitive)
invalid tag name '1bad': use letters, digits and underscores, not starting with a digit
```

### Default data

New tags are written without a data block, so Studio gives them their type's default values. A tag added this way has no members to read yet:

```python
tags.add("Motor1_Timer", "TIMER")
print(list(tags["Motor1_Timer"].members))
```

```bash
[]
```

Setting a value, or calling `tag.initialize_data()`, writes the complete default value tree first. This works for any UDT, AOI or built-in type, using layouts taken from Studio itself.

```python
tags["Motor1_Timer"].initialize_data()
print(tags["Motor1_Timer"].to_python())
```

```bash
{'PRE': 0, 'ACC': 0, 'EN': False, 'TT': False, 'DN': False}
```

A value can also be given when the tag is added (a dict for structures, a list or `{index: value}` dict for arrays, as described under [structured values](index.md#structured-values)):

```python
tags.add("Delay", "TIMER", value={"PRE": 5000})
print(tags["Delay"].members["PRE"].value)
```

```bash
5000
```

!!! note

    Tags of types with special data formats (`MESSAGE`, `AXIS_*`, `ALARM_*`, and so on) can be added, but not given values.

### Arrays and radix

Use `dimensions` for arrays (an int, or a tuple for multi-dimensional arrays) and `radix` for the display radix.

```python
tags.add("Recipe", "DINT", dimensions=(4, 10), radix="Hex")
tags["Recipe"].initialize_data()
tags["Recipe"][1, 2].value = 255

print(tags["Recipe"].dimensions)
print(tags["Recipe"][1, 2].value)
```

```bash
(4, 10)
255
```

Studio rounds BOOL arrays up to a multiple of 32 elements, and `add()` does the same:

```python
tags.add("Flags", "BOOL", dimensions=40)
print(tags["Flags"].dimensions)
```

```bash
(64,)
```

### Aliases

`add_alias()` creates an alias tag pointing at another tag or operand.

```python
tags.add_alias("M1_Run", "Motor1_Run")
tags["Motor1_Run"].value = True
print(tags["M1_Run"])
```

```bash
AliasTag('M1_Run', '')
  name = 'M1_Run'
  tag_type = 'Alias'
  alias_for: 'Motor1_Run'
```

## Renaming and removing tags

```python
tags.rename("Recipe", "RecipeTable")
print("Recipe" in tags, "RecipeTable" in tags)

tags.remove("Flags")
print("Flags" in tags)
```

```bash
False True
False
```

!!! warning

    Removing or renaming a tag or routine does **not** update references to it in logic, aliases or `JSR` instructions, apart from a program's main and fault routine names, which follow a rename. Problems like undefined tags show up only when Studio verifies the project.

## Operand comments and metadata

Comments and metadata can be attached to individual operands of a tag, such as a timer's `.DN` bit or `.PRE` member:

```python
timer = tags["Motor1_Timer"]
timer.set_operand_comment(".DN", "Motor started")
timer.set_operand_metadata(".PRE", "engineering_unit", "ms")

print(timer.members["DN"].description)
print(timer.members["PRE"].engineering_unit)
```

```bash
Motor started
ms
```

## Routines

Routines are added to a program's `routines` collection. The type is RLL by default.

```python
routines = project.programs["MainProgram"].routines
r = routines.add("Motor1", description="Motor 1 logic")
print(r.type_)
```

```bash
RLL
```

Pass `"ST"` for a Structured Text routine and use `set_st_lines()` to fill it:

```python
st = routines.add("Calc", "ST")
st.set_st_lines(["IF Motor1_Run THEN", "    Count := Count + 1;", "END_IF;"])
print(st)
```

```bash
Routine('Calc', type='ST')
```

FBD and SFC routines are added with `content`, the diagram's `<FBDContent>`/`<SFCContent>` XML text (required for these types, not allowed for RLL/ST). The content is validated before anything is inserted, and its children are put into schema order. SFC is rejected in an Add-On Instruction. `Routine.set_content()` replaces the diagram of an existing FBD/SFC routine, keeping its name, description and position:

```python
fbd = routines.add(
    "Diagram",
    "FBD",
    content='<FBDContent SheetSize="A">\n<Sheet Number="1"/>\n</FBDContent>',
)
fbd.set_content('<FBDContent SheetSize="B">\n<Sheet Number="1"/>\n</FBDContent>')
```

Routines can be renamed, with the reference caveat described [above](#renaming-and-removing-tags):

```python
routines.rename("Calc", "Motor1_Calc")
print(list(routines))
```

```bash
['MainRoutine', 'SequenceRoutine', 'Motor1', 'Motor1_Calc']
```

## Rungs

`add_rung()` appends a rung, or inserts it at `index`. Rungs are renumbered automatically.

```python
r.add_rung("XIC(Motor1_Run)TON(Motor1_Timer,?,?);", comment="Start delay")
r.add_rung("NOP();", index=0)

for rung in r.rungs:
    print(rung.number, rung.text)
```

```bash
0 NOP();
1 XIC(Motor1_Run)TON(Motor1_Timer,?,?);
```

`remove_rung()` takes the rung index:

```python
r.remove_rung(0)

for rung in r.rungs:
    print(rung.number, rung.text)
```

```bash
0 XIC(Motor1_Run)TON(Motor1_Timer,?,?);
```

Rung text can be replaced by setting `rung.text`:

```python
r.rungs[0].text = "XIC(Motor1_Run)OTE(a_bool);"
print(r.rungs[0].text)
```

```bash
XIC(Motor1_Run)OTE(a_bool);
```

`add_rung` checks only that the text ends in `;` and that brackets are balanced. Anything else, including undefined tags, shows up only when Studio verifies the project.

```python
for text in ("XIC(a)", "XIC(a;"):
    try:
        r.add_rung(text)
    except ValueError as e:
        print(e)
```

```bash
rung text must end with ';'
unclosed '(' in rung text
```

!!! warning

    A literal preset in rung text (for example `TON(t,3000,0)`) overwrites the timer's preset on import. See [Import format](../import-format.md) for what Studio accepts on import.

!!! warning

    Different versions of Studio 5000 have different available instructions and tag types. v36, for example, changed many instructions such as `MOV`, which is now `MOVE`, and v38 no longer accepts `=>`/`=<` in Structured Text (use `>=`/`<=`). v38 also adds the `TIMER_T` type (a timer with `TIME` presets), which py_l5x supports. Its `ACC` member comes before `PRE`, unlike `TIMER`. Keep this in mind when modifying or creating logic, otherwise your version may reject the import.
