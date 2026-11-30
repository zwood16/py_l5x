# Controller Info

The `ControllerInfo` object exposes project-level metadata such as the controller name, processor type, firmware version, and project dates. For full-project exports, all metadata is populated and various amounts of extra attributes depending on safety, opc, time sync, etc. For [component exports](component-exports.md) (single Programs, AOIs, etc.), this info is sparse or `None` since Studio 5000 does include the full XML structure, but much of the info is stripped out if its not relevant to the exported object.

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```

```python
ctrl = project.controller

print(ctrl)
```

```bash
ControllerInfo('Example_PLC')
  name = 'Example_PLC'
  use = 'Target'
  processor_type = '5069-L310ERMS3'
  major_rev = '37'
  minor_rev = '11'
  project_creation_date = 'Tue Jun 30 10:14:37 2026'
  last_modified_date = 'Mon Oct 19 17:30:00 2026'
  project_sn = '16#0000_0000'
  safety_info: SafetyInfo(SafetyLevel='SIL3/PLe')
  time_synchronize: TimeSynchronize(PTPEnable=True)
  opc_ua_enabled_ports: 2
  ethernet_ports: EthernetPorts([1, 2])
  Extra Attributes:
    AutoDiagsEnabled = 'true'
    ...
```
