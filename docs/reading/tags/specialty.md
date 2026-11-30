# Specialty and alias tags

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    main_program = project.programs["MainProgram"]
    ```

## Specialty Tags: MESSAGE, MOTION_GROUP, AXIS_CIP_DRIVE

A few tag data types don't carry a normal scalar/structure/array value — Logix exports a single configuration block instead. Specialty tags do NOT have `.value`, `.members`, or `.elements`.

Several of the more common types have many of their properties exposed:

```python
# MESSAGE tags configure a CIP message instruction
params = project.tags["message_tag"].message_parameters
print(params.message_type)
print(params.connection_path)
print(params.local_element)
print(params.connected)
print(params.cache_connections)
```

```bash
CIP Data Table Write
AnotherPLC
message_data
True
True
```

```python
# MOTION_GROUP tags coordinate CIP Motion servo axes
group = project.tags["ServosMotionGroup"].motion_group_parameters
print(group.coarse_update_period)
print(group.auto_tag_update)
```

```bash
2000
Enabled
```

```python
# AXIS_CIP_DRIVE tags represent a single EtherNet/IP servo axis
axis = project.tags["testServo"].axis_parameters
print(axis.motion_group)
print(axis.motor_catalog_number)
print(axis.conversion_constant)
print(axis.position_units)
print(axis.maximum_speed)
print(axis.actuator_type)
print(axis.motor_rated_output_power)
```

```bash
ServosMotionGroup
VPL-B0631T-C
10000.0
mm
226.66667
Screw
0.31
```

Printing the tag itself shows the format that was found:

```python
print(project.tags["message_tag"])
```

```bash
MessageTag('message_tag', 'MESSAGE')
  name = 'message_tag'
  tag_type = 'Base'
  data_type = 'MESSAGE'
  external_access = 'Read/Write'
  class_ = 'Standard'
  opc_ua_access = 'None'
  description = 'write to AnotherPLC'
  special_data_format: 'Message'
```

Any other specialty tag is an `UnknownTag`, which exposes `special_data_format` (e.g. `"SomeCustomFormat"`) and `special_data_attributes` (a dict of the `<Data>` element attributes) so you can still get at the raw info.

## Alias Tags

Alias tags expose the path they point to, but do not contain the actual value.

```python
alias = main_program.tags["an_alias_tag"]
print(alias.tag_type)
print(alias.alias_for)
```

```bash
Alias
Local:1:I.Pt01.Data
```
