# Tags

Tags are typed variables. Each tag can be a scalar (a single value like an integer or boolean), a structure (an instance of a UDT or AOI), or an array. In `py_l5x` tags are instances of typed classes (`IntegerTag`, `BoolTag`, `StructTag`, `ArrayTag`, `StringTag`, etc.), so you access value data directly on the tag as well as general Studio 5000 tag properties and type specific properties like min/max, a list of bits, etc.

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    main_program = project.programs["MainProgram"]
    ```

```python
# print the value and description
a_tag = project.programs["MainProgram"].tags["a_commented_dint"]
print(f"{a_tag.name} = {a_tag.value} # {a_tag.description}")
```

```bash
a_commented_dint = 0 # a dint with bit comments
```

## Accessing Tags

Controller-scoped tags can be found in `project.controller_tags` which contains global tags without [module IO tags](../modules.md#module-io-tags). This mirrors how global tags are listed in the L5X file structure.

```python
# Show global tags excluding Modules
for name, tag in project.controller_tags.items():
    print(name, tag.data_type, tag.tag_type)
```

```bash
Add_Cream_M2 PHASE Base
Add_Egg_M2 PHASE Base
Add_Milk_M2 PHASE Base
Add_Sugar_M2 PHASE Base
Agitate_M2 PHASE Base
aixs0_MSF MOTION_INSTRUCTION Base
ALLOWABLE_ALARMS robotAlarmCode Base
axis0 AXIS_VIRTUAL Base
...
consumed_tag DINT Consumed
FlowIntoTank REAL Base
fromNormal_reset BOOL Base
...
message_data DINT Base
message_tag MESSAGE Base
produced_tag DINT Produced
ServosMotionGroup MOTION_GROUP Base
testServo AXIS_CIP_DRIVE Base
toSafety_reset BOOL Base
```

Similarly, `project.tags` includes the [module I/O tags](../modules.md#module-io-tags) using their derived global names. This is what the Controller Tags menu in Studio 5000 would show:

```python
# Check if the PLC has a local IO module with a configuration tag and print its type
print("Local:1:C" in project.tags)
print(type(project.tags["Local:1:C"]).__name__)
```

```bash
True
ModuleTagRef
```

A [Program's](../programs.md) local tags are nested under the program in a `tags` property:

```python
main_program = project.programs["MainProgram"]

# list the first 5 tags in MainProgram
for name, tag in list(main_program.tags.items())[:5]:
    print(name, tag.data_type)
```

```bash
an_alias_tag
an_input_param DINT
an_int INT
an_output_param REAL
an_unsigned_dint UDINT
```

## Tag Types and Properties

A `TagsCollection` returns one of several typed tag classes in `py_l5x`:

- `IntegerTag`
- `FloatTag`
- `BoolTag`
- `TimeTag`
- `DateTimeTag`
- `StringTag`
- `StructTag`
- `ArrayTag`
- `AtomicTag`
- `AliasTag`
- `MessageTag`
- `AxisTag`
- `MotionGroupTag`
- `UnknownTag`

All tags carry common metadata. These are valid for any tag found across the project.
- `name`
- `data_type` (SINT, DINT, etc.)
- `tag_type` (Base, Alias, etc.)
- `external_access`
- `constant` (true or false)
- `description`

For example:

```python
tag = main_program.tags["a_udt_instance"]
print(tag.name)
print(tag.data_type)
print(tag.tag_type)
print(tag.external_access)
print(tag.constant)
print(repr(tag.description))
```

```bash
a_udt_instance
A_UDT
Base
Read/Write
False
''
```

!!! note

    Tags are slightly different from [AOI Local Tags or Parameters](../aois.md#parameters-and-local-tags) because of the XML differences in the L5X and slightly different available properties, but they closely resemble the structure and usage of Tags.
