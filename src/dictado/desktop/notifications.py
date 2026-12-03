"""Desktop notifications that preview the text and open the file when clicked.

Uses ``org.freedesktop.Notifications`` directly: GNOME shows the actions as
buttons, the ``default`` action runs when the notification itself is clicked,
and the ``desktop-entry`` hint gives it Dictado's name and icon.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from gi.repository import Gio, GLib

from dictado.core.files import text_preview

log = logging.getLogger(__name__)

NAME = "org.freedesktop.Notifications"
PATH = "/org/freedesktop/Notifications"
DESKTOP_ID = "dev.dictado.App"


class Notifier:
    def __init__(self) -> None:
        self._bus: Any = None
        self._files: dict[int, Path] = {}
        self._clicks: dict[int, Callable[[], None]] = {}
        try:
            self._bus = Gio.bus_get_sync(Gio.BusType.SESSION)
            self._bus.signal_subscribe(
                NAME, NAME, "ActionInvoked", PATH, None, Gio.DBusSignalFlags.NONE, self._on_action
            )
        except GLib.Error:
            log.debug("No session bus for notifications", exc_info=True)

    def send(
        self,
        summary: str,
        body: str = "",
        *,
        icon: str = "audio-input-microphone-symbolic",
        urgent: bool = False,
        file: Path | None = None,
        on_click: Callable[[], None] | None = None,
        button: str = "",
    ) -> None:
        """Show a notification.

        With `file`, it previews the file's text, clicking it opens the file and
        a button shows it in its folder. With `on_click`, clicking the
        notification (or its `button`) calls it.
        """
        if not self._bus:
            return
        actions: list[str] = []
        if file:
            body = GLib.markup_escape_text(text_preview(file) or file.name)
            actions = ["default", "Open", "show-in-folder", "Show in Folder"]
        elif on_click:
            actions = ["default", button or "Open"]
        hints = {
            "urgency": GLib.Variant("y", 2 if urgent else 1),
            "desktop-entry": GLib.Variant("s", DESKTOP_ID),
        }

        def done(bus: Any, res: Any) -> None:
            try:
                (nid,) = bus.call_finish(res).unpack()
            except GLib.Error:
                log.debug("Could not notify", exc_info=True)
                return
            # Kept after "closed": GNOME closes a banner when it moves to the
            # message tray, where it can still be clicked.
            if file:
                self._files[nid] = file
            elif on_click:
                self._clicks[nid] = on_click

        params = ("Dictado", 0, icon, summary, body, actions, hints, -1)
        self._bus.call(
            NAME,
            PATH,
            NAME,
            "Notify",
            GLib.Variant("(susssasa{sv}i)", params),
            GLib.VariantType("(u)"),
            Gio.DBusCallFlags.NONE,
            -1,
            None,
            done,
        )

    def _on_action(self, *args: Any) -> None:
        nid, action = args[-1].unpack()
        if nid in self._clicks:
            self._clicks[nid]()
            return
        path = self._files.get(nid)
        if not path:
            return
        if action == "show-in-folder":
            show_in_folder(path)
        else:
            open_file(path)


def open_file(path: Path) -> None:
    try:
        Gio.AppInfo.launch_default_for_uri(Gio.File.new_for_path(str(path)).get_uri(), None)
    except GLib.Error:
        log.exception("Could not open %s", path)


def show_in_folder(path: Path) -> None:
    uri = Gio.File.new_for_path(str(path)).get_uri()
    try:
        Gio.bus_get_sync(Gio.BusType.SESSION).call_sync(
            "org.freedesktop.FileManager1",
            "/org/freedesktop/FileManager1",
            "org.freedesktop.FileManager1",
            "ShowItems",
            GLib.Variant("(ass)", ([uri], "")),
            None,
            Gio.DBusCallFlags.NONE,
            5000,
            None,
        )
    except GLib.Error:
        open_file(path.parent)
