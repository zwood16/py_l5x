# Data types (UDTs)

User-defined data types (UDTs) are custom collections of other [tags](tags/index.md) (i.e. a struct). As all UDTs are defined globally, a single collection of UDTs contains all definitions:

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```

```python
# print all User Defined Data Types
print(project.data_types)

# or loop over them
for name in project.data_types:
    print(name)  # prints the same thing
```

```bash
DataTypesCollection([
    'A_UDT',
    'GenericRobotInputs',
    'GenericRobotIO',
    'GenericRobotOutputs',
    'robotAlarmCode',
    'robotString',
    'robotUI',
    'robotUO',
    'simple_udt'
])
```

The data type itself is just the definition, so it contains a fairly small list of properties and fields. The members of the structure are available under the `members` property which contains a collection of [tags](tags/index.md), each of which can contain all the information a PLC tag can carry.

```python
# Print the information in A_UDT
udts = project.data_types

print(udts["A_UDT"])
```

```bash
DataType('A_UDT')
  name = 'A_UDT'
  family = 'NoFamily'
  class_ = 'User'
  members:
    a_Bool: BIT
    on_off_bool: BIT
    a_sint: SINT
    a_sint_with_props: SINT
    a_real: REAL
    another_bool: BIT
    a_dint: DINT
    a_nested_UDT: simple_udt
    an_aoi: GenericInput
    an_array: REAL
```

Members can be accessed like any other collection:

```python
# access a single member and print its information
print(udts["A_UDT"].members["a_Bool"])
```

```bash
DataTypeMember('a_Bool', 'BIT')
  name = 'a_Bool'
  data_type = 'BIT'
  radix = 'Decimal'
  target = 'ZZZZZZZZZZA_UDT0'
  bit_number = 0
  external_access = 'Read/Write'
  description = 'This is a bool'
```

!!! note

    At this time, nested structures cannot be drilled down into like tags. You cannot see `a_nested_UDT`'s members from within `A_UDT`. Same goes for nested AOI's or built-in structs like `TIMER`. This is a limitation of how L5X files stores UDT's without the child tag's members.

    As a workaround, either drill down in a tag instance or search through `data_types` and `aois` for the member's tag type. Built-in type definitions can't be found anywhere in an L5X other than tag instances.

## Hidden Tags

If you print the members of a UDT, you may see tags you did not define with the name `ZZZZ...`.

```python
print(udts["A_UDT"].members)
```

```bash
BaseCollection([
    'ZZZZZZZZZZA_UDT0', # hidden padding member
    'a_Bool',
    'on_off_bool',
    'a_sint',
    ...
])
```

These are hidden `SINT` members that hold the UDT's `BOOL` members: Studio packs up to 8 consecutive BOOLs into each one, and the BOOLs show up as `BIT` members pointing at it (`target` and `bit_number`). They can be largely ignored, but are present as they are represented in the `L5X` XML.
