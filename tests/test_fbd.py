"""Tests for the Function Block Diagram object model (py_l5x.parsers.fbd)."""

from __future__ import annotations

from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

import py_l5x
from py_l5x.parsers.diagram import Attachment, DiagramElement, TextBox
from py_l5x.parsers.fbd import (
    FBDGSV,
    FBDJSR,
    FBDRET,
    FBDSBR,
    FBDSSV,
    FBDAddOnInstruction,
    FBDBlock,
    FBDContent,
    FBDFunction,
    FBDInputConnector,
    FBDInputRef,
    FBDOutputConnector,
    FBDOutputRef,
    FBDWire,
    _is_numeric_literal,
)

FIXTURE = Path(__file__).parent / "fixtures" / "example.L5X"


@pytest.fixture(scope="module")
def project() -> py_l5x.Project:
    return py_l5x.load(FIXTURE)


def _content(routine) -> FBDContent:
    el = routine._element.find("FBDContent")
    assert el is not None
    return FBDContent(el)


@pytest.fixture
def main_fbd(project) -> FBDContent:
    return _content(project.programs["ProcessSimulation"].routines["MainFBD"])


@pytest.fixture
def aoi_main(project) -> FBDContent:
    return _content(project.programs["TankLevel"].routines["MainRoutine"])


@pytest.fixture
def aoi_logic(project) -> FBDContent:
    return _content(project.aois["TankLevelSimulation"].routines["Logic"])


def _inline(xml: str) -> FBDContent:
    return FBDContent(ET.fromstring(xml))


class TestMainFBD:
    def test_content_fields(self, main_fbd):
        assert main_fbd.sheet_size == "Tabloid - 11 x 17 in"
        assert main_fbd.sheet_orientation == "Landscape"

    def test_sheets(self, main_fbd):
        sheets = main_fbd.sheets
        assert [s.number for s in sheets] == [1, 2]
        assert sheets[0].description == "Level_control_and_simulation"
        assert sheets[1].description == "Agitator_control"

    def test_sheet_element_counts(self, main_fbd):
        s1, s2 = main_fbd.sheets
        assert len(s1.elements) == 9
        assert len(s2.elements) == 4
        assert len(s1.input_refs) == 1
        assert len(s1.output_connectors) == 1
        assert len(s1.blocks) == 7
        assert len(s2.input_refs) == 1
        assert len(s2.input_connectors) == 1
        assert len(s2.blocks) == 2
        assert s1.aoi_blocks == []
        assert s1.text_boxes == []
        assert s1.attachments == []
        assert len(main_fbd.elements) == 13

    def test_element_types(self, main_fbd):
        s1 = main_fbd.sheets[0]
        assert isinstance(s1.elements[0], FBDInputRef)
        assert isinstance(s1.elements[1], FBDOutputConnector)
        assert all(isinstance(e, FBDBlock) for e in s1.elements[2:])
        assert [e.kind for e in s1.elements[:2]] == ["IRef", "OCon"]

    def test_input_ref(self, main_fbd):
        ref = main_fbd.sheets[0].input_refs[0]
        assert ref.id_ == 0
        assert (ref.x, ref.y) == (160, 420)
        assert ref.operand == "FlowIntoTank"
        assert ref.hide_desc is False

    def test_connectors_pair_by_name(self, main_fbd):
        ocon = main_fbd.sheets[0].output_connectors[0]
        icon = main_fbd.sheets[1].input_connectors[0]
        assert isinstance(icon, FBDInputConnector)
        assert ocon.name == icon.name == "TankLevel"
        assert ocon.id_ == 1
        assert icon.id_ == 10

    def test_block_fields(self, main_fbd):
        pide = main_fbd.element(7)
        assert isinstance(pide, FBDBlock)
        assert pide.type_ == "PIDE"
        assert pide.operand == "LevelController"
        assert pide.hide_desc is False
        assert pide.autotune_tag == ""
        assert pide.visible_pins[:3] == ["PV", "SPProg", "SPCascade"]
        assert len(pide.visible_pins) == 32
        assert pide.arrays == {}
        assert repr(pide) == "FBDBlock('PIDE', operand='LevelController', id=7)"

    def test_block_array(self, main_fbd):
        dedt = main_fbd.element(3)
        assert isinstance(dedt, FBDBlock)
        assert dedt.type_ == "DEDT"
        assert dedt.visible_pins == ["In", "Out"]
        assert dedt.arrays == {"StorageArray": "DEDT_01array"}

    def test_element_lookup_across_sheets(self, main_fbd):
        assert main_fbd.element(0).kind == "IRef"
        assert main_fbd.element(11).kind == "Block"
        assert main_fbd.element(10).kind == "ICon"
        with pytest.raises(KeyError):
            main_fbd.element(999)

    def test_wires(self, main_fbd):
        s1, s2 = main_fbd.sheets
        assert len(s1.wires) == 10
        assert len(s2.wires) == 3
        assert len(main_fbd.wires) == 13
        first = s1.wires[0]
        assert (first.from_id, first.from_param) == (0, None)
        assert (first.to_id, first.to_param) == (8, "SourceA")
        assert first.feedback is False
        assert repr(first) == "Wire(0 -> 8.SourceA)"
        to_con = s1.wires[3]
        assert (to_con.from_param, to_con.to_param) == ("Out", None)
        assert repr(to_con) == "Wire(4.Out -> 1)"

    def test_feedback_wires(self, main_fbd):
        fb = [w for w in main_fbd.wires if w.feedback]
        assert len(fb) == 2
        assert repr(fb[0]) == "FeedbackWire(4.Out -> 2.SourceB)"
        assert (fb[1].from_id, fb[1].from_param) == (7, "CVEU")
        assert (fb[1].to_id, fb[1].to_param) == (3, "In")

    def test_instructions(self, main_fbd):
        assert main_fbd.instructions() == [
            "ADD",
            "DEDT",
            "HLL",
            "LDLG",
            "MUL",
            "PIDE",
            "SUB",
            "D2SD",
            "GT",
        ]

    def test_operands_exclude_numeric_literal(self, main_fbd):
        assert main_fbd.element(9).operand == "20"  # type: ignore[attr-defined]
        assert main_fbd.operands() == [
            "FlowIntoTank",
            "ADD_01",
            "DEDT_01",
            "DEDT_01array",
            "HLL_01",
            "LDLG_01",
            "MUL_01",
            "LevelController",
            "SUB_01",
            "TankAgitator",
            "GRT_01",
        ]


class TestAOIBlocks:
    def test_aoi_blocks(self, aoi_main):
        sheet = aoi_main.sheets[0]
        assert sheet.number == 1
        assert len(sheet.blocks) == 1
        blocks = sheet.aoi_blocks
        assert [b.name for b in blocks] == ["LoopSimulation", "TankLevelSimulation"]
        b = blocks[1]
        assert isinstance(b, FBDAddOnInstruction)
        assert b.operand == "TankLevelSimulation_01"
        assert b.visible_pins == ["FlowIntoTank", "FlowOutOfTank", "TankLevel"]
        assert b.inout_parameters == {}
        assert b.id_ == 2
        assert "TankLevelSimulation_01" in repr(b)

    def test_instructions_and_operands(self, aoi_main):
        assert aoi_main.instructions() == [
            "PIDE",
            "LoopSimulation",
            "TankLevelSimulation",
        ]
        assert aoi_main.operands() == [
            "PIDE_01",
            "LoopSimulation_01",
            "TankLevelSimulation_01",
        ]

    def test_feedback_wire(self, aoi_main):
        wires = aoi_main.wires
        assert [w.feedback for w in wires] == [False, True]


class TestAOILogic:
    def test_text_boxes(self, aoi_logic):
        boxes = aoi_logic.sheets[0].text_boxes
        assert [b.id_ for b in boxes] == [21, 22, 23]
        assert all(isinstance(b, TextBox) for b in boxes)
        assert boxes[0].text.startswith("Calculate the")
        assert (boxes[0].x, boxes[0].y) == (280, 20)

    def test_attachments(self, aoi_logic):
        atts = aoi_logic.sheets[0].attachments
        assert [(a.from_id, a.to_id) for a in atts] == [(21, 19), (22, 20)]
        assert all(isinstance(a, Attachment) for a in atts)

    def test_text_boxes_are_elements(self, aoi_logic):
        assert len(aoi_logic.elements) == 24
        assert isinstance(aoi_logic.element(21), TextBox)

    def test_refs(self, aoi_logic):
        sheet = aoi_logic.sheets[0]
        assert len(sheet.input_refs) == 11
        assert [r.operand for r in sheet.output_refs] == ["TankLevel"]
        assert isinstance(sheet.output_refs[0], FBDOutputRef)

    def test_wires(self, aoi_logic):
        assert len(aoi_logic.wires) == 26
        assert sum(w.feedback for w in aoi_logic.wires) == 2

    def test_operands_skip_literals(self, aoi_logic):
        ops = aoi_logic.operands()
        assert "0" not in ops and "1" not in ops
        assert ops[:3] == ["EmptyTank", "FlowIntoTank", "FlowOutOfTank"]
        assert "TOT_01" in ops
        assert len(ops) == len(set(ops)) == 16


class TestNumericLiteral:
    @pytest.mark.parametrize(
        "text",
        ["20", "-5", "+3", "1.5", ".5", "1e3", "1.0E-3", "16#FF", "2#1010", "8#17"],
    )
    def test_numeric(self, text):
        assert _is_numeric_literal(text)

    @pytest.mark.parametrize("text", ["Tag1", "a.b", "1abc", "16#", "", "Tag[1]"])
    def test_not_numeric(self, text):
        assert not _is_numeric_literal(text)


INLINE = """
<FBDContent SheetSize="A" SheetOrientation="Portrait">
<Sheet Number="1">
<Function Type="SIZE" ID="1" X="0" Y="0"/>
<GSV ID="2" X="0" Y="0" Object="Task" Extra="v"/>
<SSV ID="3" X="0" Y="0" Object="Program"/>
<JSR ID="4" X="0" Y="0" Routine="Sub" In="InA 5" Ret="RetA RetB"/>
<SBR ID="5" X="0" Y="0" Ret="R1"/>
<RET ID="6" X="0" Y="0" In="I1 I2"/>
<AddOnInstruction Name="Foo" ID="7" X="0" Y="0" Operand="Foo_01"
  VisiblePins="A B">
<InOutParameter Name="Io" Argument="MyTag"/>
<InOutParameter Name="Io2" Argument="Other"/>
</AddOnInstruction>
<Block Type="PIDE" ID="8" X="0" Y="0" Operand="P1" AutotuneTag="AT1"/>
<Mystery ID="9" X="1" Y="2"/>
<Wire FromID="1" ToID="2"/>
</Sheet>
<Sheet Number="2">
<Mystery ID="10" X="1" Y="2"/>
</Sheet>
</FBDContent>
"""


class TestXsdOnlyElements:
    def test_function(self):
        sheet = _inline(INLINE).sheets[0]
        fn = sheet.functions[0]
        assert isinstance(fn, FBDFunction)
        assert fn.type_ == "SIZE"

    def test_gsv_ssv(self):
        sheet = _inline(INLINE).sheets[0]
        assert isinstance(sheet.gsvs[0], FBDGSV)
        assert sheet.gsvs[0].object_ == "Task"
        assert sheet.gsvs[0].extra_attributes == {"Extra": "v"}
        assert isinstance(sheet.ssvs[0], FBDSSV)
        assert sheet.ssvs[0].object_ == "Program"

    def test_jsr_sbr_ret(self):
        sheet = _inline(INLINE).sheets[0]
        jsr = sheet.jsrs[0]
        assert isinstance(jsr, FBDJSR)
        assert jsr.routine == "Sub"
        assert jsr.inputs == ["InA", "5"]
        assert jsr.returns == ["RetA", "RetB"]
        sbr = sheet.sbrs[0]
        assert isinstance(sbr, FBDSBR)
        assert sbr.returns == ["R1"]
        ret = sheet.rets[0]
        assert isinstance(ret, FBDRET)
        assert ret.inputs == ["I1", "I2"]

    def test_absent_lists_empty(self):
        jsr = FBDJSR(ET.fromstring('<JSR ID="1" Routine="X"/>'))
        assert jsr.inputs == [] and jsr.returns == []

    def test_inout_parameters(self):
        aoi = _inline(INLINE).sheets[0].aoi_blocks[0]
        assert aoi.inout_parameters == {"Io": "MyTag", "Io2": "Other"}

    def test_unknown_element_fallback(self):
        content = _inline(INLINE)
        mystery = content.element(9)
        assert type(mystery) is DiagramElement
        assert mystery.kind == "Mystery"
        assert (mystery.x, mystery.y) == (1, 2)
        assert [e.id_ for e in content.elements][-2:] == [9, 10]
        assert content.element(10).kind == "Mystery"

    def test_operands_and_instructions(self):
        content = _inline(INLINE)
        assert content.operands() == [
            "InA",
            "RetA",
            "RetB",
            "R1",
            "I1",
            "I2",
            "Foo_01",
            "MyTag",
            "Other",
            "P1",
            "AT1",
        ]
        assert content.instructions() == [
            "SIZE",
            "GSV",
            "SSV",
            "JSR",
            "SBR",
            "RET",
            "Foo",
            "PIDE",
        ]

    def test_wire_without_params(self):
        wire = _inline(INLINE).wires[0]
        assert isinstance(wire, FBDWire)
        assert wire.from_param is None and wire.to_param is None


class TestWrites:
    def test_block_operand_setter(self):
        content = _inline(INLINE)
        block = content.sheets[0].blocks[0]
        block.operand = "X"
        assert block._element.get("Operand") == "X"
        assert content.sheets[0].blocks[0].operand == "X"
        block.operand = None
        assert "Operand" not in block._element.attrib

    def test_hide_desc_setter(self):
        ref = FBDInputRef(ET.fromstring('<IRef ID="1" HideDesc="false"/>'))
        ref.hide_desc = True
        assert ref._element.get("HideDesc") == "true"

    def test_describe_runs(self, main_fbd):
        text = main_fbd.element(7).describe()
        assert "operand = 'LevelController'" in text


def test_routine_fbd_property() -> None:
    """Routine.fbd wraps FBDContent and is None for other languages."""
    project = py_l5x.load(str(FIXTURE))
    fbd = project.programs["ProcessSimulation"].routines["MainFBD"].fbd
    assert isinstance(fbd, py_l5x.FBDContent)
    assert [s.number for s in fbd.sheets] == [1, 2]
    assert isinstance(fbd.sheets[0], py_l5x.FBDSheet)
    assert project.programs["ProcessSimulation"].routines["MainLD"].fbd is None
    assert project.aois["LoopSimulation"].routines["Logic"].fbd is not None
