# Limitations

## Known Limitations

### Not All XML Components Have Parsers

Not all L5X components have wrappers/parsers yet. This includes several known top level XML tags:

- \<ParameterConnection\>
- \<Trends\>
- \<QuickWatchList\>
- \<CommPorts\>
- \<WallClockTime\>

> Note that the top level Project object exposes the `Project.root` XML element so you can manually find any extra info you need using Python's built-in [XML Element Tree](https://docs.python.org/3/library/xml.etree.elementtree.html).

### Some Attributes or Tags May Be Missing

Similarly, some attributes may be missing or hard to find. Attributes for objects can vary wildly, so I've done my best to expose common ones via a little reverse engineering of example files.

- As a fallback, all elements (Module, ProgramsCollection, etc.) also include a `_element` property that exposes the top level xml element.

Additionally, not all features or specialty tag types are supported. For example:

- Alarms
- Motion Coordinate Groups

These would need to be manually parsed using `project.root`.

### Write Support

- Write support covers values, documentation, tags, operand metadata, routines, rungs, programs, UDTs and AOIs, and is verified against Studio 5000 v37 and v38. See [Editing and writing L5X files](writing/index.md).
- Replacing a UDT or AOI with `replace()` resets the **local-tag values of AOI instances** that depend on it (for example every GenericInput instance when its Debounce local changes). Studio stores those values only in the tag's `L5K` data block, which py_l5x does not generate. Ordinary value writes keep the block, so AOI local values survive them.
- Renaming or removing tags, routines, programs and UDTs does not update references to them in logic like Studio 5000 does (renaming an AOI does update the type of its instances).
- FBD and SFC content cannot be edited structurally (adding or removing blocks, steps, transitions or wires). Edit the XML directly (`Routine._element`) or replace the whole routine `content` through specs. See [Function Block Diagram](reading/programs.md#function-block-diagram) and [Sequential Function Chart](reading/programs.md#sequential-function-chart).
