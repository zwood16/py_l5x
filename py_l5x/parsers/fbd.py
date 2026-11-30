"""Function Block Diagram routine content (``<FBDContent>``).

An FBD routine (``Type="FBD"``) holds one ``<FBDContent>`` with one or more
``<Sheet>`` children. Each sheet carries drawn elements (input/output
references, sheet connectors, instruction blocks, add-on instruction blocks and
so on), the wires between them, and optional text boxes with attachments.

Design notes:

- Every drawn element has an ``ID`` that is unique within the *routine*, across
  all sheets. Wires refer to those IDs (``FromID`` / ``ToID``) and name the
  pins through ``FromParam`` / ``ToParam``; the parameter is absent when that
  end is a reference or connector rather than a block pin.
- A wire never crosses sheets. Sheet connectors pair up by ``Name`` instead: an
  ``OCon`` on one sheet feeds the ``ICon`` of the same name on another.
- ``FeedbackWire`` is a wire that carries the previous scan's value (it closes a
  loop); it has the same attributes as ``Wire``.
- Blocks name their backing tag in ``Operand``. A numeric literal can appear
  where an input reference would take a tag (``Operand="20"``);
  :meth:`FBDContent.operands` leaves those out.
- The wrappers are read-only views over the XML like the rest of the parser:
  declared fields read and write attributes, but there are no structural edits.
- Unknown sheet children that carry an ``ID`` are returned as plain
  :class:`~py_l5x.parsers.diagram.DiagramElement`; unknown attributes remain
  available through ``extra_attributes``.

Verification status: ``IRef``, ``ORef``, ``ICon``, ``OCon``, ``Block`` (with
``Array``), ``AddOnInstruction``, ``Wire``, ``FeedbackWire``, ``TextBox`` and
``Attachment`` are checked against real exports. ``Function``, ``GSV``,
``SSV``, ``JSR``, ``SBR``, ``RET`` and ``InOutParameter`` come only from the
Rockwell XSD. In particular the ``In`` / ``Ret`` parameter lists of
``JSR`` / ``SBR`` / ``RET`` are assumed to be space-separated like
``VisiblePins``; that has not been verified.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from xml.etree import ElementTree as ET

from py_l5x.parsers.base import BaseElement, CDataField, bool_attr, int_attr, str_attr
from py_l5x.parsers.diagram import Attachment, DiagramElement, TextBox

#: Logix numeric literals: optionally signed decimal/float/exponent, or a
#: radix-prefixed integer (``16#FF``, ``2#1010``, ``8#17``, ``_`` separators).
_NUMERIC_RE = re.compile(
    r"""^[+-]?(?:
        (?:16\#[0-9A-Fa-f_]+|8\#[0-7_]+|2\#[01_]+)
        |
        (?:\d[\d_]*\.?\d*|\.\d+)(?:[eE][+-]?\d+)?
    )$""",
    re.VERBOSE,
)


def _is_numeric_literal(text: str) -> bool:
    """Return whether *text* is a Logix numeric literal rather than a tag.

    Args:
        text: An operand string.

    Returns:
        True for decimal, float, exponent and radix-prefixed literals.
    """
    return _NUMERIC_RE.match(text.strip()) is not None


def _split_list(text: str) -> list[str]:
    """Split a space-separated attribute value into its items.

    Args:
        text: The raw attribute value.

    Returns:
        The non-empty items.
    """
    return text.split()


class FBDInputRef(DiagramElement):
    """An input reference (``<IRef>``): a tag or literal feeding a wire.

    Args:
        element: The ``<IRef>`` element to wrap.
    """

    operand = str_attr("Operand", doc="Tag name or numeric literal.")
    hide_desc = bool_attr("HideDesc", doc="Whether the tag description is hidden.")

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``FBDInputRef('FlowIntoTank', id=0)``.
        """
        return f"{type(self).__name__}({self.operand!r}, id={self.id_})"


class FBDOutputRef(DiagramElement):
    """An output reference (``<ORef>``): a tag written by a wire.

    Args:
        element: The ``<ORef>`` element to wrap.
    """

    operand = str_attr("Operand", doc="Tag name written by the wire.")
    hide_desc = bool_attr("HideDesc", doc="Whether the tag description is hidden.")

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``FBDOutputRef('TankLevel', id=11)``.
        """
        return f"{type(self).__name__}({self.operand!r}, id={self.id_})"


class FBDInputConnector(DiagramElement):
    """An input sheet connector (``<ICon>``), paired with an ``OCon`` by name.

    Args:
        element: The ``<ICon>`` element to wrap.
    """

    name = str_attr("Name", doc="Connector name; pairs with the OCon of that name.")

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``FBDInputConnector('TankLevel', id=10)``.
        """
        return f"{type(self).__name__}({self.name!r}, id={self.id_})"


class FBDOutputConnector(DiagramElement):
    """An output sheet connector (``<OCon>``), paired with an ``ICon`` by name.

    Args:
        element: The ``<OCon>`` element to wrap.
    """

    name = str_attr("Name", doc="Connector name; pairs with the ICon of that name.")

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``FBDOutputConnector('TankLevel', id=1)``.
        """
        return f"{type(self).__name__}({self.name!r}, id={self.id_})"


class FBDBlock(DiagramElement):
    """An instruction block (``<Block>``) such as ``PIDE`` or ``ADD``.

    Args:
        element: The ``<Block>`` element to wrap.
    """

    type_ = str_attr("Type", doc="Instruction mnemonic, e.g. ``PIDE``.")
    operand = str_attr("Operand", doc="Backing tag of the instruction.")
    visible_pins_text = str_attr(
        "VisiblePins", doc="Space-separated names of the pins shown on the block."
    )
    hide_desc = bool_attr("HideDesc", doc="Whether the tag description is hidden.")
    autotune_tag = str_attr("AutotuneTag", doc="Autotune tag, when the block has one.")

    @property
    def visible_pins(self) -> list[str]:
        """Names of the pins shown on the block.

        Returns:
            The pin names in the order stored.
        """
        return _split_list(self.visible_pins_text)

    @property
    def arrays(self) -> dict[str, str]:
        """Array operands of the block (``<Array>`` children).

        Returns:
            A dict of array parameter name to the tag operand backing it.
        """
        return {
            a.get("Name", ""): a.get("Operand", "")
            for a in self._element.findall("Array")
        }

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``FBDBlock('PIDE', operand='LevelController', id=7)``.
        """
        return (
            f"{type(self).__name__}({self.type_!r}, "
            f"operand={self.operand!r}, id={self.id_})"
        )


class FBDFunction(DiagramElement):
    """A function block with no operand tag (``<Function>``). XSD-only.

    Args:
        element: The ``<Function>`` element to wrap.
    """

    type_ = str_attr("Type", doc="Function mnemonic.")

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``FBDFunction('SIZE', id=3)``.
        """
        return f"{type(self).__name__}({self.type_!r}, id={self.id_})"


class FBDAddOnInstruction(DiagramElement):
    """An add-on instruction block (``<AddOnInstruction>``).

    Args:
        element: The ``<AddOnInstruction>`` element to wrap.
    """

    name = str_attr("Name", doc="Name of the add-on instruction.")
    operand = str_attr("Operand", doc="Backing tag (instance) of the instruction.")
    visible_pins_text = str_attr(
        "VisiblePins", doc="Space-separated names of the pins shown on the block."
    )

    @property
    def visible_pins(self) -> list[str]:
        """Names of the pins shown on the block.

        Returns:
            The pin names in the order stored.
        """
        return _split_list(self.visible_pins_text)

    @property
    def inout_parameters(self) -> dict[str, str]:
        """InOut parameter arguments (``<InOutParameter>`` children). XSD-only.

        Returns:
            A dict of InOut parameter name to the tag passed as its argument.
        """
        return {
            p.get("Name", ""): p.get("Argument", "")
            for p in self._element.findall("InOutParameter")
        }

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``FBDAddOnInstruction('Foo', operand='Foo_01', id=1)``.
        """
        return (
            f"{type(self).__name__}({self.name!r}, "
            f"operand={self.operand!r}, id={self.id_})"
        )


class FBDGSV(DiagramElement):
    """A Get System Value block (``<GSV>``). XSD-only.

    Args:
        element: The ``<GSV>`` element to wrap.
    """

    object_ = str_attr("Object", doc="The system object class.")


class FBDSSV(DiagramElement):
    """A Set System Value block (``<SSV>``). XSD-only.

    Args:
        element: The ``<SSV>`` element to wrap.
    """

    object_ = str_attr("Object", doc="The system object class.")


class FBDJSR(DiagramElement):
    """A Jump to Subroutine block (``<JSR>``). XSD-only.

    The ``In`` / ``Ret`` lists are assumed space-separated (not verified).

    Args:
        element: The ``<JSR>`` element to wrap.
    """

    routine = str_attr("Routine", doc="Name of the routine called.")
    in_text = str_attr("In", doc="Input parameters, as stored.")
    ret_text = str_attr("Ret", doc="Return parameters, as stored.")

    @property
    def inputs(self) -> list[str]:
        """Input parameters passed to the routine.

        Returns:
            The items of ``In``.
        """
        return _split_list(self.in_text)

    @property
    def returns(self) -> list[str]:
        """Return parameters received from the routine.

        Returns:
            The items of ``Ret``.
        """
        return _split_list(self.ret_text)


class FBDSBR(DiagramElement):
    """A Subroutine entry block (``<SBR>``). XSD-only.

    Args:
        element: The ``<SBR>`` element to wrap.
    """

    ret_text = str_attr("Ret", doc="Return parameters, as stored.")

    @property
    def returns(self) -> list[str]:
        """Return parameters of the subroutine.

        Returns:
            The items of ``Ret``.
        """
        return _split_list(self.ret_text)


class FBDRET(DiagramElement):
    """A Return block (``<RET>``). XSD-only.

    Args:
        element: The ``<RET>`` element to wrap.
    """

    in_text = str_attr("In", doc="Input parameters, as stored.")

    @property
    def inputs(self) -> list[str]:
        """Parameters returned to the caller.

        Returns:
            The items of ``In``.
        """
        return _split_list(self.in_text)


class FBDWire(BaseElement):
    """A wire (``<Wire>``) or feedback wire (``<FeedbackWire>``) between IDs.

    Args:
        element: The ``<Wire>`` or ``<FeedbackWire>`` element to wrap.
    """

    from_id = int_attr("FromID", doc="ID of the source element.")
    from_param = str_attr(
        "FromParam", default=None, doc="Source pin; absent for a ref or connector."
    )
    to_id = int_attr("ToID", doc="ID of the destination element.")
    to_param = str_attr(
        "ToParam", default=None, doc="Destination pin; absent for a ref or connector."
    )
    use = str_attr(
        "Use", doc='Export role; "Target" for the target of a component export.'
    )

    @property
    def feedback(self) -> bool:
        """Whether this is a ``<FeedbackWire>``.

        Returns:
            True for a feedback wire.
        """
        return self._element.tag == "FeedbackWire"

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``Wire(2.Dest -> 4.In)``.
        """
        src = f"{self.from_id}" + (f".{self.from_param}" if self.from_param else "")
        dst = f"{self.to_id}" + (f".{self.to_param}" if self.to_param else "")
        return f"{self._element.tag}({src} -> {dst})"


#: Sheet child tag -> wrapper class for drawn elements.
_ELEMENT_CLASSES: dict[str, Callable[[ET.Element], DiagramElement]] = {
    "IRef": FBDInputRef,
    "ORef": FBDOutputRef,
    "ICon": FBDInputConnector,
    "OCon": FBDOutputConnector,
    "Block": FBDBlock,
    "Function": FBDFunction,
    "AddOnInstruction": FBDAddOnInstruction,
    "GSV": FBDGSV,
    "SSV": FBDSSV,
    "JSR": FBDJSR,
    "SBR": FBDSBR,
    "RET": FBDRET,
    "TextBox": TextBox,
}

#: Sheet child tags that are never drawn elements, even if they had an ID.
_NON_ELEMENT_TAGS = frozenset(
    {
        "CustomProperties",
        "Description",
        "LanguageElements",
        "Wire",
        "FeedbackWire",
        "Attachment",
    }
)


class FBDSheet(BaseElement):
    """One sheet (``<Sheet>``) of an FBD routine.

    Args:
        element: The ``<Sheet>`` element to wrap.
    """

    number = int_attr("Number", doc="Sheet number (1-based).")
    description = CDataField("Description", doc="Sheet description.")
    use = str_attr(
        "Use", doc='Export role; "Target" for the target of a component export.'
    )

    @property
    def elements(self) -> list[DiagramElement]:
        """All drawn elements of the sheet, in document order.

        Children with an ``ID`` and no dedicated class come back as plain
        :class:`DiagramElement`. Wires, attachments and the description are
        not elements.

        Returns:
            The typed element wrappers.
        """
        result: list[DiagramElement] = []
        for child in self._element:
            if child.tag in _NON_ELEMENT_TAGS or child.get("ID") is None:
                continue
            result.append(_ELEMENT_CLASSES.get(child.tag, DiagramElement)(child))
        return result

    def _of[T: DiagramElement](self, cls: type[T]) -> list[T]:
        """Return the sheet's elements that are instances of *cls*.

        Args:
            cls: The wrapper class to select.

        Returns:
            The matching elements in document order.
        """
        return [e for e in self.elements if isinstance(e, cls)]

    @property
    def input_refs(self) -> list[FBDInputRef]:
        """Input references on the sheet.

        Returns:
            The ``IRef`` elements.
        """
        return self._of(FBDInputRef)

    @property
    def output_refs(self) -> list[FBDOutputRef]:
        """Output references on the sheet.

        Returns:
            The ``ORef`` elements.
        """
        return self._of(FBDOutputRef)

    @property
    def input_connectors(self) -> list[FBDInputConnector]:
        """Input sheet connectors.

        Returns:
            The ``ICon`` elements.
        """
        return self._of(FBDInputConnector)

    @property
    def output_connectors(self) -> list[FBDOutputConnector]:
        """Output sheet connectors.

        Returns:
            The ``OCon`` elements.
        """
        return self._of(FBDOutputConnector)

    @property
    def blocks(self) -> list[FBDBlock]:
        """Instruction blocks.

        Returns:
            The ``Block`` elements.
        """
        return self._of(FBDBlock)

    @property
    def functions(self) -> list[FBDFunction]:
        """Function blocks.

        Returns:
            The ``Function`` elements.
        """
        return self._of(FBDFunction)

    @property
    def aoi_blocks(self) -> list[FBDAddOnInstruction]:
        """Add-on instruction blocks.

        Returns:
            The ``AddOnInstruction`` elements.
        """
        return self._of(FBDAddOnInstruction)

    @property
    def gsvs(self) -> list[FBDGSV]:
        """Get System Value blocks.

        Returns:
            The ``GSV`` elements.
        """
        return self._of(FBDGSV)

    @property
    def ssvs(self) -> list[FBDSSV]:
        """Set System Value blocks.

        Returns:
            The ``SSV`` elements.
        """
        return self._of(FBDSSV)

    @property
    def jsrs(self) -> list[FBDJSR]:
        """Jump to Subroutine blocks.

        Returns:
            The ``JSR`` elements.
        """
        return self._of(FBDJSR)

    @property
    def sbrs(self) -> list[FBDSBR]:
        """Subroutine entry blocks.

        Returns:
            The ``SBR`` elements.
        """
        return self._of(FBDSBR)

    @property
    def rets(self) -> list[FBDRET]:
        """Return blocks.

        Returns:
            The ``RET`` elements.
        """
        return self._of(FBDRET)

    @property
    def text_boxes(self) -> list[TextBox]:
        """Text boxes on the sheet.

        Returns:
            The ``TextBox`` elements.
        """
        return self._of(TextBox)

    @property
    def wires(self) -> list[FBDWire]:
        """Wires and feedback wires, in document order.

        Returns:
            The wrappers for ``Wire`` and ``FeedbackWire`` children.
        """
        return [FBDWire(c) for c in self._element if c.tag in ("Wire", "FeedbackWire")]

    @property
    def attachments(self) -> list[Attachment]:
        """Text box attachments.

        Returns:
            The ``Attachment`` children.
        """
        return [Attachment(a) for a in self._element.findall("Attachment")]

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``FBDSheet(1)``.
        """
        return f"FBDSheet({self.number})"


class FBDContent(BaseElement):
    """The content of an FBD routine (``<FBDContent>``).

    Args:
        element: The ``<FBDContent>`` element to wrap.
    """

    sheet_size = str_attr("SheetSize", doc='Paper size, e.g. "D - 22 x 34 in".')
    sheet_orientation = str_attr("SheetOrientation", doc='"Landscape" or "Portrait".')
    use = str_attr(
        "Use", doc='Export role; "Target" for the target of a component export.'
    )

    @property
    def sheets(self) -> list[FBDSheet]:
        """The sheets, in document order.

        Returns:
            The ``FBDSheet`` wrappers.
        """
        return [FBDSheet(s) for s in self._element.findall("Sheet")]

    @property
    def elements(self) -> list[DiagramElement]:
        """All drawn elements of all sheets, in document order.

        Returns:
            The typed element wrappers.
        """
        return [e for sheet in self.sheets for e in sheet.elements]

    def element(self, id_: int) -> DiagramElement:
        """Look up a drawn element by ID (IDs are unique across sheets).

        Args:
            id_: The element ID.

        Returns:
            The element with that ID.

        Raises:
            KeyError: If no element has that ID.
        """
        for el in self.elements:
            if el.id_ == id_:
                return el
        raise KeyError(id_)

    @property
    def wires(self) -> list[FBDWire]:
        """All wires and feedback wires of all sheets.

        Returns:
            The wire wrappers in document order.
        """
        return [w for sheet in self.sheets for w in sheet.wires]

    def operands(self) -> list[str]:
        """List every tag referenced by the diagram.

        Covers IRef/ORef/Block/AddOnInstruction operands, block array operands,
        add-on InOut arguments, JSR/SBR/RET parameters and autotune tags.
        Empty strings and numeric literals are skipped.

        Returns:
            Distinct operand strings in order of first occurrence.
        """
        seen: dict[str, None] = {}

        def add(value: str) -> None:
            if value and not _is_numeric_literal(value):
                seen.setdefault(value)

        for el in self.elements:
            if isinstance(el, FBDInputRef | FBDOutputRef):
                add(el.operand)
            elif isinstance(el, FBDBlock):
                add(el.operand)
                for operand in el.arrays.values():
                    add(operand)
                add(el.autotune_tag)
            elif isinstance(el, FBDAddOnInstruction):
                add(el.operand)
                for argument in el.inout_parameters.values():
                    add(argument)
            elif isinstance(el, FBDJSR):
                for item in (*el.inputs, *el.returns):
                    add(item)
            elif isinstance(el, FBDSBR):
                for item in el.returns:
                    add(item)
            elif isinstance(el, FBDRET):
                for item in el.inputs:
                    add(item)
        return list(seen)

    def instructions(self) -> list[str]:
        """List the instructions used by the diagram.

        Returns:
            Distinct names in order of first occurrence: block and function
            types, add-on instruction names, and ``GSV``/``SSV``/``JSR``/
            ``SBR``/``RET`` for those elements.
        """
        seen: dict[str, None] = {}
        for el in self.elements:
            if isinstance(el, FBDBlock | FBDFunction):
                name = el.type_
            elif isinstance(el, FBDAddOnInstruction):
                name = el.name
            elif isinstance(el, FBDGSV | FBDSSV | FBDJSR | FBDSBR | FBDRET):
                name = el.kind
            else:
                continue
            if name:
                seen.setdefault(name)
        return list(seen)

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``FBDContent(sheets=2)``.
        """
        return f"FBDContent(sheets={len(self.sheets)})"


# ----------------------------------------------------------------------
# Text rendering (used by Routine.as_text / comments / logic)
# ----------------------------------------------------------------------


def _fbd_node_name(el: DiagramElement | None, id_: int) -> str:
    """Name an element for a wire or attachment endpoint.

    Args:
        el: The element, or ``None`` when the ID is unknown.
        id_: The ID the endpoint refers to.

    Returns:
        The operand for references, ``ICon:<Name>`` / ``OCon:<Name>`` for
        connectors, the operand (else ``<Type or Name>#<id>``) for blocks and
        add-on instructions, ``<Type>#<id>`` for functions and ``<kind>#<id>``
        for anything else.
    """
    if el is None:
        return f"#{id_}"
    if isinstance(el, FBDInputRef | FBDOutputRef):
        return el.operand
    if isinstance(el, FBDInputConnector | FBDOutputConnector):
        return f"{el.kind}:{el.name}"
    if isinstance(el, FBDBlock):
        return el.operand or f"{el.type_}#{id_}"
    if isinstance(el, FBDAddOnInstruction):
        return el.operand or f"{el.name}#{id_}"
    if isinstance(el, FBDFunction):
        return f"{el.type_}#{id_}"
    return f"{el.kind}#{id_}"


def _fbd_element_line(el: DiagramElement) -> str:
    """Render one drawn element as a single line.

    Args:
        el: The element (never a text box).

    Returns:
        A line such as ``Block 2: ADD(ADD_01)``.
    """
    head = f"{el.kind} {el.id_}: "
    if isinstance(el, FBDInputRef | FBDOutputRef):
        return head + el.operand
    if isinstance(el, FBDInputConnector | FBDOutputConnector):
        return head + el.name
    if isinstance(el, FBDBlock):
        text = f"{el.type_}({el.operand})" if el.operand else el.type_
        text += "".join(f" {k}={v}" for k, v in el.arrays.items())
        return head + text
    if isinstance(el, FBDFunction):
        return head + el.type_
    if isinstance(el, FBDAddOnInstruction):
        text = f"{el.name}({el.operand})" if el.operand else el.name
        text += "".join(f" {k}={v}" for k, v in el.inout_parameters.items())
        return head + text
    if isinstance(el, FBDJSR):
        text = f"JSR({el.routine})" if el.routine else "JSR"
        if el.in_text:
            text += f" In={el.in_text}"
        if el.ret_text:
            text += f" Ret={el.ret_text}"
        return head + text
    # GSV, SSV, SBR, RET and unknown elements: kind plus remaining attributes.
    extras = "".join(
        f" {k}={v}" for k, v in el.attributes.items() if k not in ("ID", "X", "Y")
    )
    return head + el.kind + extras


def _fbd_text_sections(
    content: FBDContent,
) -> list[tuple[FBDSheet, list[str], list[str], list[str]]]:
    """Render every sheet into its ``Elements``, ``Wires`` and ``Text`` lines.

    Lines carry no indentation, except that text box text lines are indented
    two spaces under their ``TextBox`` line.

    Args:
        content: The FBD content to render.

    Returns:
        One ``(sheet, element_lines, wire_lines, text_lines)`` tuple per sheet.
    """
    by_id = {el.id_: el for el in content.elements}

    def name(id_: int) -> str:
        return _fbd_node_name(by_id.get(id_), id_)

    result = []
    for sheet in content.sheets:
        elements = [
            _fbd_element_line(el)
            for el in sheet.elements
            if not isinstance(el, TextBox)
        ]
        wires = []
        for w in sheet.wires:
            src = name(w.from_id) + (f".{w.from_param}" if w.from_param else "")
            dst = name(w.to_id) + (f".{w.to_param}" if w.to_param else "")
            wires.append(f"{src} -> {dst}" + (" (feedback)" if w.feedback else ""))
        attachments = sheet.attachments
        text = []
        for box in sheet.text_boxes:
            targets = [name(a.to_id) for a in attachments if a.from_id == box.id_]
            attached = f" (attached to {', '.join(targets)})" if targets else ""
            text.append(f"TextBox {box.id_}{attached}:")
            lines = [line.rstrip() for line in box.text.splitlines()]
            while lines and not lines[-1]:
                lines.pop()
            text.extend(f"  {line}" if line else "" for line in lines)
        result.append((sheet, elements, wires, text))
    return result


def _fbd_as_text(content: FBDContent) -> str:
    """Render the whole FBD content as readable text.

    Args:
        content: The FBD content to render.

    Returns:
        Per sheet a ``Sheet <n>[: <description>]`` header and the non-empty
        ``Elements``, ``Wires`` and ``Text`` sections, with two-space
        indentation; sheets are separated by a blank line.
    """
    blocks = []
    for index, (sheet, elements, wires, text) in enumerate(
        _fbd_text_sections(content), 1
    ):
        description = sheet.description.splitlines()
        header = f"Sheet {sheet.number if sheet.number is not None else index}"
        lines = [header + (f": {description[0]}" if description else "")]
        lines.extend(f"  {line}" if line else "" for line in description[1:])
        for title, section in (
            ("Elements", elements),
            ("Wires", wires),
            ("Text", text),
        ):
            if section:
                lines.append(title)
                lines.extend(f"  {line}" if line else "" for line in section)
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def _fbd_logic(content: FBDContent) -> list[str]:
    """List the Elements and Wires lines of all sheets, unindented.

    Args:
        content: The FBD content to render.

    Returns:
        The element lines then the wire lines of each sheet, in order.
    """
    lines: list[str] = []
    for _sheet, elements, wires, _text in _fbd_text_sections(content):
        lines.extend(elements)
        lines.extend(wires)
    return lines


def _fbd_comments(content: FBDContent) -> list[str]:
    """List the sheet descriptions, then the text box texts.

    Args:
        content: The FBD content to read.

    Returns:
        The non-empty descriptions of all sheets followed by the non-empty
        text box texts of all sheets, in document order.
    """
    sheets = content.sheets
    comments = [s.description for s in sheets if s.description]
    comments.extend(b.text for s in sheets for b in s.text_boxes if b.text)
    return comments
