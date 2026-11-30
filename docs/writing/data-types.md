# Data types (UDTs)

User-defined data types are described with plain, JSON-friendly specs. `build_datatype()` produces the exact XML Studio exports, including the `<Dependencies>` Studio needs on import. This page covers adding, changing, renaming and removing UDTs. See [Data types](../reading/data-types.md) for reading them.

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```

## Building a UDT from a spec

Describe the type with `DataTypeSpec` and one `MemberSpec` per member, then add it to `project.data_types`:

```python
from py_l5x import DataTypeSpec, MemberSpec

spec = DataTypeSpec(
    "Motor_t",
    [
        MemberSpec("Run", "BOOL", description="Run command"),
        MemberSpec("Fault", "BOOL"),
        MemberSpec("Speed", "REAL", engineering_unit="rpm", min=0, max=1800),
        MemberSpec("Delay", "TIMER"),
    ],
    description="Motor interface",
)
project.data_types.add(spec)
print(project.data_types["Motor_t"])
```

```bash
DataType('Motor_t')
  name = 'Motor_t'
  family = 'NoFamily'
  class_ = 'User'
  description = 'Motor interface'
  members:
    Run: BIT
    Fault: BIT
    Speed: REAL
    Delay: TIMER
```

The BOOL members are packed into a hidden `SINT` host, the same layout GUI-made UDTs have, and they appear as `BIT` members:

```python
print(list(project.data_types["Motor_t"].members))
```

```bash
['ZZZZZZZZZZMotor_t0', 'Run', 'Fault', 'Speed', 'Delay']
```

See [Hidden Tags](../reading/data-types.md#hidden-tags) for more on these members.

Member types are checked when adding or replacing, because Studio silently accepts unknown ones:

```python
project.data_types.add(DataTypeSpec("Bad_t", [MemberSpec("x", "NOPE")]))
```

```bash
ValueError: member 'x': unknown data type 'NOPE'
```

## Creating a tag of the new type

Once the type exists, create tags of it like any other type, optionally with a value (see [Tags, routines and rungs](tags-routines.md)):

```python
project.controller_tags.add("Motor1", "Motor_t", value={"Speed": 900.0})
print(project.controller_tags["Motor1"].to_python())
```

```bash
{'Run': False, 'Fault': False, 'Speed': 900.0, 'Delay': {'PRE': 0, 'ACC': 0, 'EN': False, 'TT': False, 'DN': False}}
```

## String types

`DataTypeSpec.string(name, length)` creates a string type with the `LEN` and `DATA` members Studio uses:

```python
project.data_types.add(DataTypeSpec.string("Name_t", 20))
print(project.data_types["Name_t"])
```

```bash
DataType('Name_t')
  name = 'Name_t'
  family = 'StringFamily'
  class_ = 'User'
  max_length: 20
  members:
    LEN: DINT
    DATA: SINT
```

Tags of the type take a plain string value:

```python
project.controller_tags.add("Name1", "Name_t", value="Pump 1")
print(project.controller_tags["Name1"].to_python())
```

```bash
Pump 1
```

## Changing an existing UDT

Get the current definition as a spec with `to_spec()`, edit it, and pass it to `replace()`:

```python
spec = project.data_types["Motor_t"].to_spec()
spec.members.append(MemberSpec("Count", "DINT"))
project.data_types.replace(spec)
```

Every instance (nested in other types, in arrays, and in AOI defaults) is migrated by member name, with type conversions done the way Studio does them. The existing `Motor1` keeps its value and gains the new member:

```python
print(project.controller_tags["Motor1"].to_python())
```

```bash
{'Run': False, 'Fault': False, 'Speed': 900.0, 'Delay': {'PRE': 0, 'ACC': 0, 'EN': False, 'TT': False, 'DN': False}, 'Count': 0}
```

!!! warning

    Replacing a UDT resets the local-tag values of AOI instances that depend on it. Studio keeps those values only in the `L5K` data block, which py_l5x cannot regenerate. Ordinary value writes keep that block, so AOI local values survive those. See [Add-On Instructions](aois.md).

## Renaming and removing

`rename()` updates every reference outside logic:

```python
project.data_types.rename("Motor_t", "Drive_t")
print(project.controller_tags["Motor1"].data_type)
```

```bash
Drive_t
```

`remove()` refuses while the type is still used, and says where:

```python
project.data_types.remove("Drive_t")
```

```bash
ValueError: data type 'Drive_t' is in use by: controller tag Motor1
```

The same applies to the fixture's own types, for example `simple_udt`:

```bash
ValueError: data type 'simple_udt' is in use by: program MainProgram tag a_simple_udt_instance, program MainProgram tag a_simple_udt_with_overrides, data type A_UDT member a_nested_UDT
```

Remove the users first, then the type:

```python
project.controller_tags.remove("Motor1")
project.data_types.remove("Drive_t")
```

!!! note

    Operand comments on removed members are left in place, as Studio does.
