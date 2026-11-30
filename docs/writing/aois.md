# Add-On Instructions

AOIs are built from specs the same way as [UDTs](data-types.md). This page covers adding, changing, renaming and finding AOIs. See [Add-On Instructions](../reading/aois.md) for reading them.

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```

## Building an AOI from a spec

An `AOISpec` holds the parameters, local tags and routines. Parameters default to `Input`; use `usage=` for the others.

```python
from py_l5x import AOISpec, LocalTagSpec, ParameterSpec, RoutineSpec, RungSpec

spec = AOISpec(
    "MotorCtl",
    [
        ParameterSpec("Run", "BOOL", required=True, description="Run command"),
        ParameterSpec("Delay", "DINT", default=500, visible=True),
        ParameterSpec("Running", "BOOL", usage="Output", visible=True),
    ],
    local_tags=[LocalTagSpec("t", "TIMER")],
    routines=[
        RoutineSpec(
            "Logic",
            rungs=[
                RungSpec("MOVE(Delay,t.PRE);"),
                RungSpec("XIC(Run)TON(t,?,?);", comment="start delay"),
                RungSpec("XIC(t.DN)OTE(Running);"),
            ],
        )
    ],
    revision="1.0",
    description="Motor control",
)
project.aois.add(spec)
```

EnableIn and EnableOut are added automatically, and the Required/Visible flags follow Studio's rules (InOut parameters are always both). Defaults are written as full value trees.

```python
aoi = project.aois["MotorCtl"]
for name, p in aoi.parameters.items():
    print(f"{name}: {p.data_type} {p.usage} required={p.required} visible={p.visible}")
```

```bash
EnableIn: BOOL Input required=False visible=False
EnableOut: BOOL Output required=False visible=False
Run: BOOL Input required=True visible=True
Delay: DINT Input required=False visible=True
Running: BOOL Output required=False visible=True
```

## Local tags and routines

Local tags and routines read back like those of any AOI:

```python
print(aoi.local_tags["t"].data_type)
print(aoi.routines["Logic"].as_text())
```

```bash
TIMER
Rung 0 ---------------------------------
Logic
MOVE(Delay,t.PRE);

Rung 1 ---------------------------------
Comment
start delay
Logic
XIC(Run)TON(t,?,?);

Rung 2 ---------------------------------
Logic
XIC(t.DN)OTE(Running);
```

AOI routines can be RLL, ST or FBD. An FBD routine is carried as XML in `RoutineSpec(..., type_="FBD", content=...)`, the same way as in [program specs](programs.md#fbd-and-sfc-routines). SFC routines are not allowed, because Studio does not support SFC in an AOI.

## Changing an existing AOI

Get the definition as a spec with `to_spec()`, edit it, and pass it to `replace()`. Instances are migrated by parameter name. Here `Debounce` gains a `hold` parameter, and the `debounce` instance inside `GenericInput` gains the matching member:

```python
spec = project.aois["Debounce"].to_spec()
spec.parameters.append(ParameterSpec("hold", "DINT"))
project.aois.replace(spec)

print(list(project.aois["GenericInput"].local_tags["debounce"].members))
```

```bash
['EnableIn', 'EnableOut', 'state', 'onDelay', 'offDelay', 'hold']
```

!!! warning

    Replacing a UDT or AOI resets the local-tag values of AOI instances that depend on it. Studio keeps those values only in the `L5K` data block, which py_l5x cannot regenerate. Ordinary value writes keep that block, so AOI local values survive those.

### Changing the Required parameters

`replace()` refuses to change the list of Required parameters while the AOI is called anywhere, because Studio doesn't update call sites and the project would then fail to verify:

```python
spec = project.aois["Debounce"].to_spec()
spec.parameters.append(ParameterSpec("must", "BOOL", required=True))
project.aois.replace(spec)
```

```bash
ValueError: the required parameters of 'Debounce' change from [] to ['must'], which breaks 1 call site(s): aoi GenericInput routine Logic rung 2 (pass allow_signature_change=True to replace anyway)
```

Pass `allow_signature_change=True` to do it anyway, and fix the call sites yourself:

```python
project.aois.replace(spec, allow_signature_change=True)
```

## Finding and renaming

`call_sites()` lists every place an AOI is called in RLL and ST:

```python
for site in project.aois.call_sites("SeqCtrl"):
    print(site.container_kind, site.container, site.routine, site.number, site.text)
```

```bash
aoi FanucRobot Logic 9 SeqCtrl(seq,mode,disableHmiStart);
program MainProgram SequenceRoutine 2 SeqCtrl(sequence,1,0);
```

`rename()` also rewrites the call sites in RLL and ST:

```python
project.aois.rename("SeqCtrl", "SeqControl")
for site in project.aois.call_sites("SeqControl"):
    print(site.container_kind, site.container, site.routine, site.number, site.text)
```

```bash
aoi FanucRobot Logic 9 SeqControl(seq,mode,disableHmiStart);
program MainProgram SequenceRoutine 2 SeqControl(sequence,1,0);
```
