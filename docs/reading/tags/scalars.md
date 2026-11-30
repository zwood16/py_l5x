# Scalars and special types

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    main_program = project.programs["MainProgram"]
    ```

## Scalars: integers, booleans, floats

Scalar tags have a `.value` property and expose type-specific accessors:

```python
int_tag = main_program.tags["an_int"]
print(int_tag.value)
print(int_tag.data_type)
print(int_tag.radix)
print(int_tag.min)
print(int_tag.max)
```

```bash
0
INT
Decimal
None
None
```

Integer tags let you drill into individual bits or iterate over them. Each bit is a boolean which also carries over any bit comments or extended properties:

```python
dint_tag = main_program.tags["a_commented_dint"]

# iterate over the first 5 bits
for i, bit in enumerate(dint_tag.bits[:5]):
    print(f"bit({i}): {bit.value}  desc={bit.description!r}")

# access a single bit and print the description
print(f"This is bit 10's description: {dint_tag.bit(10).description}")
```

```bash
bit(0): False  desc='this is bit 0'
bit(1): False  desc='this is bit 1'
bit(2): False  desc=''

This is bit 10's description: this is bit 10
```

These tags can also have extended tag properties. Booleans can have state labels, and numerical values (floats and integers) can have min and max values.

```python
bool_tag = main_program.tags["a_bool_with_properties"]
print(bool_tag.value, bool_tag.state0, bool_tag.state1)

float_tag = main_program.tags["a_real_with_properties"]
print(float_tag.value, float_tag.min, float_tag.max)
```

```bash
False Off On
12.3 -10.0 400.0
```

Most properties (`description`, `engineering_unit`, `min`, `max`, `state0`, `state1`, `external_logging`) come from the tag-level `<Tag>` element in the L5X XML. Properties exist where they _can_ in the python objects of `py_l5x`, but the XML does not necessarily contain these values, so these values will be set to `None` or an empty string if the tag was not configured with these extended properties in Studio 5000. More specifically:

- `min` and `max` are only populated when the tag sets them; the data type's natural range is not assumed, so they return `None` otherwise.
- `description` and `engineering_unit` return `""` when absent (as do `state0` and `state1` on `BoolTag`),
- `external_logging` returns `None` if its not set

## Special Types: TIME, DATETIME, STRING

Some atomic types have special value representations. `TIME` and date time (`DT`) tags (Logix v34+) have a string literal value and a `unit` to follow the IEC standards for time variables.

```python
duration = main_program.tags["duration"]
print(type(duration).__name__, duration.value, duration.unit)

datetime_tag = main_program.tags["datetime"]
print(type(datetime_tag).__name__, datetime_tag.value, datetime_tag.unit)
```

```bash
TimeTag T#0us us
DateTimeTag DT#1970-01-01-00:00:00.000_000Z us
```

`STRING` tags have a quote-stripped text value, with the `LEN` and `DATA` fields available as members:

```python
string_tag = main_program.tags["a_string"]

print(repr(string_tag.value))
print(string_tag.members["LEN"])
```

```bash
'text from a string'
IntegerNode('DINT', path='.LEN')
  value: 18
```

!!! note

    The L5X file does not store `DATA` as an array of `SINT` like it is represented in Studio 5000, so accessing DATA also returns a string value. Accessing the `.value` of a string tag is suggested over looking at the DATA member. Use string slicing to access individual characters if needed.
