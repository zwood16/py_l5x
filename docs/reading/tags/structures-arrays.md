# Structures and arrays

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    main_program = project.programs["MainProgram"]
    ```

## Structures and Nested Members

Structure tags ([UDT](../data-types.md) and [AOI](../aois.md) instances, built in objects like `TIMER`, etc.) have basic tag properties as well as a `.members` property containing a collection of tags contained in the structure.

```python
tag = main_program.tags["a_udt_instance"]
print(isinstance(tag, StructTag))
print(tag)
```

```bash
True
StructTag('a_udt_instance', 'A_UDT')
  name = 'a_udt_instance'
  tag_type = 'Base'
  data_type = 'A_UDT'
  external_access = 'Read/Write'
  opc_ua_access = 'None'
  members: [
    'a_Bool',
    'on_off_bool',
    'a_sint',
    'a_sint_with_props',
    'a_real',
    'another_bool',
    'a_dint',
    'a_nested_UDT',
    'an_aoi',
    'an_array'
  ]
```

Members of structures can be accessed the same way as any other collection and will return the appropriate type:

```python
print(tag.members["a_sint_with_props"])
```

```bash
IntegerNode('SINT', path='.A_SINT_WITH_PROPS')
  value: 0
  radix: 'Decimal'
  external_access: 'Read/Write'
  description: 'This is a SINT with extended properties'
  min: 0
  max: 25
  engineering_unit: 'mm'
  external_logging: False
```

Nested structures can be also be drilled into the same way that the parent structure is:

```python
tag = main_program.tags["a_udt_instance"]
nested_node = tag.members["a_nested_UDT"]

for name, child in nested_node.members.items():
    print(f"{name} = {child.value}")
```

```bash
bool1 = False
bool2 = False
bool3 = False
bool4 = False
Dint = 0
real = 0
lint = 0
```

## Arrays

Array tags, similar to structures, have an `.elements` property with all values in the array. Additionally, `__len__`, `__iter__`, and subscript access are defined for `ArrayTag` meaning the array data can be accessed similar to a python list.

```python
arr_tag = main_program.tags["a_2d_array"]
print(isinstance(arr_tag, ArrayTag))
print(len(arr_tag))
print(arr_tag.dimensions)

for i, element in enumerate(arr_tag.elements[:4]):
    print(f"[{i}] = {element.value}")
```

```bash
True
6
(2, 3)
[0] = 0
[1] = 0
[2] = 0
[3] = 0
```

Multi-dimensional arrays are flattened, but can still be indexed with Logix style notation:

```python
print(arr_tag[0].value)  # flat index
print(arr_tag[1, 2].value)  # row 1, column 2
```

## Per-Operand Metadata

Integer bits, structure and AOI members, and array elements can carry their own descriptions (comments) and extended properties (depending on the types). These can be accessed directly by selecting the bit or member. For example:

```python
print(main_program.tags["a_commented_dint"].bit(0).description)
```

```bash
this is bit 0
```

Or as a shortcut all member/bit descriptions can be gathered in a `dict` using `operand_comments` property.

```python
print(main_program.tags["a_commented_dint"].operand_comments)
```

```bash
{'.0': 'this is bit 0', '.1': 'this is bit 1', '.10': 'this is bit 10'}
```

For [UDTs](../data-types.md) and [AOIs](../aois.md), any extended data or comments defined in the definition is overwritten by matching data in the tag instance.
