"""Tests for the SFC object model (py_l5x.parsers.sfc)."""

from __future__ import annotations

from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

import py_l5x
from py_l5x.parsers.diagram import Attachment, DiagramElement, TextBox
from py_l5x.parsers.sfc import (
    SFCAction,
    SFCBranch,
    SFCContent,
    SFCLeg,
    SFCLink,
    SFCSbrRet,
    SFCStBlock,
    SFCStep,
    SFCStop,
    SFCTransition,
)

FIXTURE = Path(__file__).parent / "fixtures" / "example.L5X"


@pytest.fixture(scope="module")
def project() -> py_l5x.Project:
    return py_l5x.load(FIXTURE)


def _content(project: py_l5x.Project, program: str, routine: str) -> SFCContent:
    el = project.programs[program].routines[routine]._element
    sfc = el.find("SFCContent")
    assert sfc is not None
    return SFCContent(sfc)


@pytest.fixture(scope="module")
def motion(project: py_l5x.Project) -> SFCContent:
    return _content(project, "SFC_GearChange", "SimpleMotion")


@pytest.fixture(scope="module")
def recipe(project: py_l5x.Project) -> SFCContent:
    return _content(project, "Recipe_Ops", "Recipe_Sweet_Cream_Op")


def _inline(xml: str) -> SFCContent:
    return SFCContent(ET.fromstring(xml))


class TestContentAttributes:
    def test_attributes(self, motion: SFCContent) -> None:
        assert motion.sheet_size == "Letter - 8.5 x 11 in"
        assert motion.sheet_orientation == "Landscape"
        assert motion.step_name == "Step"
        assert motion.transition_name == "Tran"
        assert motion.action_name == "Action"
        assert motion.stop_name == "Stop"
        assert motion.use == ""

    def test_portrait(self, recipe: SFCContent) -> None:
        assert recipe.sheet_orientation == "Portrait"


class TestSteps:
    def test_counts(self, motion: SFCContent, recipe: SFCContent) -> None:
        assert len(motion.steps) == 7
        assert len(recipe.steps) == 8

    def test_initial_step(self, motion: SFCContent) -> None:
        initial = motion.initial_steps
        assert [s.operand for s in initial] == ["ServosOn"]
        assert initial[0].id_ == 4
        assert repr(initial[0]) == "SFCStep('ServosOn', id=4, initial)"

    def test_step_fields(self, motion: SFCContent) -> None:
        step = motion.steps[2]
        assert (step.id_, step.x, step.y) == (4, 240, 360)
        assert step.kind == "Step"
        assert step.hide_desc is False
        assert (step.desc_x, step.desc_y, step.desc_width) == (298, 345, 0)
        assert step.preset_uses_expr is False
        assert step.limit_high_uses_expr is False
        assert step.limit_low_uses_expr is False
        assert step.show_actions is True
        assert motion.steps[0].hide_desc is True

    def test_no_presets_in_fixture(self, motion: SFCContent) -> None:
        step = motion.steps[2]
        assert step.preset is None
        assert step.limit_high is None
        assert step.limit_low is None

    def test_step_without_actions(self, motion: SFCContent) -> None:
        step = motion.element(12)
        assert isinstance(step, SFCStep)
        assert step.actions == []

    def test_initial_step_setter(self, project: py_l5x.Project) -> None:
        content = _content(project, "Recipe_Ops", "Recipe_Sweet_Cream_Op")
        step = content.initial_steps[0]
        assert step.operand == "Wait_For_Start"
        step.initial_step = False
        assert step._element.get("InitialStep") == "false"
        assert content.initial_steps == []
        step.initial_step = True
        assert step._element.get("InitialStep") == "true"


class TestActions:
    def test_actions(self, motion: SFCContent) -> None:
        actions = motion.steps[2].actions
        assert [(a.id_, a.operand, a.qualifier) for a in actions] == [
            (5, "Action_000", "NonStored"),
            (6, "Action_008", "NonStored"),
            (7, "Action_009", "Pulse"),
        ]
        assert repr(actions[0]) == "SFCAction('Action_000', 'NonStored', id=5)"
        assert actions[0].is_boolean is False
        assert actions[0].preset_uses_expr is False
        assert actions[0].indicator_tag == ""
        assert actions[0].preset is None

    def test_pulse_rising_edge(self, motion: SFCContent) -> None:
        action = motion.steps[0].actions[0]
        assert action.qualifier == "PulseRisingEdge"
        assert action.body == ["gear_ratio :=", "gear_ratio - .5;"]
        assert action.body_text == "gear_ratio :=\ngear_ratio - .5;"

    def test_comment_lines(self, motion: SFCContent) -> None:
        actions = motion.steps[2].actions
        assert actions[0].body == [
            "// Disabled b/c axis is virtual",
            "//MSO(axis1, axis1_MSO);",
        ]
        assert actions[2].body == ["gear_ratio := 0;"]

    def test_pulse_falling_edge(self, recipe: SFCContent) -> None:
        action = recipe.element(15)
        assert isinstance(action, SFCAction)
        assert action.qualifier == "PulseFallingEdge"
        assert action.body == ["LoopCount := LoopCount + 1;"]
        assert action.body_text == "LoopCount := LoopCount + 1;"

    def test_element_finds_action(self, motion: SFCContent) -> None:
        action = motion.element(7)
        assert isinstance(action, SFCAction)
        assert action.operand == "Action_009"


class TestTransitions:
    def test_transitions(self, motion: SFCContent) -> None:
        trans = motion.transitions
        assert len(trans) == 9
        first = trans[0]
        assert first.id_ == 17
        assert first.operand == "Tran_000"
        assert (first.x, first.y) == (240, 480)
        assert first.hide_desc is False
        assert (first.desc_x, first.desc_y, first.desc_width) == (275, 465, 0)
        assert first.force is None
        assert repr(first) == "SFCTransition('Tran_000', id=17)"

    def test_conditions(self, motion: SFCContent) -> None:
        by_op = {t.operand: t for t in motion.transitions}
        assert by_op["Tran_000"].condition == [
            "axis1.ServoActionStatus & axis0.ServoActionStatus"
        ]
        assert by_op["Tran_002"].condition_text == "NOT input_0;"
        assert by_op["Tran_012"].condition == ["1=1"]

    def test_hide_desc(self, motion: SFCContent) -> None:
        by_op = {t.operand: t for t in motion.transitions}
        assert by_op["Tran_003"].hide_desc is True

    def test_condition_absent(self) -> None:
        sfc = _inline('<SFCContent><Transition ID="1" X="0" Y="0"/></SFCContent>')
        assert sfc.transitions[0].condition == []
        assert sfc.transitions[0].condition_text == ""

    def test_multiline_condition(self) -> None:
        sfc = _inline(
            '<SFCContent><Transition ID="1" X="0" Y="0" Operand="T" Force="true">'
            "<Condition><STContent>"
            '<Line Number="0">a AND</Line>'
            '<Line Number="1">    b</Line>'
            '<Line Number="2"></Line>'
            "</STContent></Condition></Transition></SFCContent>"
        )
        tran = sfc.transitions[0]
        assert tran.condition == ["a AND", "    b", ""]
        assert tran.condition_text == "a AND\n    b\n"
        assert tran.force == "true"


class TestBranches:
    def test_selection(self, motion: SFCContent) -> None:
        branches = motion.branches
        assert [b.id_ for b in branches] == [26, 29, 33]
        diverge = branches[1]
        assert diverge.branch_type == "Selection"
        assert diverge.branch_flow == "Diverge"
        assert diverge.is_diverge is True
        assert diverge.is_simultaneous is False
        assert diverge.priority == "Default"
        assert [leg.id_ for leg in diverge.legs] == [30, 31, 32]
        assert diverge.y == 700
        assert diverge.x is None
        assert branches[0].is_diverge is False
        assert branches[0].priority is None
        assert repr(diverge) == (
            "SFCBranch(Selection Diverge, id=29, legs=[30, 31, 32])"
        )

    def test_simultaneous(self, recipe: SFCContent) -> None:
        branch = recipe.branches[0]
        assert branch.is_simultaneous is True
        assert branch.is_diverge is True
        assert repr(branch) == (
            "SFCBranch(Simultaneous Diverge, id=21, legs=[22, 23, 24])"
        )
        assert len(recipe.branches) == 5
        assert recipe.branches[1].branch_flow == "Converge"

    def test_leg(self, motion: SFCContent) -> None:
        leg = motion.element(31)
        assert isinstance(leg, SFCLeg)
        assert leg.id_ == 31
        assert leg.force is None
        assert leg.branch.id_ == 29
        assert repr(leg) == "SFCLeg(id=31)"


class TestLinks:
    def test_links(self, motion: SFCContent, recipe: SFCContent) -> None:
        assert len(motion.links) == 21
        assert len(recipe.links) == 21
        first = motion.links[0]
        assert isinstance(first, SFCLink)
        assert (first.from_id, first.to_id, first.show) == (0, 24, True)
        assert repr(first) == "SFCLink(0 -> 24)"
        assert motion.links[9].show is False  # 19 -> 4

    def test_successors(self, motion: SFCContent) -> None:
        assert [e.id_ for e in motion.successors(4)] == [17]
        assert [e.id_ for e in motion.successors(19)] == [4]
        assert motion.successors(36) == []

    def test_through_branch(self, motion: SFCContent) -> None:
        # step 12 -> diverge branch 29; legs 30/31/32 -> transitions.
        (branch,) = motion.successors(12)
        assert isinstance(branch, SFCBranch)
        assert branch.id_ == 29
        leg_targets = [
            [e.id_ for e in motion.successors(leg.id_)] for leg in branch.legs
        ]
        assert leg_targets == [[21], [22], [25]]
        # converge branch 26 -> step 12; transitions 17/18 -> legs 27/28.
        (before,) = motion.predecessors(12)
        assert isinstance(before, SFCBranch)
        assert before.id_ == 26
        legs = motion.predecessors(27)
        assert len(legs) == 1
        assert legs[0].id_ == 17

    def test_leg_resolution(self, motion: SFCContent) -> None:
        (leg,) = motion.successors(17)
        assert isinstance(leg, SFCLeg)
        assert leg.branch.id_ == 26

    def test_simultaneous(self, recipe: SFCContent) -> None:
        (branch,) = recipe.successors(16)
        assert isinstance(branch, SFCBranch)
        assert [[e.id_ for e in recipe.successors(leg.id_)] for leg in branch.legs] == [
            [10],
            [4],
            [8],
        ]
        assert [e.id_ for e in recipe.predecessors(17)] == [25]

    def test_unknown_endpoint_raises(self) -> None:
        sfc = _inline(
            '<SFCContent><Step ID="1" X="0" Y="0"/>'
            '<DirectedLink FromID="1" ToID="99" Show="true"/></SFCContent>'
        )
        with pytest.raises(KeyError):
            sfc.successors(1)


class TestElements:
    def test_document_order(self, motion: SFCContent) -> None:
        elements = motion.elements
        assert len(elements) == 23
        kinds = [e.kind for e in elements]
        assert kinds[:7] == ["Step"] * 7
        assert kinds[7:16] == ["Transition"] * 9
        assert kinds[16:19] == ["Branch"] * 3
        assert kinds[19:] == ["TextBox"] * 4
        assert isinstance(elements[0], SFCStep)
        assert isinstance(elements[7], SFCTransition)
        assert isinstance(elements[16], SFCBranch)
        assert isinstance(elements[19], TextBox)

    def test_element_lookup(self, motion: SFCContent) -> None:
        assert isinstance(motion.element(4), SFCStep)
        assert isinstance(motion.element(36), TextBox)
        with pytest.raises(KeyError):
            motion.element(9999)


class TestTextBoxes:
    def test_text_boxes(self, motion: SFCContent) -> None:
        boxes = motion.text_boxes
        assert [b.id_ for b in boxes] == [36, 37, 38, 39]
        assert boxes[1].text == (
            "Step Shutdown turns of both servos and jumps to the ladderfile.\n"
            "The Transition waits for the timer in the ladderfile to time out then\n"
            "directs program flow to loop back and turn the servo on and restart \n"
            "the sequence."
        )
        assert boxes[3].text.startswith("Monitors the status of inputs 1, 2 and 0")
        assert (boxes[1].x, boxes[1].y, boxes[1].width) == (500, 1460, 0)

    def test_attachment(self, recipe: SFCContent, motion: SFCContent) -> None:
        assert motion.attachments == []
        (att,) = recipe.attachments
        assert isinstance(att, Attachment)
        assert (att.from_id, att.to_id) == (37, 16)
        assert isinstance(recipe.element(att.from_id), TextBox)
        assert isinstance(recipe.element(att.to_id), SFCTransition)


class TestStBlocks:
    def test_order_and_roles(self, motion: SFCContent) -> None:
        blocks = motion.st_blocks()
        assert len(blocks) == 19
        assert all(isinstance(b, SFCStBlock) for b in blocks)
        roles = [b.role for b in blocks]
        assert roles == ["Body"] * 10 + ["Condition"] * 9
        assert [b.owner.id_ for b in blocks[:10]] == [1, 3, 5, 6, 7, 9, 10, 11, 14, 16]
        assert [b.owner.id_ for b in blocks[10:]] == [
            17,
            18,
            19,
            20,
            21,
            22,
            23,
            24,
            25,
        ]
        assert isinstance(blocks[0].owner, SFCAction)
        assert isinstance(blocks[10].owner, SFCTransition)

    def test_block_text(self, motion: SFCContent) -> None:
        block = motion.st_blocks()[0]
        assert block.lines == ["gear_ratio :=", "gear_ratio - .5;"]
        assert block.text == "gear_ratio :=\ngear_ratio - .5;"

    def test_recipe_blocks(self, recipe: SFCContent) -> None:
        blocks = recipe.st_blocks()
        assert [b.role for b in blocks].count("Condition") == 5
        assert [b.role for b in blocks].count("Body") == 8


class TestOperands:
    def test_motion(self, motion: SFCContent) -> None:
        assert motion.operands() == [
            "Increment_ratio_dwn",
            "Action_006",
            "Increment_ratio_up",
            "Action_003",
            "ServosOn",
            "Action_000",
            "Action_008",
            "Action_009",
            "Shutdown",
            "Action_010",
            "Action_011",
            "Action_004",
            "Step_to_Next",
            "Turn_on_gearing",
            "Action_007",
            "jog_axis",
            "Action_002",
            "Tran_000",
            "Tran_002",
            "Tran_003",
            "Tran_007",
            "Tran_010",
            "Tran_011",
            "Tran_012",
            "Tran_013",
            "Tran_017",
        ]

    def test_recipe(self, recipe: SFCContent) -> None:
        ops = recipe.operands()
        assert ops[:4] == ["Reset_All", "Action_000", "Step_Add_Cream", "Action_005"]
        assert ops[-5:] == ["Tran_000", "Tran_001", "Tran_002", "Tran_003", "Tran_004"]
        assert len(ops) == 21

    def test_dedup_and_empty(self) -> None:
        sfc = _inline(
            "<SFCContent>"
            '<Step ID="1" X="0" Y="0" Operand="S"><Action ID="2" Operand="S"/>'
            '<Action ID="3" Operand=""/></Step>'
            '<Transition ID="4" X="0" Y="0" Operand="S"/>'
            "</SFCContent>"
        )
        assert sfc.operands() == ["S"]


class TestXsdOnly:
    def test_stop(self) -> None:
        sfc = _inline(
            '<SFCContent><Stop ID="9" X="10" Y="20" Operand="Stop_000" '
            'HideDesc="true" DescX="1" DescY="2" DescWidth="3"/></SFCContent>'
        )
        (stop,) = sfc.stops
        assert isinstance(stop, SFCStop)
        assert (stop.id_, stop.x, stop.y) == (9, 10, 20)
        assert stop.operand == "Stop_000"
        assert stop.hide_desc is True
        assert (stop.desc_x, stop.desc_y, stop.desc_width) == (1, 2, 3)
        assert repr(stop) == "SFCStop('Stop_000', id=9)"
        assert isinstance(sfc.elements[0], SFCStop)
        assert sfc.operands() == ["Stop_000"]

    def test_sbr_ret(self) -> None:
        sfc = _inline(
            '<SFCContent><SbrRet ID="5" X="1" Y="2" In="a" Ret="b"/></SFCContent>'
        )
        (ret,) = sfc.sbr_rets
        assert isinstance(ret, SFCSbrRet)
        assert (ret.id_, ret.in_, ret.ret) == (5, "a", "b")
        assert isinstance(sfc.element(5), SFCSbrRet)

    def test_step_expressions(self) -> None:
        sfc = _inline(
            '<SFCContent><Step ID="1" X="0" Y="0" Operand="S" PresetUsesExpr="true">'
            '<Preset><STContent><Line Number="0">T#5s</Line></STContent></Preset>'
            "<LimitHigh><STContent>"
            '<Line Number="0">  hi +</Line><Line Number="1">  1</Line>'
            "</STContent></LimitHigh>"
            '<LimitLow><STContent><Line Number="0">lo</Line></STContent></LimitLow>'
            '<Action ID="2" Operand="A" Qualifier="Stored" IndicatorTag="Ind">'
            '<Preset><STContent><Line Number="0">T#1s</Line></STContent></Preset>'
            '<Body><STContent><Line Number="0">x := 1;</Line></STContent></Body>'
            "</Action></Step></SFCContent>"
        )
        (step,) = sfc.steps
        assert step.preset_uses_expr is True
        assert step.preset == ["T#5s"]
        assert step.limit_high == ["  hi +", "  1"]
        assert step.limit_low == ["lo"]
        (action,) = step.actions
        assert action.preset == ["T#1s"]
        assert action.body == ["x := 1;"]
        assert action.indicator_tag == "Ind"
        blocks = sfc.st_blocks()
        assert [(b.role, b.owner.id_) for b in blocks] == [
            ("Preset", 1),
            ("LimitHigh", 1),
            ("LimitLow", 1),
            ("Preset", 2),
            ("Body", 2),
        ]
        assert blocks[1].text == "  hi +\n  1"

    def test_cdata_line_after_load(self) -> None:
        # Lines whose payload sits in a CDataContent child are read the same way.
        sfc = _inline(
            '<SFCContent><Transition ID="1" X="0" Y="0"><Condition><STContent>'
            '<Line Number="0"><CDataContent>\n  a := 1;</CDataContent></Line>'
            "</STContent></Condition></Transition></SFCContent>"
        )
        assert sfc.transitions[0].condition == ["  a := 1;"]

    def test_branch_priority_and_leg_force(self) -> None:
        sfc = _inline(
            '<SFCContent><Branch ID="1" Y="0" BranchType="Selection" '
            'BranchFlow="Diverge" Priority="Default"><Leg ID="2" Force="true"/>'
            "</Branch></SFCContent>"
        )
        (branch,) = sfc.branches
        assert branch.priority == "Default"
        assert branch.legs[0].force == "true"

    def test_unknown_element_fallback(self) -> None:
        sfc = _inline(
            '<SFCContent><Mystery ID="7" X="1" Y="2"/>'
            '<Step ID="1" X="0" Y="0"/></SFCContent>'
        )
        elements = sfc.elements
        assert [type(e) for e in elements] == [DiagramElement, SFCStep]
        assert elements[0].kind == "Mystery"
        assert sfc.element(7).id_ == 7


def test_routine_sfc_property() -> None:
    """Routine.sfc wraps SFCContent and is None for other languages."""
    project = py_l5x.load(str(FIXTURE))
    routines = project.programs["SFC_GearChange"].routines
    sfc = routines["SimpleMotion"].sfc
    assert isinstance(sfc, py_l5x.SFCContent)
    assert [s.operand for s in sfc.initial_steps] == ["ServosOn"]
    assert routines["LadderFile"].sfc is None
    assert routines["SimpleMotion"].fbd is None
