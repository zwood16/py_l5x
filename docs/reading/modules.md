# Modules

Modules represent other hardware (other PLCs, communication modules, analog/digital IO, servo drives, etc.) connected to this project's controller. Each module has ports (connection points), communication settings, and optional configuration/input/output tag payloads that define the data exchanged with the module.

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```

!!! note

    Only a few modules have been tested. Your results may vary with module parsing and how useful the available info is as it seems vary a lot device to device.

Like everything else, modules are a collection keyed by name:

```python
for name, mod in project.modules.items():
    print(f"{name}: {mod.catalog_number}")
```

```bash
Local: 5069-L310ERMS3
Test_Input_Module: 5069-IB16/A
Test_Safety_Input: 5069-IB8S/A
Fast_Local_Input: 5069-IB16F/A
ShopRobot: ETHERNET-MODULE
AnotherPLC: 5069-L306ER
ValveBank: EX600-SEN7/8
Test_Servo_Drive: 2198-H003-ERS2
PointIO: 1734-AENTR/B
PointIO_Input: 1734-IB8/C
PointIO_Output: 1734-OB8/C
PointIO_AnalogInput: 1734-IE2V/C
PointIO_AnalogOutput: 1734-OE2V/C
PointIO_SafetyInput: 1734-IB8S/B
PointIO_SafetyOutput: 1734-OB8S/B
Compact5000_IO_Adapter: 5069-AENTR
Remote_Output: 5069-OB16/B
```

A single module exposes its basic settings, its ports, and its communication connections:

```python
mod = project.modules["ShopRobot"]
print(mod.name)
print(mod.catalog_number)
print(mod.inhibited)
print(mod.ekey_state)

for port_id, port in mod.ports.items():
    print(f"Port {port_id}: {port.type} @ {port.address}")

if mod.communications:
    for cxn_name, cxn in mod.communications.connections.items():
        print(f"{cxn_name}: RPI={cxn.rpi}ms")
```

```bash
ShopRobot
ETHERNET-MODULE
False
Disabled
Port 2: Ethernet @ 192.168.0.3
Standard: RPI=10000ms
```

## Module IO tags

Module IO tags are also exposed under their Studio 5000 global names in `project.tags` to mirror how Studio 5000 shows the module connection. The name prefix depends on where the module is attached:

- **Local chassis:** `Local:<slot>:<suffix>` (e.g. `Local:1:C`)
- **Remote rack** (behind an adapter): `<AdapterName>:<slot>:<suffix>` (e.g. `PointIO:3:I`, `Compact5000_IO_Adapter:1:O`)
- **Network-attached:** `<ModuleName>:<suffix>` (e.g. `ValveBank:I`, `ValveBank:O`)

The suffix comes from the connection's `InputTagSuffix`/`OutputTagSuffix` when set, otherwise from the tag's data type, otherwise `I`/`O`. Configuration tags always use `C`.

Each entry is a `ModuleTagRef` which references the data in `project.modules` as these tags do not actually exist in the L5X as a `<Tag>` or similar despite what Studio 5000 shows. !!! note

!!! note

    Note that because the L5X doesn't actual list the tags in `<Tag>`, the names are derived as shown above and may not always be correct. 

```python
ref = project.tags["ValveBank:I"]
print(ref)
```

```bash
ModuleTagRef('ValveBank:I', '_0007:EX600_SEN78_85D36DB4:I:0')
  kind: 'I'
  external_access: 'Read/Write'
  opc_ua_access: 'None'
  members: [
    'ConnectionFaulted',
    'Data'
  ]
```

Anything missing from both the reference and the wrapped tag raises an `AttributeError` naming `ModuleTagRef`. Module tag names always contain `:`, while Logix controller tag names cannot, so the two never collide in `project.tags`.

```python
try:
    ref.elements  # ValveBank:I is a structure, so it has no elements
except AttributeError as e:
    print(e)
```

```bash
'ModuleTagRef' object has no attribute 'elements'
```

You can also get to the same tags directly off the module, which is where they live in the L5X file itself:

```python
for name, ref in project.modules["ShopRobot"].tags.items():
    print(name, ref.kind)
```

```bash
ShopRobot:C C
ShopRobot:I I
ShopRobot:O O
```
