# Programs, Routines, and Rungs

Programs are the main organizational units for logic in the controller. Each program contains local tags and one or more routines. Routines are where the actual logic lives — either in **ladder logic** format (RLL, relay ladder logic), **structured text** (ST), **function block diagrams** (FBD), or **sequential function charts** (SFC).

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    main_program = project.programs["MainProgram"]
    ```

Program can be found under `project.programs` or under their respective tasks:

```python
print(project.programs)
print(project.tasks["MainTask"].programs)
```

```bash
ProgramsCollection([
    'Add_Cream_M2',
    'Add_Egg_M2',
    'Add_Milk_M2',
    'Add_Sugar_M2',
    'Agitate_M2',
    'AnotherProgram',
    'EventProgram',
    'Heat_M2',
    'MainProgram',
    'PeriodicProgram',
    'ProcessSimulation',
    'Recipe_Ops',
    'Robot',
    'SafetyProgram',
    'SFC_GearChange',
    'TankLevel',
    'Unscheduled'
])
_ScheduledPrograms(['MainProgram', 'AnotherProgram', 'Robot', 'SFC_GearChange', 'Add_Cream_M2', 'Add_Egg_M2', 'Add_Milk_M2', 'Add_Sugar_M2', 'Agitate_M2', 'Heat_M2', 'Recipe_Ops'])
```

Every program names it's main routine (the entry point) with the `main_routine_name` property:

```python
for prog_name, prog in project.programs.items():
    print(prog_name, "-", prog.main_routine_name)
```

```bash
Add_Cream_M2 - 
Add_Egg_M2 - 
Add_Milk_M2 - 
Add_Sugar_M2 - 
Agitate_M2 - 
AnotherProgram - Main
EventProgram - Main
Heat_M2 - 
MainProgram - MainRoutine
PeriodicProgram - main
ProcessSimulation - MainLD
Recipe_Ops - MainRoutine
Robot - Main
SafetyProgram - Main
SFC_GearChange - SimpleMotion
TankLevel - MainRoutine
Unscheduled - Main
```

Programs hold their routines in a collection, and have a few flags:

```python
print(main_program.disabled)
print(main_program.test_edits)

for rtn_name, rtn in main_program.routines.items():
    print(f"{rtn_name} ({rtn.type_})")
```

```bash
False
False
MainRoutine (RLL)
SequenceRoutine (RLL)
```

## Ladder logic

RLL routines have a list of `rungs`. Each rung has a `number`, its neutral `text` (the ladder logic), and an optional `comment`:

```python
rtn = main_program.routines["SequenceRoutine"]

rung = rtn.rungs[2]
print(f"Rung {rung.number}: {rung.text}")
print(rung.comment)
```

```bash
Rung 2: SeqCtrl(sequence,1,0);
/////////   Sequence Status and Control   /////////

<
Note: the "mode" should typically be connected to the system mode (1/True for Auto)
...
>
```

## Structured text

ST routines have `st_code` (the full body as a string) and `st_lines`:

```python
st_rtn = project.programs["AnotherProgram"].routines["StructuredTextRoutine"]

# print the first 15 lines
for line in st_rtn.st_lines[:15]:
    print(line.number, line.text)
```

```bash
0 (*
1 Example of a structured text program. Loops through an inc a number
2
3 This is a multiline comment
4 	- Some indented text
5
6 *)
7
8 // loop here
9 j := 0;
10 for i:=0 to 31 by 1 do
11  	if i mod 2 = 1 then
12		    j := j+1;
13	    end_if;
14 end_for;
```

## Function Block Diagram

FBD routines expose their diagram through `fbd`, an `FBDContent` (`None` for any other routine type). A diagram is split into sheets. Every element has an `id_` that is unique across the whole routine, and wires connect elements by those IDs.

```python
fbd = project.programs["ProcessSimulation"].routines["MainFBD"].fbd

print(fbd)
print(fbd.sheet_size, fbd.sheet_orientation)
for sheet in fbd.sheets:
    print(sheet, sheet.description, len(sheet.elements))
```

```bash
FBDContent(sheets=2)
Tabloid - 11 x 17 in Landscape
FBDSheet(1) Level_control_and_simulation 9
FBDSheet(2) Agitator_control 4
```

### Sheet elements

Each sheet has a typed list for every kind of element: `input_refs`, `output_refs`, `input_connectors`, `output_connectors`, `blocks`, `functions`, `aoi_blocks`, `gsvs`, `ssvs`, `jsrs`, `sbrs`, `rets` and `text_boxes`. `elements` returns all of them in document order.

```python
sheet = fbd.sheets[0]
print(sheet.input_refs)
print(sheet.output_connectors)
print(sheet.blocks[:3])
```

```bash
[FBDInputRef('FlowIntoTank', id=0)]
[FBDOutputConnector('TankLevel', id=1)]
[FBDBlock('ADD', operand='ADD_01', id=2), FBDBlock('DEDT', operand='DEDT_01', id=3), FBDBlock('HLL', operand='HLL_01', id=4)]
```

Sheet connectors (`ICon` / `OCon`) carry a signal from one sheet to another, and pair up by `name`.

### Blocks

A block has its instruction `type_`, the backing tag in `operand`, its `visible_pins`, and any array operands in `arrays`. `fbd.element()` finds any element by ID, on any sheet:

```python
pide = fbd.element(7)
print(pide.type_, pide.operand, pide.hide_desc)
print(pide.visible_pins[:4])
print(fbd.element(3).arrays)  # array parameter -> tag
```

```bash
PIDE LevelController False
['PV', 'SPProg', 'SPCascade', 'RatioProg']
{'StorageArray': 'DEDT_01array'}
```

Add-On Instruction blocks are in `aoi_blocks`, with the AOI's `name`, the instance tag in `operand`, and `visible_pins`:

```python
tank = project.programs["TankLevel"].routines["MainRoutine"].fbd
for aoi_block in tank.sheets[0].aoi_blocks:
    print(aoi_block.name, aoi_block.operand, aoi_block.visible_pins)
```

```bash
LoopSimulation LoopSimulation_01 ['LoopOutput', 'SimulatedPV', 'DeadtimeInv']
TankLevelSimulation TankLevelSimulation_01 ['FlowIntoTank', 'FlowOutOfTank', 'TankLevel']
```

### Wires

Wires are in `sheet.wires`, or `fbd.wires` for every sheet. Each wire has `from_id`, `from_param`, `to_id` and `to_param`. A param is `None` when that end is a reference or connector rather than a block pin, and `feedback` is true for a feedback wire:

```python
for wire in sheet.wires[:3] + sheet.wires[-2:]:
    print(wire, wire.feedback, wire.from_param)
```

```bash
Wire(0 -> 8.SourceA) False None
Wire(2.Dest -> 4.In) False Dest
Wire(3.Out -> 5.In) False Out
FeedbackWire(4.Out -> 2.SourceB) True Out
FeedbackWire(7.CVEU -> 3.In) True CVEU
```

Text boxes, and their attachments to elements, are in `sheet.text_boxes` and `sheet.attachments`.

### Operands and instructions

`operands()` lists every tag the diagram references (block operands, array operands, AOI arguments and so on), without duplicates and without numeric literals such as `Operand="20"`. `instructions()` lists the instructions it uses:

```python
print(fbd.operands())
print(fbd.instructions())
```

```bash
['FlowIntoTank', 'ADD_01', 'DEDT_01', 'DEDT_01array', 'HLL_01', 'LDLG_01', 'MUL_01', 'LevelController', 'SUB_01', 'TankAgitator', 'GRT_01']
['ADD', 'DEDT', 'HLL', 'LDLG', 'MUL', 'PIDE', 'SUB', 'D2SD', 'GT']
```

!!! note

    The FBD view is read-only. Declared fields read and write the element's attributes (for example `block.operand = "NewTag"`), but you can't add or remove blocks or wires. To change a diagram as a whole, carry it through a spec (see [Programs](../writing/programs.md#fbd-and-sfc-routines)).

    `Function`, `GSV`, `SSV`, `JSR`, `SBR`, `RET` and `InOutParameter` elements are modelled from the Rockwell XSD only and have not been verified against real exports. Elements with no wrapper are returned as generic `DiagramElement` objects, and unknown attributes stay reachable through `extra_attributes`.

## Sequential Function Chart

SFC routines expose their chart through `sfc`, an `SFCContent` (`None` for any other routine type). A chart is a graph: steps, transitions, branches, stops and subroutine returns each have an `id_` that is unique within the routine, and links connect them by those IDs.

```python
sfc = project.programs["SFC_GearChange"].routines["SimpleMotion"].sfc
```

The chart lists its elements by kind in `steps`, `transitions`, `branches`, `stops`, `sbr_rets`, `links`, `text_boxes` and `attachments`, and all of them in document order in `elements`. `element(id_)` finds any element by ID, including the actions inside steps and the legs of branches.

### Steps and actions

`initial_steps` gives the step the chart starts in. Each step holds its actions, and each action has an `operand`, a `qualifier` and its structured text `body` as a list of lines:

```python
print(sfc.initial_steps)

step = sfc.initial_steps[0]
for action in step.actions:
    print(action.operand, action.qualifier, action.body)
```

```bash
[SFCStep('ServosOn', id=4, initial)]
Action_000 NonStored ['// Disabled b/c axis is virtual', '//MSO(axis1, axis1_MSO);']
Action_008 NonStored ['// Disabled b/c axis is virtual', '//mso (axis0, axis0_MSO);']
Action_009 Pulse ['gear_ratio := 0;']
```

### Transitions

A transition's `condition` is also structured text, as a list of lines:

```python
for transition in sfc.transitions[:2]:
    print(transition, transition.condition)
```

```bash
SFCTransition('Tran_000', id=17) ['axis1.ServoActionStatus & axis0.ServoActionStatus']
SFCTransition('Tran_002', id=18) ['NOT input_0;']
```

### Branches and links

Branches have `legs`, and each leg has its own ID:

```python
for branch in sfc.branches:
    print(branch, [leg.id_ for leg in branch.legs])

print(sfc.links[:3])
```

```bash
SFCBranch(Selection Converge, id=26, legs=[27, 28]) [27, 28]
SFCBranch(Selection Diverge, id=29, legs=[30, 31, 32]) [30, 31, 32]
SFCBranch(Selection Converge, id=33, legs=[34, 35]) [34, 35]
[SFCLink(0 -> 24), SFCLink(2 -> 23), SFCLink(4 -> 17)]
```

Links through a branch connect to its legs. For a diverging branch, a link goes *to* the branch and one link goes *from* each leg. A converging branch is the reverse: a link goes *to* each leg and one link goes *from* the branch. `successors()` and `predecessors()` follow the links from a node, and a leg knows its `branch`:

```python
print(sfc.successors(30))  # a leg of the diverging branch 29
print(sfc.predecessors(27))  # a leg of the converging branch 26

leg = sfc.element(27)
print(leg, leg.branch)
```

```bash
[SFCTransition('Tran_010', id=21)]
[SFCTransition('Tran_000', id=17)]
SFCLeg(id=27) SFCBranch(Selection Converge, id=26, legs=[27, 28])
```

### Operands and embedded structured text

`st_blocks()` lists every piece of embedded structured text (action bodies, transition conditions and presets) with its owner and role. `operands()` lists the tags used by steps, actions, transitions and stops:

```python
print([(b.owner, b.role) for b in sfc.st_blocks()[:2]])
print(sfc.operands()[:8])
```

```bash
[(SFCAction('Action_006', 'PulseRisingEdge', id=1), 'Body'), (SFCAction('Action_003', 'PulseRisingEdge', id=3), 'Body')]
['Increment_ratio_dwn', 'Action_006', 'Increment_ratio_up', 'Action_003', 'ServosOn', 'Action_000', 'Action_008', 'Action_009']
```

!!! note

    The SFC view is read-only. Declared fields read and write the element's attributes, but you can't add or remove steps, transitions or links. To change a chart as a whole, carry it through a spec (see [Programs](../writing/programs.md#fbd-and-sfc-routines)).

    `Stop` and `SbrRet` elements and step/action presets are modelled from the Rockwell XSD only and have not been verified against real exports. Elements with no wrapper are returned as generic `DiagramElement` objects, and unknown attributes stay reachable through `extra_attributes`.

## Logic and comments

Every routine type exposes `logic` and `comments`:

- **RLL**: `logic` is each rung's neutral text; `comments` are the rung comments.
- **ST**: `logic` is the code with comments stripped; `comments` are the `//` and `(* ... *)` comments.
- **FBD**: `logic` is the element and wire lines of `as_text()` (no headers, indentation or text boxes); `comments` are the sheet descriptions followed by the text box texts.
- **SFC**: `logic` is one string per element header or ST line, with ST comments removed; `comments` are the text box texts followed by the comments found in the chart's embedded ST.

```python
print(rtn.logic[:3])
print(st_rtn.logic[:2])
print(len(rtn.comments))
```

```bash
['NOP();', 'NOP();', 'SeqCtrl(sequence,1,0);']
['j := 0;', 'for i:=0 to 31 by 1 do']
10
```

`Routine.as_text()` / `print_text()` and `Program.logic_text()` / `print_logic_text()` render ladder rungs as a header, an optional `Comment` block with the full (possibly multi-line) comment, and a `Logic` block. Rungs are separated by a blank line, and the `Comment` block is omitted when a rung has no comment. `print_text()` and `print_logic_text()` print the result, and `print_logic_text()` also returns the text:

```python
project.programs["AnotherProgram"].routines["io"].print_text()
```

```bash
Rung 0 ---------------------------------
Logic
GenericInput(TestInput,Local:1:I.Pt00.Data);

Rung 1 ---------------------------------
Comment
Example of writing a message to another PLC
Logic
MSG(message_tag);
```

FBD routines print each sheet as a `Sheet <n>: <description>` header followed by `Elements`, `Wires` and `Text` sections, leaving out empty ones. Wire ends are named by their tag operand, by `ICon:<Name>` / `OCon:<Name>` for sheet connectors, or by `<Type>#<id>` for blocks with no operand. Feedback wires are marked `(feedback)`:

```python
project.programs["TankLevel"].routines["MainRoutine"].print_text()
```

```bash
Sheet 1
Elements
  Block 0: PIDE(PIDE_01)
  AddOnInstruction 1: LoopSimulation(LoopSimulation_01)
  AddOnInstruction 2: TankLevelSimulation(TankLevelSimulation_01)
Wires
  PIDE_01.CVEU -> LoopSimulation_01.LoopOutput
  LoopSimulation_01.SimulatedPV -> PIDE_01.PV (feedback)
```

SFC routines list the elements in document order (steps with their actions and ST indented below them, transitions with their conditions, and branches), followed by a `Links` section and a `Text` section. Links through branches use `Branch#<id>` and `Branch#<id>.Leg#<id>`:

```python
text = project.programs["Recipe_Ops"].routines["Recipe_Sweet_Cream_Op"].as_text()
lines = text.splitlines()

print("\n".join(lines[:4]))
print("...")
print("\n".join(lines[-14:-8]))
```

```bash
Step 0: Reset_All
  Action 1: Action_000 PulseRisingEdge
    JSR(ResetAll);
    Start := 0;
...
  Tran_002 -> Step_Add_Milk
  Tran_003 -> Reset_All
  Tran_004 -> Wait_For_Start
  Branch#21.Leg#22 -> Step_Agitate
  Branch#21.Leg#23 -> Step_Add_Egg
  Branch#21.Leg#24 -> Step_Add_Sugar
```
