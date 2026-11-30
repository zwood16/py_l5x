"""Tests for Routine.as_text / comments / logic on FBD and SFC routines."""

from __future__ import annotations

from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

import py_l5x
from py_l5x.parsers.routine import Routine

FIXTURE = Path(__file__).parent / "fixtures" / "example.L5X"


@pytest.fixture(scope="module")
def project() -> py_l5x.Project:
    return py_l5x.load(FIXTURE)


def _routine(xml: str) -> Routine:
    return Routine(ET.fromstring(xml))


class TestFbdFixture:
    def test_tank_level_main_routine(self, project):
        routine = project.programs["TankLevel"].routines["MainRoutine"]
        assert routine.as_text() == (
            "Sheet 1\n"
            "Elements\n"
            "  Block 0: PIDE(PIDE_01)\n"
            "  AddOnInstruction 1: LoopSimulation(LoopSimulation_01)\n"
            "  AddOnInstruction 2: TankLevelSimulation(TankLevelSimulation_01)\n"
            "Wires\n"
            "  PIDE_01.CVEU -> LoopSimulation_01.LoopOutput\n"
            "  LoopSimulation_01.SimulatedPV -> PIDE_01.PV (feedback)"
        )
        assert routine.logic == [
            "Block 0: PIDE(PIDE_01)",
            "AddOnInstruction 1: LoopSimulation(LoopSimulation_01)",
            "AddOnInstruction 2: TankLevelSimulation(TankLevelSimulation_01)",
            "PIDE_01.CVEU -> LoopSimulation_01.LoopOutput",
            "LoopSimulation_01.SimulatedPV -> PIDE_01.PV (feedback)",
        ]
        assert routine.comments == []

    def test_main_fbd_two_sheets(self, project):
        routine = project.programs["ProcessSimulation"].routines["MainFBD"]
        text = routine.as_text()
        first, second = text.split("\n\n")
        assert first == (
            "Sheet 1: Level_control_and_simulation\n"
            "Elements\n"
            "  IRef 0: FlowIntoTank\n"
            "  OCon 1: TankLevel\n"
            "  Block 2: ADD(ADD_01)\n"
            "  Block 3: DEDT(DEDT_01) StorageArray=DEDT_01array\n"
            "  Block 4: HLL(HLL_01)\n"
            "  Block 5: LDLG(LDLG_01)\n"
            "  Block 6: MUL(MUL_01)\n"
            "  Block 7: PIDE(LevelController)\n"
            "  Block 8: SUB(SUB_01)\n"
            "Wires\n"
            "  FlowIntoTank -> SUB_01.SourceA\n"
            "  ADD_01.Dest -> HLL_01.In\n"
            "  DEDT_01.Out -> LDLG_01.In\n"
            "  HLL_01.Out -> OCon:TankLevel\n"
            "  HLL_01.Out -> LevelController.PV\n"
            "  LDLG_01.Out -> SUB_01.SourceB\n"
            "  MUL_01.Dest -> ADD_01.SourceA\n"
            "  SUB_01.Dest -> MUL_01.SourceA\n"
            "  HLL_01.Out -> ADD_01.SourceB (feedback)\n"
            "  LevelController.CVEU -> DEDT_01.In (feedback)"
        )
        assert second == (
            "Sheet 2: Agitator_control\n"
            "Elements\n"
            "  IRef 9: 20\n"
            "  ICon 10: TankLevel\n"
            "  Block 11: D2SD(TankAgitator)\n"
            "  Block 12: GT(GRT_01)\n"
            "Wires\n"
            "  20 -> GRT_01.SourceB\n"
            "  ICon:TankLevel -> GRT_01.SourceA\n"
            "  GRT_01.Dest -> TankAgitator.ProgCommand"
        )
        assert routine.comments == ["Level_control_and_simulation", "Agitator_control"]
        assert "Sheet 1" not in "".join(routine.logic)
        assert routine.logic[0] == "IRef 0: FlowIntoTank"
        assert "20 -> GRT_01.SourceB" in routine.logic

    def test_aoi_logic_text_boxes(self, project):
        routine = project.aois["TankLevelSimulation"].routines["Logic"]
        text = routine.as_text()
        assert text.endswith(
            "Text\n"
            "  TextBox 21 (attached to SUB_01):\n"
            "    Calculate the\n"
            "    incremental net flow\n"
            "    into/out of the tank.\n"
            "  TextBox 22 (attached to TOT_01):\n"
            "    Make sure that the LowFlowCutoff is\n"
            "\n"
            "    set to maximum negative REAL to\n"
            "\n"
            "    allow a negative net flow to empty the\n"
            "\n"
            "    tank.\n"
            "  TextBox 23:\n"
            "    Handle the boundary\n"
            "    conditions for when the tank\n"
            "    fills or empties completely."
        )
        assert "  Elements" not in text and "\nElements\n" in text
        assert len(routine.comments) == 3
        assert routine.comments[0].startswith("Calculate the")
        assert not any(line.startswith("TextBox") for line in routine.logic)

    def test_program_logic_text(self, project):
        text = project.programs["ProcessSimulation"].logic_text()
        assert "Routine: MainFBD (FBD)" in text
        assert "  Block 7: PIDE(LevelController)" in text
        assert "[Unsupported routine type" not in text


class TestFbdInline:
    XML = """
    <Routine Name="R" Type="FBD"><FBDContent>
    <Sheet Number="1"><Description>line one
line two</Description>
    <Function Type="ABS" ID="1" X="0" Y="0"/>
    <Block Type="SQR" ID="2" X="0" Y="0"/>
    <AddOnInstruction Name="Foo" ID="3" X="0" Y="0" Operand="Foo_01">
      <InOutParameter Name="Io" Argument="MyTag"/>
    </AddOnInstruction>
    <JSR ID="4" X="0" Y="0" Routine="Sub" In="a b" Ret="c"/>
    <GSV ID="5" X="0" Y="0" Object="Task"/>
    <JSR ID="6" X="0" Y="0"/>
    <Mystery ID="7" X="0" Y="0" Foo="bar"/>
    <Wire FromID="1" ToID="2"/>
    <Wire FromID="3" FromParam="Out" ToID="1" ToParam="In"/>
    <Wire FromID="2" ToID="99"/>
    <TextBox ID="8" X="0" Y="0" Width="0"><Text>hello

</Text></TextBox>
    <TextBox ID="9" X="0" Y="0" Width="0"><Text>note</Text></TextBox>
    <Attachment FromID="8" ToID="2"/>
    <Attachment FromID="9" ToID="8"/>
    </Sheet></FBDContent></Routine>
    """

    def test_as_text(self):
        assert _routine(self.XML).as_text() == (
            "Sheet 1: line one\n"
            "  line two\n"
            "Elements\n"
            "  Function 1: ABS\n"
            "  Block 2: SQR\n"
            "  AddOnInstruction 3: Foo(Foo_01) Io=MyTag\n"
            "  JSR 4: JSR(Sub) In=a b Ret=c\n"
            "  GSV 5: GSV Object=Task\n"
            "  JSR 6: JSR\n"
            "  Mystery 7: Mystery Foo=bar\n"
            "Wires\n"
            "  ABS#1 -> SQR#2\n"
            "  Foo_01.Out -> ABS#1.In\n"
            "  SQR#2 -> #99\n"
            "Text\n"
            "  TextBox 8 (attached to SQR#2):\n"
            "    hello\n"
            "  TextBox 9 (attached to TextBox#8):\n"
            "    note"
        )

    def test_comments(self):
        assert _routine(self.XML).comments == ["line one\nline two", "hello", "note"]

    def test_empty_content(self):
        routine = _routine('<Routine Name="R" Type="FBD"><FBDContent/></Routine>')
        assert routine.as_text() == ""
        assert routine.logic == []
        assert routine.comments == []


class TestSfcFixture:
    def test_simple_motion(self, project):
        routine = project.programs["SFC_GearChange"].routines["SimpleMotion"]
        text = routine.as_text()
        assert text.startswith(
            "Step 0: Increment_ratio_dwn\n"
            "  Action 1: Action_006 PulseRisingEdge\n"
            "    gear_ratio :=\n"
            "    gear_ratio - .5;\n"
            "Step 2: Increment_ratio_up\n"
        )
        assert (
            "Step 4: ServosOn (initial)\n"
            "  Action 5: Action_000 NonStored\n"
            "    // Disabled b/c axis is virtual\n"
            "    //MSO(axis1, axis1_MSO);\n"
        ) in text
        assert "Step 12: Step_to_Next\nStep 13: Turn_on_gearing\n" in text
        assert (
            "Transition 17: Tran_000\n"
            "  axis1.ServoActionStatus & axis0.ServoActionStatus\n"
        ) in text
        assert "Branch 29: Selection Diverge (legs 30, 31, 32)\n" in text
        assert ("Links\n  Increment_ratio_dwn -> Tran_013\n") in text
        assert (
            "  Tran_000 -> Branch#26.Leg#27\n  Tran_002 -> Branch#26.Leg#28\n"
        ) in text
        assert "  Branch#26 -> Step_to_Next\n" in text
        assert "  Branch#29.Leg#30 -> Tran_010\n" in text
        assert "\nText\n  TextBox 36:\n    All information provided" in text

    def test_simple_motion_logic_and_comments(self, project):
        routine = project.programs["SFC_GearChange"].routines["SimpleMotion"]
        logic = routine.logic
        assert logic[:4] == [
            "Step 0: Increment_ratio_dwn",
            "Action 1: Action_006 PulseRisingEdge",
            "gear_ratio :=",
            "gear_ratio - .5;",
        ]
        assert "Action 5: Action_000 NonStored" in logic
        assert not any(line.startswith("//") for line in logic)
        assert "Links" not in logic and "Text" not in logic
        assert not any("->" in line for line in logic)
        comments = routine.comments
        assert comments[0].startswith("All information provided")
        assert "Disabled b/c axis is virtual" in comments
        assert "MSO(axis1, axis1_MSO);" in comments

    def test_recipe(self, project):
        routine = project.programs["Recipe_Ops"].routines["Recipe_Sweet_Cream_Op"]
        text = routine.as_text()
        assert (
            "Step 0: Reset_All\n"
            "  Action 1: Action_000 PulseRisingEdge\n"
            "    JSR(ResetAll);\n"
            "    Start := 0;\n"
        ) in text
        assert (
            "Transition 17: Tran_001\n  Add_Sugar.Complete AND\n  Add_Egg.Complete\n"
        ) in text
        assert "Branch 21: Simultaneous Diverge (legs 22, 23, 24)\n" in text
        assert ("  Tran_000 -> Branch#21\n  Tran_001 -> Branch#28\n") in text
        assert (
            "  Branch#21.Leg#22 -> Step_Agitate\n"
            "  Branch#21.Leg#23 -> Step_Add_Egg\n"
            "  Branch#21.Leg#24 -> Step_Add_Sugar\n"
            "  Branch#25 -> Tran_001\n"
        ) in text
        assert text.endswith(
            "Text\n"
            "  TextBox 37 (attached to Tran_000):\n"
            "    Manually set the Start tag to 1 to kick off the recipe"
        )
        assert routine.comments == [
            "Manually set the Start tag to 1 to kick off the recipe"
        ]

    def test_program_logic_text(self, project):
        text = project.programs["Recipe_Ops"].logic_text()
        assert "Step 0: Reset_All" in text
        assert "[Unsupported routine type" not in text


class TestSfcInline:
    XML = """
    <Routine Name="R" Type="SFC"><SFCContent>
    <Step ID="1" X="0" Y="0" Operand="S1" InitialStep="true">
      <Preset><STContent><Line Number="0">5</Line></STContent></Preset>
      <LimitHigh><STContent>
        <Line Number="0">a +</Line><Line Number="1">  b</Line>
      </STContent></LimitHigh>
      <Action ID="2" Operand="A1" Qualifier="Stored">
        <Preset><STContent><Line Number="0">3</Line></STContent></Preset>
        <Body><STContent>
          <Line Number="0">IF x THEN // note</Line>
          <Line Number="1">  y := 1;</Line>
          <Line Number="2">END_IF;</Line>
        </STContent></Body>
      </Action>
      <Action ID="3" Operand="A2" Qualifier="NonStored"/>
    </Step>
    <Transition ID="4" X="0" Y="0" Operand="T1"/>
    <Stop ID="5" X="0" Y="0" Operand="Stop_000"/>
    <SbrRet ID="6" X="0" Y="0" In="a" Ret="b"/>
    <SbrRet ID="7" X="0" Y="0"/>
    <Branch ID="8" X="0" Y="0" BranchType="Selection" BranchFlow="Diverge">
      <Leg ID="9"/><Leg ID="10"/>
    </Branch>
    <DirectedLink FromID="1" ToID="4" Show="true"/>
    <DirectedLink FromID="3" ToID="5" Show="true"/>
    <DirectedLink FromID="4" ToID="8" Show="true"/>
    <DirectedLink FromID="10" ToID="6" Show="true"/>
    <DirectedLink FromID="6" ToID="42" Show="true"/>
    </SFCContent></Routine>
    """

    def test_as_text(self):
        assert _routine(self.XML).as_text() == (
            "Step 1: S1 (initial)\n"
            "  Preset: 5\n"
            "  LimitHigh:\n"
            "    a +\n"
            "      b\n"
            "  Action 2: A1 Stored\n"
            "    Preset: 3\n"
            "    IF x THEN // note\n"
            "      y := 1;\n"
            "    END_IF;\n"
            "  Action 3: A2 NonStored\n"
            "Transition 4: T1\n"
            "Stop 5: Stop_000\n"
            "SbrRet 6: In=a Ret=b\n"
            "SbrRet 7:\n"
            "Branch 8: Selection Diverge (legs 9, 10)\n"
            "Links\n"
            "  S1 -> T1\n"
            "  A2 -> Stop_000\n"
            "  T1 -> Branch#8\n"
            "  Branch#8.Leg#10 -> SbrRet#6\n"
            "  SbrRet#6 -> #42"
        )

    def test_logic_strips_comments(self):
        assert _routine(self.XML).logic == [
            "Step 1: S1 (initial)",
            "Preset: 5",
            "LimitHigh:",
            "a +",
            "b",
            "Action 2: A1 Stored",
            "Preset: 3",
            "IF x THEN",
            "y := 1;",
            "END_IF;",
            "Action 3: A2 NonStored",
            "Transition 4: T1",
            "Stop 5: Stop_000",
            "SbrRet 6: In=a Ret=b",
            "SbrRet 7:",
            "Branch 8: Selection Diverge (legs 9, 10)",
        ]

    def test_comments(self):
        assert _routine(self.XML).comments == ["note"]
