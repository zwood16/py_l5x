# Add-On Instructions (AOIs)

Similar to [UDTs](data-types.md), Add-On Instructions are user defined instructions that contain both tags and logic in a routine. Each AOI has parameters (inputs/outputs), local tags, and one or more routines containing the logic.

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```

All AOI definitions also live in single collection, keyed by name:

```python
for name, aoi in project.aois.items():
    print(name, aoi.revision)
```

```bash
Debounce 1.2
GenericInput 1.2
FanucAlarmLookup 1.0
FanucPNS 1.0
SeqCtrl 3.3
FanucRobot 1.4
LoopSimulation 1.0
TankLevelSimulation 1.0
```

## Parameters and Local Tags

The parameters of an AOI are contained in the `aoi.parameters` property, which is another collection of tag-like typed classes:

```python
aoi = project.aois["Debounce"]

for name, param in aoi.parameters.items():
    print(f"{name}: {param.data_type} ({param.usage})")
```

```bash
EnableIn: BOOL (Input)
EnableOut: BOOL (Output)
state: BOOL (Output)
onDelay: DINT (Input)
offDelay: DINT (Input)
```

Similarly, local tags (the AOI's internal variables) are in the `aoi.local_tags` property. Each one is a typed class like [tags](tags/index.md) and parameters. So, for example, you can use `isinstance()` to check the type:

```python
from py_l5x import AOILocalStructTag

for name, local in aoi.local_tags.items():
    print(f"{name}: {local.data_type}")
    if isinstance(local, AOILocalStructTag):
        print(f"  Members: {list(local.members.keys())}")
    else:
        print(f"  Value: {local.value}")
```

```bash
debounceOnTimer: TIMER
  Members: ['PRE', 'ACC', 'EN', 'TT', 'DN']
debounceOffTimer: TIMER
  Members: ['PRE', 'ACC', 'EN', 'TT', 'DN']
```

Both parameters and local tag type-classes mirror those used by [tags](tags/index.md) with the notable exception that strings, structs and arrays are not allowed as Input or Output parameters for AOIs.

`InOut` parameters and EnableIn/EnableOut (which have no default data), are plain `AOIParameter` objects that expose identity only: `name`, `data_type`, `usage`, `required`, `visible`, `description`, `tag_type`, and `is_inout`. Their per-operand comments are still available through `operand_comments`, however:

```python
seq = project.aois["FanucRobot"].parameters["seq"]
print(type(seq).__name__)
print(seq.is_inout)

for operand, comment in list(seq.operand_comments.items())[:3]:
    print(f"{operand}: {comment}")
```

```bash
AOIParameter
True
.FAULT.0: Robot fault did not reset when running
.FAULT.1: Robot did not stop (cstopi)
.FAULT.2: CMD Enable not on
```

## AOI Routines

AOI routines work the same as [program routines](programs.md). For example, here are the first few rungs of the `Logic` routine:

```python
print(aoi.routines["Logic"].as_text())
```

```bash
Rung 0 ---------------------------------
Comment
Debounce: Appplies a debounce timer to the AOI rung in condition and returns a "filtered" state output...
Logic
NOP();

Rung 1 ---------------------------------
Logic
MOVE(onDelay,debounceOnTimer.PRE)RES(debounceOffTimer);

Rung 2 ---------------------------------
Comment
Set the output state if the AOI is enabled for at least the debounce On Time...
Logic
[TON(debounceOnTimer,?,?) ,XIC(debounceOnTimer.DN) OTL(state) ];

...
```
