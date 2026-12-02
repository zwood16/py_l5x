"""Read-only object model for Sequential Function Chart (SFC) routine content.

An SFC routine stores its chart in a single ``<SFCContent>`` element. Unlike
ladder rungs or ST lines, the chart is a graph: steps, transitions, branches,
stops and subroutine returns are drawn elements that carry a routine-unique
``ID`` and an ``X``/``Y`` position, and ``<DirectedLink FromID=.. ToID=..>``
elements connect them by ID. This module wraps that content in the same live,
read-only style as the rest of the parser (see
:mod:`py_l5x.parsers.diagram` for the shared base classes).

Design notes:
    **ID graph.** :attr:`SFCContent.elements` lists every top-level
    ID-bearing child in document order. :meth:`SFCContent.element` also finds
    the IDs that are nested rather than top-level: a step's ``<Action>`` and a
    branch's ``<Leg>``. :meth:`SFCContent.successors` and
    :meth:`SFCContent.predecessors` follow ``DirectedLink`` elements and
    resolve the endpoints with :meth:`SFCContent.element`. No implicit
    traversal of branch internals is done.

    **Legs.** A link endpoint may be a branch ID or a leg ID. In the exported
    charts a link goes *to* a diverge branch's ID (the single entry) and
    *from* each of its leg IDs (one per parallel/alternative path); a
    converge branch is the reverse (links *to* each leg ID, *from* the branch
    ID). A leg ID resolves to an :class:`SFCLeg`, whose :attr:`SFCLeg.branch`
    gives the owning :class:`SFCBranch`.

    **Embedded ST blocks.** Action bodies, transition conditions and the
    optional preset/limit expressions are *embedded language blocks*:
    ``<Body><STContent><Line Number=..>`` etc. They are exposed as lists of
    line strings (indentation preserved, XML-formatting newlines trimmed, the
    same as :attr:`py_l5x.parsers.routine.StLine.text`). :meth:`SFCContent.st_blocks`
    lists all of them with their owner and role.

    **Read-only.** Declared fields read and write attributes, but there are
    no structural edits (adding or removing steps, links, ...) yet.

    **Unverified (XSD-only).** The fixtures only contain steps, actions,
    transitions, selection/simultaneous branches, links, text boxes and
    attachments. ``Stop``, ``SbrRet``, step/action ``Preset``, step
    ``LimitHigh``/``LimitLow``, ``Branch Priority`` (seen only as
    ``"Default"`` on a diverge), ``Leg Force``, ``Action IndicatorTag``,
    ``Transition Force`` and the step phase attributes (``NoPhaseStep``,
    ``PhaseName``, ``TransferOfControlSource``/``Target``, reachable through
    ``extra_attributes``) are modelled from RSLogix5000_V35.xsd only. Unknown
    ID-bearing children are returned as generic :class:`DiagramElement`.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import NamedTuple
from xml.etree import ElementTree as ET

from py_l5x.parsers.base import BaseElement, bool_attr, int_attr, str_attr
from py_l5x.parsers.diagram import Attachment, DiagramElement, TextBox
from py_l5x.parsers.utils import cdata_text


def _embedded_lines(element: ET.Element, tag: str) -> list[str] | None:
    """Read an embedded structured-text block under *element*.

    Args:
        element: The owner element (step, action or transition).
        tag: The child element name (``"Body"``, ``"Condition"``,
            ``"Preset"``, ``"LimitHigh"`` or ``"LimitLow"``).

    Returns:
        The text of each ``<STContent>/<Line>`` in document order, with
        indentation preserved, or ``None`` if the child is absent.
    """
    child = element.find(tag)
    if child is None:
        return None
    return [cdata_text(line, strip="\r\n") for line in child.findall("STContent/Line")]


class SFCStep(DiagramElement):
    """A step (``<Step>``), with its actions.

    Args:
        element: The ``<Step>`` element to wrap.
    """

    operand = str_attr("Operand", doc="The SFC_STEP tag.")
    hide_desc = bool_attr("HideDesc", default=False, doc="Description is hidden.")
    desc_x = int_attr("DescX", doc="Description X position.")
    desc_y = int_attr("DescY", doc="Description Y position.")
    desc_width = int_attr("DescWidth", doc="Description width (0 is automatic).")
    initial_step = bool_attr("InitialStep", default=False, doc="Is an initial step.")
    preset_uses_expr = bool_attr(
        "PresetUsesExpr", default=False, doc="Preset is an expression."
    )
    limit_high_uses_expr = bool_attr(
        "LimitHighUsesExpr", default=False, doc="High limit is an expression."
    )
    limit_low_uses_expr = bool_attr(
        "LimitLowUsesExpr", default=False, doc="Low limit is an expression."
    )
    show_actions = bool_attr(
        "ShowActions", default=False, doc="Actions are shown under the step."
    )

    @property
    def actions(self) -> list[SFCAction]:
        """The step's actions in document order.

        Returns:
            One :class:`SFCAction` per ``<Action>`` child.
        """
        return [SFCAction(el) for el in self._element.findall("Action")]

    @property
    def preset(self) -> list[str] | None:
        """The preset expression lines (XSD-only, unverified).

        Returns:
            The ST lines, or ``None`` if there is no ``<Preset>``.
        """
        return _embedded_lines(self._element, "Preset")

    @property
    def limit_high(self) -> list[str] | None:
        """The high limit expression lines (XSD-only, unverified).

        Returns:
            The ST lines, or ``None`` if there is no ``<LimitHigh>``.
        """
        return _embedded_lines(self._element, "LimitHigh")

    @property
    def limit_low(self) -> list[str] | None:
        """The low limit expression lines (XSD-only, unverified).

        Returns:
            The ST lines, or ``None`` if there is no ``<LimitLow>``.
        """
        return _embedded_lines(self._element, "LimitLow")

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``SFCStep('ServosOn', id=4, initial)``.
        """
        initial = ", initial" if self.initial_step else ""
        return f"SFCStep({self.operand!r}, id={self.id_}{initial})"


class SFCAction(BaseElement):
    """An action (``<Action>``) of a step. It has an ID but no position.

    Args:
        element: The ``<Action>`` element to wrap.
    """

    id_ = int_attr("ID", doc="Element ID, unique within the routine.")
    operand = str_attr("Operand", doc="The SFC_ACTION tag.")
    qualifier = str_attr(
        "Qualifier", doc='Action qualifier, e.g. "NonStored" or "PulseRisingEdge".'
    )
    is_boolean = bool_attr("IsBoolean", default=False, doc="Is a boolean action.")
    preset_uses_expr = bool_attr(
        "PresetUsesExpr", default=False, doc="Preset is an expression."
    )
    indicator_tag = str_attr("IndicatorTag", doc="Indicator tag (XSD-only).")
    use = str_attr("Use", doc='Export role; "Target" for a component export target.')

    @property
    def body(self) -> list[str]:
        """The action's structured text lines.

        Returns:
            The lines, or an empty list if there is no ``<Body>``.
        """
        return _embedded_lines(self._element, "Body") or []

    @property
    def body_text(self) -> str:
        r"""The action's structured text as one string.

        Returns:
            The body lines joined with ``"\n"``.
        """
        return "\n".join(self.body)

    @property
    def preset(self) -> list[str] | None:
        """The preset expression lines (XSD-only, unverified).

        Returns:
            The ST lines, or ``None`` if there is no ``<Preset>``.
        """
        return _embedded_lines(self._element, "Preset")

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``SFCAction('Action_000', 'NonStored', id=5)``.
        """
        return f"SFCAction({self.operand!r}, {self.qualifier!r}, id={self.id_})"


class SFCTransition(DiagramElement):
    """A transition (``<Transition>``) with its condition.

    Args:
        element: The ``<Transition>`` element to wrap.
    """

    operand = str_attr("Operand", doc="The transition's tag.")
    hide_desc = bool_attr("HideDesc", default=False, doc="Description is hidden.")
    desc_x = int_attr("DescX", doc="Description X position.")
    desc_y = int_attr("DescY", doc="Description Y position.")
    desc_width = int_attr("DescWidth", doc="Description width (0 is automatic).")
    force = str_attr("Force", default=None, doc="Force state (XSD-only).")

    @property
    def condition(self) -> list[str]:
        """The transition condition's structured text lines.

        Returns:
            The lines, or an empty list if there is no ``<Condition>``.
        """
        return _embedded_lines(self._element, "Condition") or []

    @property
    def condition_text(self) -> str:
        r"""The transition condition as one string.

        Returns:
            The condition lines joined with ``"\n"``.
        """
        return "\n".join(self.condition)

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``SFCTransition('Tran_000', id=16)``.
        """
        return f"SFCTransition({self.operand!r}, id={self.id_})"


class SFCLeg(BaseElement):
    """A leg (``<Leg>``) of a branch. It has an ID but no position.

    Args:
        element: The ``<Leg>`` element to wrap.
        branch_element: The parent ``<Branch>`` element (ElementTree has no
            parent pointers, so the owner passes it in).
    """

    id_ = int_attr("ID", doc="Element ID, unique within the routine.")
    force = str_attr("Force", default=None, doc="Force state (XSD-only).")
    use = str_attr("Use", doc='Export role; "Target" for a component export target.')

    def __init__(self, element: ET.Element, branch_element: ET.Element) -> None:
        """Initialize the leg wrapper.

        Args:
            element: The ``<Leg>`` element to wrap.
            branch_element: The parent ``<Branch>`` element.
        """
        super().__init__(element)
        object.__setattr__(self, "_branch_element", branch_element)

    @property
    def branch(self) -> SFCBranch:
        """The branch this leg belongs to.

        Returns:
            The owning :class:`SFCBranch`.
        """
        return SFCBranch(self._branch_element)

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``SFCLeg(id=22)``.
        """
        return f"SFCLeg(id={self.id_})"


class SFCBranch(DiagramElement):
    """A simultaneous or selection branch (``<Branch>``) with its legs.

    Args:
        element: The ``<Branch>`` element to wrap.
    """

    branch_type = str_attr("BranchType", doc='"Simultaneous" or "Selection".')
    branch_flow = str_attr("BranchFlow", doc='"Diverge" or "Converge".')
    priority = str_attr("Priority", default=None, doc='Priority, e.g. "Default".')

    @property
    def legs(self) -> list[SFCLeg]:
        """The branch's legs in document order.

        Returns:
            One :class:`SFCLeg` per ``<Leg>`` child.
        """
        return [SFCLeg(el, self._element) for el in self._element.findall("Leg")]

    @property
    def is_simultaneous(self) -> bool:
        """Whether this is a simultaneous branch.

        Returns:
            True if ``BranchType`` is ``"Simultaneous"``.
        """
        return self.branch_type == "Simultaneous"

    @property
    def is_diverge(self) -> bool:
        """Whether this is a diverging branch.

        Returns:
            True if ``BranchFlow`` is ``"Diverge"``.
        """
        return self.branch_flow == "Diverge"

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as
            ``SFCBranch(Simultaneous Diverge, id=21, legs=[22, 23])``.
        """
        legs = [leg.id_ for leg in self.legs]
        return (
            f"SFCBranch({self.branch_type} {self.branch_flow}, "
            f"id={self.id_}, legs={legs})"
        )


class SFCStop(DiagramElement):
    """A stop (``<Stop>``; XSD-only, unverified).

    Args:
        element: The ``<Stop>`` element to wrap.
    """

    operand = str_attr("Operand", doc="The stop's tag.")
    hide_desc = bool_attr("HideDesc", default=False, doc="Description is hidden.")
    desc_x = int_attr("DescX", doc="Description X position.")
    desc_y = int_attr("DescY", doc="Description Y position.")
    desc_width = int_attr("DescWidth", doc="Description width (0 is automatic).")

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``SFCStop('Stop_000', id=9)``.
        """
        return f"SFCStop({self.operand!r}, id={self.id_})"


class SFCSbrRet(DiagramElement):
    """A subroutine return element (``<SbrRet>``; XSD-only, unverified).

    Args:
        element: The ``<SbrRet>`` element to wrap.
    """

    in_ = str_attr("In", doc="Raw ``In`` attribute.")
    ret = str_attr("Ret", doc="Raw ``Ret`` attribute.")


class SFCLink(BaseElement):
    """A directed link (``<DirectedLink>``) between two element IDs.

    Args:
        element: The ``<DirectedLink>`` element to wrap.
    """

    from_id = int_attr("FromID", doc="ID of the source element, branch or leg.")
    to_id = int_attr("ToID", doc="ID of the target element, branch or leg.")
    show = bool_attr("Show", default=False, doc="Whether the link is drawn.")
    use = str_attr(
        "Use", doc='Export role; "Target" for the target of a component export.'
    )

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``SFCLink(0 -> 24)``.
        """
        return f"SFCLink({self.from_id} -> {self.to_id})"


#: Anything an ID can resolve to in an SFC chart.
type SFCNode = DiagramElement | SFCAction | SFCLeg

_ELEMENT_CLASSES: dict[str, type[DiagramElement]] = {
    "Step": SFCStep,
    "Transition": SFCTransition,
    "Branch": SFCBranch,
    "Stop": SFCStop,
    "SbrRet": SFCSbrRet,
    "TextBox": TextBox,
}


class SFCStBlock(NamedTuple):
    """One embedded structured-text block of an SFC chart.

    Attributes:
        owner: The step, action or transition that holds the block.
        role: ``"Body"``, ``"Condition"``, ``"Preset"``, ``"LimitHigh"`` or
            ``"LimitLow"``.
        lines: The ST lines, indentation preserved.
    """

    owner: SFCStep | SFCAction | SFCTransition
    role: str
    lines: list[str]

    @property
    def text(self) -> str:
        r"""The block as one string.

        Returns:
            The lines joined with ``"\n"``.
        """
        return "\n".join(self.lines)


class SFCContent(BaseElement):
    """The chart of an SFC routine (``<SFCContent>``).

    Args:
        element: The ``<SFCContent>`` element to wrap.
    """

    sheet_size = str_attr("SheetSize", doc="Sheet size, e.g. Letter.")
    sheet_orientation = str_attr("SheetOrientation", doc="Landscape or Portrait.")
    step_name = str_attr("StepName", doc="Prefix for generated step names.")
    transition_name = str_attr("TransitionName", doc="Prefix for transition names.")
    action_name = str_attr("ActionName", doc="Prefix for generated action names.")
    stop_name = str_attr("StopName", doc="Prefix for generated stop names.")
    use = str_attr(
        "Use", doc='Export role; "Target" for the target of a component export.'
    )

    @property
    def steps(self) -> list[SFCStep]:
        """All steps in document order.

        Returns:
            One :class:`SFCStep` per ``<Step>``.
        """
        return [SFCStep(el) for el in self._element.findall("Step")]

    @property
    def transitions(self) -> list[SFCTransition]:
        """All transitions in document order.

        Returns:
            One :class:`SFCTransition` per ``<Transition>``.
        """
        return [SFCTransition(el) for el in self._element.findall("Transition")]

    @property
    def branches(self) -> list[SFCBranch]:
        """All branches in document order.

        Returns:
            One :class:`SFCBranch` per ``<Branch>``.
        """
        return [SFCBranch(el) for el in self._element.findall("Branch")]

    @property
    def stops(self) -> list[SFCStop]:
        """All stops in document order (XSD-only, unverified).

        Returns:
            One :class:`SFCStop` per ``<Stop>``.
        """
        return [SFCStop(el) for el in self._element.findall("Stop")]

    @property
    def sbr_rets(self) -> list[SFCSbrRet]:
        """All subroutine returns in document order (XSD-only, unverified).

        Returns:
            One :class:`SFCSbrRet` per ``<SbrRet>``.
        """
        return [SFCSbrRet(el) for el in self._element.findall("SbrRet")]

    @property
    def links(self) -> list[SFCLink]:
        """All directed links in document order.

        Returns:
            One :class:`SFCLink` per ``<DirectedLink>``.
        """
        return [SFCLink(el) for el in self._element.findall("DirectedLink")]

    @property
    def text_boxes(self) -> list[TextBox]:
        """All text boxes in document order.

        Returns:
            One :class:`TextBox` per ``<TextBox>``.
        """
        return [TextBox(el) for el in self._element.findall("TextBox")]

    @property
    def attachments(self) -> list[Attachment]:
        """All text box attachments in document order.

        Returns:
            One :class:`Attachment` per ``<Attachment>``.
        """
        return [Attachment(el) for el in self._element.findall("Attachment")]

    @property
    def elements(self) -> list[DiagramElement]:
        """Every top-level element that carries an ID, in document order.

        Steps, transitions, branches, stops, sbr_rets and text boxes get their
        typed wrapper; any other child with an ``ID`` attribute is returned as
        a generic :class:`DiagramElement`. Actions and legs are nested, not
        top-level, so they are not listed (see :meth:`element`).

        Returns:
            The wrapped elements.
        """
        result: list[DiagramElement] = []
        for el in self._element:
            cls = _ELEMENT_CLASSES.get(el.tag)
            if cls is not None:
                result.append(cls(el))
            elif el.get("ID") is not None:
                result.append(DiagramElement(el))
        return result

    def element(self, id_: int) -> SFCNode:
        """Find an element by ID, including nested actions and legs.

        Args:
            id_: The element ID.

        Returns:
            The wrapper for the element, an :class:`SFCAction` or an
            :class:`SFCLeg` (whose ``branch`` is the owning branch).

        Raises:
            KeyError: If no element has that ID.
        """
        for el in self.elements:
            if el.id_ == id_:
                return el
            if isinstance(el, SFCStep):
                for action in el.actions:
                    if action.id_ == id_:
                        return action
            elif isinstance(el, SFCBranch):
                for leg in el.legs:
                    if leg.id_ == id_:
                        return leg
        raise KeyError(id_)

    @property
    def initial_steps(self) -> list[SFCStep]:
        """The steps marked as initial.

        Returns:
            The steps whose ``InitialStep`` is true.
        """
        return [step for step in self.steps if step.initial_step]

    def successors(self, id_: int) -> list[SFCNode]:
        """Return what *id_* links to.

        Follows every ``DirectedLink`` whose ``FromID`` is *id_* and resolves
        its ``ToID`` with :meth:`element`. *id_* may be a branch or leg ID; a
        leg is a distinct endpoint and is not expanded to its branch.

        Args:
            id_: The source element, branch or leg ID.

        Returns:
            The linked elements in link order.

        Raises:
            KeyError: If a link endpoint refers to an unknown ID.
        """
        return [self.element(link.to_id) for link in self.links if link.from_id == id_]

    def predecessors(self, id_: int) -> list[SFCNode]:
        """Return what links to *id_*.

        The mirror of :meth:`successors`: follows every ``DirectedLink`` whose
        ``ToID`` is *id_* and resolves its ``FromID``.

        Args:
            id_: The target element, branch or leg ID.

        Returns:
            The linking elements in link order.

        Raises:
            KeyError: If a link endpoint refers to an unknown ID.
        """
        return [self.element(link.from_id) for link in self.links if link.to_id == id_]

    def st_blocks(self) -> list[SFCStBlock]:
        """Return every embedded ST block in document order.

        Steps contribute ``Preset``, ``LimitHigh`` and ``LimitLow`` (when
        present), followed by each of their actions' ``Preset`` and ``Body``.
        Transitions contribute their ``Condition``.

        Returns:
            The blocks; absent blocks are skipped.
        """
        blocks: list[SFCStBlock] = []

        def add(owner: SFCStep | SFCAction | SFCTransition, roles: list[str]) -> None:
            for role in roles:
                lines = _embedded_lines(owner._element, role)
                if lines is not None:
                    blocks.append(SFCStBlock(owner, role, lines))

        for el in self.elements:
            if isinstance(el, SFCStep):
                add(el, ["Preset", "LimitHigh", "LimitLow"])
                for action in el.actions:
                    add(action, ["Preset", "Body"])
            elif isinstance(el, SFCTransition):
                add(el, ["Condition"])
        return blocks

    def operands(self) -> list[str]:
        """Return the tag operands used by steps, actions, transitions, stops.

        Returns:
            The distinct non-empty operands, in order of first occurrence
            (a step's operand precedes its actions').
        """
        result: list[str] = []
        for el in self.elements:
            names: list[str] = []
            if isinstance(el, SFCStep):
                names = [el.operand, *(a.operand for a in el.actions)]
            elif isinstance(el, SFCTransition | SFCStop):
                names = [el.operand]
            for name in names:
                if name and name not in result:
                    result.append(name)
        return result


# ----------------------------------------------------------------------
# Text rendering (used by Routine.as_text / comments / logic)
# ----------------------------------------------------------------------


def _sfc_names(content: SFCContent) -> dict[int, str]:
    """Map every ID in the chart to the name used in link lines.

    Args:
        content: The chart.

    Returns:
        Steps, transitions and stops map to their operand (fallback
        ``<kind>#<id>``), branches to ``Branch#<id>``, legs to
        ``Branch#<branch id>.Leg#<leg id>`` and actions to their operand
        (fallback ``Action#<id>``); other elements to ``<kind>#<id>``.
    """
    names: dict[int, str] = {}
    for el in content.elements:
        fallback = f"{el.kind}#{el.id_}"
        if isinstance(el, SFCBranch):
            names[el.id_] = fallback
            for leg in el.legs:
                names[leg.id_] = f"{fallback}.Leg#{leg.id_}"
        elif isinstance(el, SFCStep | SFCTransition | SFCStop):
            names[el.id_] = el.operand or fallback
            if isinstance(el, SFCStep):
                for action in el.actions:
                    names[action.id_] = action.operand or f"Action#{action.id_}"
        else:
            names[el.id_] = fallback
    return names


def _sfc_name(names: dict[int, str], id_: int) -> str:
    """Look up an endpoint name, tolerating unknown IDs.

    Args:
        names: The map from :func:`_sfc_names`.
        id_: The ID to name.

    Returns:
        The name, or ``#<id>`` if the ID is unknown.
    """
    return names.get(id_, f"#{id_}")


def _sfc_block_lines(
    label: str,
    lines: list[str],
    level: int,
    strip: Callable[[str], str] | None,
) -> list[tuple[int, str]]:
    """Render an embedded ST expression block as indented lines.

    A single line is rendered inline after *label*; several lines go under a
    bare ``<label>:`` line, one level deeper.

    Args:
        label: ``"Preset"``, ``"LimitHigh"`` or ``"LimitLow"``.
        lines: The ST lines.
        level: Indentation level of the label line.
        strip: Optional comment stripper applied to the block text.

    Returns:
        ``(level, text)`` pairs.
    """
    if strip is not None:
        lines = strip("\n".join(lines)).splitlines()
    if len(lines) == 1:
        return [(level, f"{label}: {lines[0].strip()}")]
    return [(level, f"{label}:"), *_sfc_body_lines(lines, level + 1, None)]


def _sfc_body_lines(
    lines: list[str], level: int, strip: Callable[[str], str] | None
) -> list[tuple[int, str]]:
    """Render embedded ST lines verbatim at a nesting level.

    Args:
        lines: The ST lines.
        level: Nesting level of the block.
        strip: Optional comment stripper; when given the block's comments and
            blank lines are removed.

    Returns:
        ``(level, text)`` pairs, indentation inside each line preserved.
    """
    if strip is not None:
        lines = strip("\n".join(lines)).splitlines()
    return [(level, line.rstrip()) for line in lines]


def _sfc_lines(
    content: SFCContent, strip: Callable[[str], str] | None = None
) -> list[tuple[int, str]]:
    """Render the chart's elements (steps, actions, transitions, ...).

    Args:
        content: The chart.
        strip: Optional ST comment stripper applied to every embedded block.

    Returns:
        ``(nesting level, text)`` pairs in document order. Text boxes are not
        included.
    """
    out: list[tuple[int, str]] = []
    for el in content.elements:
        head = f"{el.kind} {el.id_}:"
        if isinstance(el, SFCStep):
            out.append(
                (0, f"{head} {el.operand}{' (initial)' if el.initial_step else ''}")
            )
            for label, block in (
                ("Preset", el.preset),
                ("LimitHigh", el.limit_high),
                ("LimitLow", el.limit_low),
            ):
                if block is not None:
                    out.extend(_sfc_block_lines(label, block, 1, strip))
            for action in el.actions:
                text = f"Action {action.id_}: {action.operand}"
                if action.qualifier:
                    text += f" {action.qualifier}"
                out.append((1, text))
                if action.preset is not None:
                    out.extend(_sfc_block_lines("Preset", action.preset, 2, strip))
                out.extend(_sfc_body_lines(action.body, 2, strip))
        elif isinstance(el, SFCTransition):
            out.append((0, f"{head} {el.operand}"))
            out.extend(_sfc_body_lines(el.condition, 1, strip))
        elif isinstance(el, SFCBranch):
            legs = ", ".join(str(leg.id_) for leg in el.legs)
            out.append((0, f"{head} {el.branch_type} {el.branch_flow} (legs {legs})"))
        elif isinstance(el, SFCStop):
            out.append((0, f"{head} {el.operand}"))
        elif isinstance(el, SFCSbrRet):
            text = head
            if el.in_:
                text += f" In={el.in_}"
            if el.ret:
                text += f" Ret={el.ret}"
            out.append((0, text))
        elif isinstance(el, TextBox):
            continue
        else:
            extras = "".join(
                f" {k}={v}"
                for k, v in el.attributes.items()
                if k not in ("ID", "X", "Y")
            )
            out.append((0, f"{head} {el.kind}{extras}"))
    return [(level, text.rstrip()) for level, text in out]


def _sfc_link_lines(content: SFCContent) -> list[str]:
    """Render the directed links as ``<from> -> <to>`` lines.

    Args:
        content: The chart.

    Returns:
        One line per ``DirectedLink``, in document order.
    """
    names = _sfc_names(content)
    return [
        f"{_sfc_name(names, link.from_id)} -> {_sfc_name(names, link.to_id)}"
        for link in content.links
    ]


def _sfc_text_lines(content: SFCContent) -> list[str]:
    """Render the text boxes, with their attachments, as lines.

    Args:
        content: The chart.

    Returns:
        ``TextBox <id>[ (attached to <name>)]:`` lines, each followed by its
        text indented two spaces (trailing blank lines dropped).
    """
    names = _sfc_names(content)
    attachments = content.attachments
    out: list[str] = []
    for box in content.text_boxes:
        targets = [
            _sfc_name(names, a.to_id) for a in attachments if a.from_id == box.id_
        ]
        attached = f" (attached to {', '.join(targets)})" if targets else ""
        out.append(f"TextBox {box.id_}{attached}:")
        lines = [line.rstrip() for line in box.text.splitlines()]
        while lines and not lines[-1]:
            lines.pop()
        out.extend(f"  {line}" if line else "" for line in lines)
    return out


def _sfc_as_text(content: SFCContent) -> str:
    """Render the whole chart as readable text.

    Args:
        content: The chart.

    Returns:
        The elements, then a ``Links`` section, then a ``Text`` section (empty
        sections omitted), indented two spaces per level.
    """
    lines = ["  " * level + text if text else "" for level, text in _sfc_lines(content)]
    for title, section in (
        ("Links", _sfc_link_lines(content)),
        ("Text", _sfc_text_lines(content)),
    ):
        if section:
            lines.append(title)
            lines.extend(f"  {line}" if line else "" for line in section)
    return "\n".join(lines)


def _sfc_logic(content: SFCContent, strip: Callable[[str], str]) -> list[str]:
    """List the chart's element and ST lines, comments stripped, unindented.

    Args:
        content: The chart.
        strip: ST comment stripper (``Routine._strip_st_comments``).

    Returns:
        One string per element header or ST line, leading whitespace removed.
    """
    return [text.lstrip() for _level, text in _sfc_lines(content, strip) if text]


def _sfc_comments(
    content: SFCContent, extract: Callable[[str], list[str]]
) -> list[str]:
    """List the text box texts, then the ST comments of all embedded blocks.

    Args:
        content: The chart.
        extract: ST comment extractor (``Routine._extract_st_comments``).

    Returns:
        The non-empty text box texts followed by the comments found in every
        embedded ST block.
    """
    comments = [box.text for box in content.text_boxes if box.text]
    for block in content.st_blocks():
        comments.extend(extract(block.text))
    return comments
