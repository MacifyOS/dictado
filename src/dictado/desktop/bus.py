"""Dictado's public D-Bus contract (see ``dev.dictado.Dictado1.xml``).

These names are used by the GNOME Shell extension and by other extensions
such as Macify's menu bar; changing them breaks those clients.
"""

from __future__ import annotations

from importlib import resources

BUS_NAME = "dev.dictado.Dictado"
OBJECT_PATH = "/dev/dictado/Dictado"
INTERFACE = "dev.dictado.Dictado1"
ERROR = f"{BUS_NAME}.Error"


def introspection_xml() -> str:
    return (resources.files(__package__) / "dev.dictado.Dictado1.xml").read_text(encoding="utf-8")
