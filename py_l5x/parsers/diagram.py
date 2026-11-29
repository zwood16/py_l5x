"""Shared pieces of the graphical languages (Function Block Diagram and SFC).

FBD sheets (``<FBDContent>/<Sheet>``) and SFC charts (``<SFCContent>``) are
both diagrams: every drawn element carries a routine-unique ``ID`` and its
``X``/``Y`` position, and the connections between elements (FBD wires, SFC
directed links, text box attachments) refer to those IDs. IDs are unique
across all sheets of an FBD routine, so a wire on one sheet never refers to
an element on another (sheet connectors ``ICon``/``OCon`` pair up by name
instead).

Both languages use the same schema types for free text boxes (``<TextBox>``
with a CDATA ``<Text>``) and for the lines that attach a text box to an
element (``<Attachment FromID=.. ToID=..>``); this module holds those two
wrappers and the common :class:`DiagramElement` base.

The wrappers are read-only views over the XML, like the rest of the parser:
the declared fields read and write the attributes, but there are no
structural edits (adding or removing elements) yet.
"""

from __future__ import annotations

from py_l5x.parsers.base import BaseElement, CDataField, int_attr, str_attr


class DiagramElement(BaseElement):
    """An element drawn at a position on an FBD sheet or SFC chart.

    Args:
        element: The XML element to wrap.
    """

    id_ = int_attr(
        "ID", doc="Element ID, unique within the routine (wires refer to it)."
    )
    x = int_attr("X", doc="Horizontal position on the sheet.")
    y = int_attr("Y", doc="Vertical position on the sheet.")
    use = str_attr(
        "Use", doc='Export role; "Target" for the target of a component export.'
    )

    @property
    def kind(self) -> str:
        """The XML element name, e.g. ``"Block"``, ``"IRef"`` or ``"Step"``.

        Returns:
            The element's tag.
        """
        return self._element.tag

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``Block(id=3)``.
        """
        return f"{type(self).__name__}(id={self.id_})"


class TextBox(DiagramElement):
    """A free text box (``<TextBox>``) on an FBD sheet or SFC chart.

    Args:
        element: The ``<TextBox>`` element to wrap.
    """

    width = int_attr("Width", doc="Box width (0 means automatic).")
    text = CDataField("Text", doc="The text in the box.")


class Attachment(BaseElement):
    """A line attaching a text box to another element (``<Attachment>``).

    Args:
        element: The ``<Attachment>`` element to wrap.
    """

    from_id = int_attr("FromID", doc="ID of the text box.")
    to_id = int_attr("ToID", doc="ID of the element the text box is attached to.")
    use = str_attr(
        "Use", doc='Export role; "Target" for the target of a component export.'
    )

    def __repr__(self) -> str:
        """Return a concise representation.

        Returns:
            A string such as ``Attachment(21 -> 19)``.
        """
        return f"Attachment({self.from_id} -> {self.to_id})"
