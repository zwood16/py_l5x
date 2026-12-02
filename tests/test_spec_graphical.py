"""Tests for FBD/SFC routine specs (``RoutineSpec.content``)."""

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from py_l5x import AOISpec, ParameterSpec, ProgramSpec, RoutineSpec, build_aoi, load
from py_l5x import build_program as _build_program
from py_l5x.parsers.utils import replace_cdata_sections
from py_l5x.writer import element_to_string

FIXTURES = Path(__file__).parent / "fixtures"

FBD = '<FBDContent SheetSize="A">\n<Sheet Number="1"/>\n</FBDContent>'
SFC = '<SFCContent SheetSize="A">\n<Sheet Number="1"/>\n</SFCContent>'


@pytest.fixture(scope="module")
def project():
    """The example project."""
    return load(str(FIXTURES / "example.L5X"))


def _program(*routines: RoutineSpec) -> ProgramSpec:
    """Make a program spec holding *routines*.

    Args:
        *routines: The routines.

    Returns:
        The spec.
    """
    return ProgramSpec("p", routines=list(routines))


class TestElementToString:
    """writer.element_to_string."""

    def test_restores_cdata_and_short_empty_tags(self) -> None:
        """CDATA comes back and empty elements use ``/>``."""
        text = '<A x="1">\n<B/>\n<C><![CDATA[a < b]]></C>\n</A>'
        element = ET.fromstring(replace_cdata_sections(text))
        assert element_to_string(element) == text

    def test_tail_and_declaration_excluded(self) -> None:
        """No tail, no XML declaration, no trailing newline."""
        element = ET.fromstring("<A><B/></A>")
        element.tail = "\n"
        assert element_to_string(element) == "<A><B/></A>"

    def test_newline_option(self) -> None:
        """Newlines are normalized to the requested ending."""
        element = ET.fromstring("<A>\n<B/>\n</A>")
        assert element_to_string(element, newline="\r\n") == "<A>\r\n<B/>\r\n</A>"


class TestValidation:
    """Content rules of the builders."""

    def test_valid(self, project) -> None:
        """FBD and SFC content builds in a program."""
        spec = _program(
            RoutineSpec("f", "FBD", content=FBD), RoutineSpec("s", "SFC", content=SFC)
        )
        built = _build_program(spec, project._type_registry)
        routines = {r.get("Name"): r for r in built.findall("Routines/Routine")}
        assert routines["f"].find("FBDContent") is not None
        assert routines["s"].find("SFCContent") is not None

    @pytest.mark.parametrize(
        ("routine", "message"),
        [
            (RoutineSpec("r", "FBD"), "needs content"),
            (RoutineSpec("r", "SFC", content="  "), "needs content"),
            (RoutineSpec("r", "FBD", content="<FBDContent>"), "well-formed"),
            (RoutineSpec("r", "FBD", content=SFC), "root must be <FBDContent>"),
            (RoutineSpec("r", "SFC", content=FBD), "root must be <SFCContent>"),
            (RoutineSpec("r", "RLL", content=FBD), "cannot have content"),
            (RoutineSpec("r", "ST", content=FBD), "cannot have content"),
            (RoutineSpec("r", "FBD", content=FBD, lines=["x"]), "cannot have ST"),
        ],
    )
    def test_program_errors(self, project, routine, message) -> None:
        """Bad content raises ValueError."""
        with pytest.raises(ValueError, match=message):
            _build_program(_program(routine), project._type_registry)

    def test_sfc_not_allowed_in_aoi(self) -> None:
        """AOIs refuse SFC routines, with an explanation."""
        spec = AOISpec(
            "A",
            [ParameterSpec("x", "BOOL")],
            routines=[RoutineSpec("Logic", "SFC", content=SFC)],
        )
        with pytest.raises(ValueError, match="does not allow SFC"):
            build_aoi(spec)

    def test_fbd_allowed_in_aoi(self) -> None:
        """AOIs accept FBD routines."""
        spec = AOISpec(
            "A",
            [ParameterSpec("x", "BOOL")],
            routines=[RoutineSpec("Logic", "FBD", content=FBD)],
        )
        assert build_aoi(spec).find("Routines/Routine/FBDContent") is not None


class TestRoundTripAndTemplating:
    """JSON and substitute() on specs with graphical routines."""

    def test_json_round_trip(self, project) -> None:
        """A program spec with an SFC routine survives to_dict/from_dict."""
        spec = project.programs["SFC_GearChange"].to_spec()
        assert any(r.type_ == "SFC" and r.content for r in spec.routines)
        data = json.loads(json.dumps(spec.to_dict()))
        assert ProgramSpec.from_dict(data) == spec

    def test_substitute_renames_operand_in_fbd_content(self, project) -> None:
        """substitute() reaches inside the diagram; the rebuild has the new name."""
        spec = project.programs["TankLevel"].to_spec()
        renamed = spec.substitute({"PIDE_01": "PIDE_77"})
        built = _build_program(renamed, project._type_registry)
        operands = [b.get("Operand") for b in built.iter("Block")]
        assert operands == ["PIDE_77"]
        assert "PIDE_01" not in element_to_string(built)


def test_parse_graphical_content_public() -> None:
    """The public parser orders children and leaves in-order content alone."""
    from py_l5x import parse_graphical_content

    bad = (
        '<FBDContent>\n<Sheet Number="1">\n<Block ID="1"/>\n<ORef ID="2"/>\n'
        "</Sheet>\n</FBDContent>"
    )
    ordered = parse_graphical_content("FBD", bad)
    assert [c.tag for c in ordered.find("Sheet")] == ["ORef", "Block"]
    assert element_to_string(parse_graphical_content("FBD", FBD)) == FBD
    with pytest.raises(ValueError, match="root must be"):
        parse_graphical_content("SFC", FBD)
