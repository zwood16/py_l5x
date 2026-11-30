# Source-protected AOIs and routines

A source-protected AOI is saved by Studio 5000 as an `<EncodedData EncodedType="AddOnInstructionDefinition">` element instead of an `<AddOnInstructionDefinition>`, and a protected routine as `<EncodedData EncodedType="Routine">` among the program's routines. They are listed in `project.protected_aois` (`ProtectedAOI`) and `program.protected_routines` (`ProtectedRoutine`); `project.aois` and `program.routines` hold readable definitions only. The encoded payload is never interpreted, and the elements are written back unchanged.

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```

`ProtectedAOI` has:

- `name`
- `encoded_type`
- `class_`
- `revision`
- `signature_id`
- `signature_timestamp`
- `edited_date`
- `software_revision`
- `encryption_config`
- `revision_note`

And (when present) `vendor` and `description`. Any missing attributes are `None`. Studio keeps the parameter definitions readable, so `parameters` is the same `AOIParametersCollection` a normal AOI has. `ProtectedRoutine` only has:

- `name`
- `encoded_type`
- `type_`
- `encryption_config`

```python
aoi = project.protected_aois["SeqCtrl_Protected"]
print(aoi.revision, len(aoi.parameters), aoi.parameters["mode"].description)
tag = project.programs["AnotherProgram"].tags["seqCtrl_Protected_Instance"]
print(tag.members["mode"].description)  # metadata from the visible parameters
print(list(project.programs["AnotherProgram"].protected_routines))
```

Tags of a protected AOI type read like any AOI-typed tag, and can be created with values (`tags.add("t", "SeqCtrl_Protected", value={"startupStep": 4321, "mode": True})`, or a `TagSpec` in a program spec). The layout comes from the readable `<Parameters>` and only Decorated data is written (Studio generates the L5K and keeps the encoded local tags at their defaults). Setting a value on an existing instance changes the Decorated data and keeps its L5K block, which holds the local tags' values. UDT members and AOI parameters/local tags of a protected type are refused (`ValueError`), as they have not been verified. Tags of a protected type have no spec, though: `Tag.to_spec()` raises `ValueError` (a rebuilt tag would reset the local tags' values), and so does `Program.to_spec()` for a program with a protected routine.

To clone a configured instance including the local tags' values (which exist only in L5K), copy its data: `new_tag.copy_data_from(old_tag)` replaces `new_tag`'s `<Data>` (all formats) with deep copies of `old_tag`'s. Both must be Base tags with the same `DataType` and `Dimensions` (`ValueError` otherwise, or if the source has no data). It works for any tag type.

Component exports copy a protected AOI's `EncodedData` unchanged as context (where a tag type or a call of the instruction needs it), and a Program export keeps its protected routines. Each such copy issues a `ProtectedContentWarning` (a `UserWarning`). A Program export also warns, naming each protected routine, that the tags and AOIs it uses could not be determined and are not included. Neither a protected AOI nor a protected routine can be an export target (`ValueError`). Studio 5000 v37 accepts these exports on import without the source key (verified through the SDK), including into a project that does not have the AOI yet.

```python
import warnings
from py_l5x import ProtectedContentWarning

with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    doc = project.export(project.programs["AnotherProgram"])
protected = [w for w in caught if issubclass(w.category, ProtectedContentWarning)]
```
