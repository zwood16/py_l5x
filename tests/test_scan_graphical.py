"""FBD and SFC content in the export closure and the AOI call-site scanners."""

from __future__ import annotations

from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

import py_l5x
from py_l5x.build.export import export_component
from py_l5x.parsers.utils import CDATA_TAG

FIXTURE = Path(__file__).parent / "fixtures" / "example.L5X"


@pytest.fixture
def project() -> py_l5x.Project:
    return py_l5x.load(FIXTURE)


def _context(exported: py_l5x.Project) -> tuple[list[str], list[str]]:
    controller = exported.root.find("Controller")
    assert controller is not None
    tags = [t.get("Name", "") for t in controller.findall("Tags/Tag")]
    aois = [
        a.get("Name", "")
        for a in controller.findall(
            "AddOnInstructionDefinitions/AddOnInstructionDefinition"
        )
    ]
    return tags, aois


class TestExportClosure:
    def test_fbd_iref_pulls_controller_tag(self, project: py_l5x.Project) -> None:
        tags, aois = _context(
            export_component(project.programs["ProcessSimulation"], project)
        )
        assert tags == ["FlowIntoTank"]
        assert aois == []

    def test_fbd_aoi_blocks_pull_aois(self, project: py_l5x.Project) -> None:
        tags, aois = _context(export_component(project.programs["TankLevel"], project))
        assert aois == ["LoopSimulation", "TankLevelSimulation"]
        assert tags == []

    SFC_GEAR_TAGS = [
        "axis0",
        "axis0_axis1_MAG",
        "axis1",
        "axis1_MAJ",
        "gear_ratio",
        "Increment_ratio_up",
        "input_0",
        "input_1",
        "input_2",
        "Move_Speed",
        "output",
        "timer",
    ]

    def test_sfc_gear_change(self, project: py_l5x.Project) -> None:
        tags, aois = _context(
            export_component(project.programs["SFC_GearChange"], project)
        )
        assert tags == self.SFC_GEAR_TAGS
        assert aois == []

    def test_sfc_gear_change_spec(self, project: py_l5x.Project) -> None:
        spec = project.programs["SFC_GearChange"].to_spec()
        tags, aois = _context(export_component(spec, project))
        assert tags == self.SFC_GEAR_TAGS
        assert aois == []

    RECIPE_TAGS = [
        "Add_Cream_M2",
        "Add_Egg_M2",
        "Add_Milk_M2",
        "Add_Sugar_M2",
        "Agitate_M2",
        "Heat_M2",
        "LoopCount",
    ]

    def test_sfc_recipe_ops(self, project: py_l5x.Project) -> None:
        tags, _ = _context(export_component(project.programs["Recipe_Ops"], project))
        assert tags == self.RECIPE_TAGS

    def test_sfc_recipe_ops_spec(self, project: py_l5x.Project) -> None:
        spec = project.programs["Recipe_Ops"].to_spec()
        tags, _ = _context(export_component(spec, project))
        assert tags == self.RECIPE_TAGS


class TestFbdCallSites:
    def test_call_site(self, project: py_l5x.Project) -> None:
        (site,) = project.aois.call_sites("LoopSimulation")
        assert site.container_kind == "program"
        assert site.container == "TankLevel"
        assert site.routine == "MainRoutine"
        assert site.language == "FBD"
        assert site.number == 1
        assert site.text.startswith("LoopSimulation(")
        assert site.describe() == "program TankLevel routine MainRoutine sheet 1"

    def test_case_insensitive(self, project: py_l5x.Project) -> None:
        assert len(project.aois.call_sites("loopsimulation")) == 1

    def test_users(self, project: py_l5x.Project) -> None:
        users = project.aois.users("TankLevelSimulation")
        assert any("program TankLevel routine MainRoutine sheet 1" in u for u in users)

    def test_rename_updates_block(self, project: py_l5x.Project) -> None:
        project.aois.rename("LoopSimulation", "LoopSim")
        names = [
            el.get("Name")
            for el in project.root.iter("AddOnInstruction")
            if el.get("Name", "").startswith("LoopSim")
        ]
        assert names == ["LoopSim"]
        assert project.aois.call_sites("LoopSimulation") == []
        (site,) = project.aois.call_sites("LoopSim")
        assert site.language == "FBD"


def _add_action_line(project: py_l5x.Project, text: str) -> None:
    """Append an ST line to the first SimpleMotion action body."""
    routine = project.programs["SFC_GearChange"].routines["SimpleMotion"]._element
    stcontent = routine.find("SFCContent/Step/Action/Body/STContent")
    assert stcontent is not None
    line = ET.SubElement(stcontent, "Line", Number=str(len(stcontent)))
    ET.SubElement(line, CDATA_TAG).text = text


class TestSfcCallSites:
    def test_call_site(self, project: py_l5x.Project) -> None:
        _add_action_line(project, "LoopSimulation(inst, 1);")
        (site,) = [
            s for s in project.aois.call_sites("LoopSimulation") if s.language == "SFC"
        ]
        assert site.language == "SFC"
        assert site.container == "SFC_GearChange"
        assert site.routine == "SimpleMotion"
        assert site.number == 1  # the ID of the owning action
        assert site.text == "LoopSimulation(inst, 1);"
        assert site.describe() == (
            "program SFC_GearChange routine SimpleMotion element 1"
        )

    def test_comment_is_not_a_call(self, project: py_l5x.Project) -> None:
        _add_action_line(project, "// LoopSimulation(inst, 1);")
        assert len(project.aois.call_sites("LoopSimulation")) == 1

    def test_users(self, project: py_l5x.Project) -> None:
        _add_action_line(project, "LoopSimulation(inst, 1);")
        users = project.aois.users("LoopSimulation")
        assert any(
            "program SFC_GearChange routine SimpleMotion element 1" in u for u in users
        )

    def test_rename_rewrites_lines(self, project: py_l5x.Project) -> None:
        _add_action_line(project, "x := 1; LoopSimulation(inst, 1);")
        project.aois.rename("LoopSimulation", "LoopSim")
        sites = project.aois.call_sites("LoopSim")
        assert sorted(s.language for s in sites) == ["FBD", "SFC"]
        (sfc,) = [s for s in sites if s.language == "SFC"]
        assert sfc.text == "x := 1; LoopSim(inst, 1);"
        assert project.aois.call_sites("LoopSimulation") == []
