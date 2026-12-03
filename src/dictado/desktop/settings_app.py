"""Dictado Settings: a GTK 4 / libadwaita app with Dictado's own name, icon and Macify's look.

The extension's preferences would be hosted by GNOME's Extensions app (and the
dock would show its icon), so this app edits the same GSettings (shortcuts,
typing) plus the service's ``config.toml`` (model, languages, saving).
"""

from __future__ import annotations

import subprocess
import sys
import threading
from importlib import resources
from pathlib import Path
from typing import Any

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from dictado import __version__, config  # noqa: E402
from dictado.desktop import updates, wallpaper  # noqa: E402

APP_ID = "dev.dictado.App"
SCHEMA_ID = "org.gnome.shell.extensions.dictado"
UUID = "dictado@dictado.dev"
ICON_NAME = "dev.dictado.Dictado"
RESTART_DELAY_MS = 800

INSERT_METHODS = [
    ("auto", "Automatic"),
    ("input-method", "Input method only"),
    ("paste", "Always paste (Ctrl+V)"),
]
MODELS = [
    ("base", "Fast (base)"),
    ("small", "Balanced (small)"),
    ("medium", "Accurate (medium, slow)"),
]
LANGUAGES = [
    (["es", "en"], "Spanish and English"),
    (["es"], "Spanish only"),
    (["en"], "English only"),
]


def extension_settings() -> Any:
    """The extension's GSettings; the schema lives in the extension folder."""
    dirs = [
        Path(GLib.get_user_data_dir()) / "gnome-shell/extensions" / UUID / "schemas",
        Path("/usr/share/gnome-shell/extensions") / UUID / "schemas",
    ]
    for folder in dirs:
        if (folder / "gschemas.compiled").exists():
            source = Gio.SettingsSchemaSource.new_from_directory(
                str(folder), Gio.SettingsSchemaSource.get_default(), False
            )
            schema = source.lookup(SCHEMA_ID, False)
            if schema:
                return Gio.Settings.new_full(schema, None, None)
    return None


def _index(options: list[tuple[Any, str]], value: Any, default: int) -> int:
    return next((i for i, (v, _) in enumerate(options) if v == value), default)


class Window(Adw.ApplicationWindow):  # type: ignore[misc]
    """Settings in Macify's style: glass cards over the blurred wallpaper."""

    def __init__(self, app: Any) -> None:
        super().__init__(application=app, title="Dictado", default_width=600, default_height=760)
        self.add_css_class("dictado")
        self.set_icon_name(ICON_NAME)
        self.cfg = config.load()
        self.settings = extension_settings()
        self._restart_id = 0
        self.release: updates.Release | None = None

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=26, margin_bottom=32)
        content.append(self._hero())
        if self.settings:
            content.append(self._shortcuts())
            content.append(self._typing())
        else:
            content.append(
                Adw.PreferencesGroup(
                    title="Extension not installed",
                    description=(
                        "Install Dictado's GNOME Shell extension to set shortcuts and typing."
                    ),
                )
            )
        content.append(self._speech())
        content.append(self._folders())
        content.append(self._updates())

        clamp = Adw.Clamp(maximum_size=560, margin_start=24, margin_end=24, child=content)
        scroller = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, child=clamp)

        backdrop = Gtk.Picture(
            content_fit=Gtk.ContentFit.COVER, can_shrink=True, css_classes=["dc-backdrop"]
        )
        image = wallpaper.current()
        if image:
            backdrop.set_filename(str(image))
        overlay = Gtk.Overlay(child=backdrop)
        overlay.add_overlay(Gtk.Box(css_classes=["dc-tint"]))
        overlay.add_overlay(scroller)

        toolbar = Adw.ToolbarView(
            content=overlay, top_bar_style=Adw.ToolbarStyle.FLAT, extend_content_to_top_edge=True
        )
        toolbar.add_top_bar(Adw.HeaderBar(title_widget=Gtk.Label(label="")))
        self.toasts = Adw.ToastOverlay(child=toolbar)
        self.set_content(self.toasts)

    # -- hero --------------------------------------------------------------------------
    def _hero(self) -> Any:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=56)
        icon = Gtk.Image(icon_name=ICON_NAME, pixel_size=96, css_classes=["dc-icon", "dc-float"])
        box.append(icon)
        box.append(Gtk.Label(label="Dictado", css_classes=["dc-title"]))
        box.append(
            Gtk.Label(
                label="Speak and the text appears where you type.",
                css_classes=["dc-subtitle"],
                wrap=True,
                justify=Gtk.Justification.CENTER,
            )
        )
        box.append(
            Gtk.Label(
                label="Runs on this computer · nothing leaves it",
                css_classes=["dc-pill"],
                halign=Gtk.Align.CENTER,
                margin_top=4,
            )
        )
        buttons = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, margin_top=14)
        transcribe = Gtk.Button(label="Transcribe Files…", css_classes=["dc-cta"])
        transcribe.connect("clicked", lambda _b: _run_dictado("pick"))
        folder = Gtk.Button(label="Open Dictations", css_classes=["dc-ghost"])
        folder.connect("clicked", lambda _b: self._open(self.cfg.dictation_path))
        buttons.append(transcribe)
        buttons.append(folder)
        box.append(buttons)
        return box

    # -- extension settings (GSettings) -------------------------------------------
    def _shortcuts(self) -> Any:
        group = Adw.PreferencesGroup(
            title="Shortcuts",
            description="Hold to talk, or tap to start and tap again to stop. "
            "GTK format, e.g. &lt;Super&gt;j or &lt;Ctrl&gt;&lt;Alt&gt;space.",
        )
        for key, title in (
            ("dictation-shortcut", "Dictation"),
            ("transcription-shortcut", "Live Transcript"),
        ):
            row = Adw.EntryRow(title=title, show_apply_button=True)
            row.set_text((self.settings.get_strv(key) or [""])[0])
            row.connect("apply", self._apply_shortcut, key)
            group.add(row)
        return group

    def _apply_shortcut(self, row: Any, key: str) -> None:
        accel = row.get_text().strip()
        if accel and not Gtk.accelerator_parse(accel)[0]:
            row.add_css_class("error")
            return
        row.remove_css_class("error")
        self.settings.set_strv(key, [accel] if accel else [])

    def _typing(self) -> Any:
        group = Adw.PreferencesGroup(title="Typing")
        labels = Gtk.StringList.new([label for _, label in INSERT_METHODS])
        combo = Adw.ComboRow(title="Insert Text By", model=labels)
        combo.set_selected(_index(INSERT_METHODS, self.settings.get_string("insert-method"), 0))
        combo.connect(
            "notify::selected",
            lambda c, _p: self.settings.set_string(
                "insert-method", INSERT_METHODS[c.get_selected()][0]
            ),
        )
        group.add(combo)
        for key, title, subtitle in (
            (
                "restore-clipboard",
                "Restore Clipboard",
                "Put back what you had copied after pasting",
            ),
            (
                "append-space",
                "Trailing Space",
                "Keeps consecutive dictations from running together",
            ),
            ("show-indicator", "Top Bar Icon", "Always shown during a live transcript"),
        ):
            row = Adw.SwitchRow(title=title, subtitle=subtitle)
            self.settings.bind(key, row, "active", Gio.SettingsBindFlags.DEFAULT)
            group.add(row)
        return group

    # -- service settings (config.toml) --------------------------------------------
    def _speech(self) -> Any:
        group = Adw.PreferencesGroup(
            title="Speech", description="Everything runs on this computer."
        )
        model = Adw.ComboRow(
            title="Dictation Model",
            subtitle="Larger is more accurate and slower",
            model=Gtk.StringList.new([label for _, label in MODELS]),
        )
        model.set_selected(_index(MODELS, self.cfg.dictation_model, 1))
        model.connect(
            "notify::selected",
            lambda c, _p: self._save(
                "dictation_model", config.toml_str(MODELS[c.get_selected()][0])
            ),
        )
        group.add(model)

        langs = Adw.ComboRow(
            title="Languages",
            subtitle="Detected phrase by phrase, so you can mix them",
            model=Gtk.StringList.new([label for _, label in LANGUAGES]),
        )
        langs.set_selected(_index(LANGUAGES, list(self.cfg.languages), 0))
        langs.connect(
            "notify::selected",
            lambda c, _p: self._save("languages", config.toml_list(LANGUAGES[c.get_selected()][0])),
        )
        group.add(langs)

        save = Adw.SwitchRow(
            title="Keep Dictations",
            subtitle="Save each dictation with its time",
            active=self.cfg.save_dictations,
        )
        save.connect(
            "notify::active",
            lambda r, _p: self._save("save_dictations", "true" if r.get_active() else "false"),
        )
        group.add(save)
        return group

    def _save(self, key: str, value: str) -> None:
        config.set_value(key, value)
        # Restart the service once, shortly after the last change.
        if self._restart_id:
            GLib.source_remove(self._restart_id)
        self._restart_id = GLib.timeout_add(RESTART_DELAY_MS, self._restart_service)

    def _restart_service(self) -> bool:
        self._restart_id = 0
        subprocess.Popen(["systemctl", "--user", "try-restart", "dictado.service"])  # noqa: S607
        self.toasts.add_toast(Adw.Toast(title="Settings saved", timeout=2))
        return False

    # -- folders and about ---------------------------------------------------------------
    def _folders(self) -> Any:
        group = Adw.PreferencesGroup(title="Saved Text")
        home = str(Path.home())
        for title, path in (
            ("Dictations", self.cfg.dictation_path),
            ("Transcripts", self.cfg.transcripts_path),
        ):
            row = Adw.ActionRow(
                title=title, subtitle=str(path).replace(home, "~"), activatable=True
            )
            row.add_suffix(Gtk.Image(icon_name="folder-open-symbolic"))
            row.connect("activated", lambda _r, p=path: self._open(p))
            group.add(row)
        return group

    # -- software update -----------------------------------------------------------------
    def _updates(self) -> Any:
        group = Adw.PreferencesGroup(title="Software Update")
        self.update_row = Adw.ActionRow(
            title=f"Dictado {__version__}", subtitle="Checking for updates…"
        )
        self.update_spinner = Gtk.Spinner(spinning=True, valign=Gtk.Align.CENTER)
        self.update_button = Gtk.Button(
            label="Update Now",
            css_classes=["dc-cta", "dc-small"],
            valign=Gtk.Align.CENTER,
            visible=False,
        )
        self.update_button.connect("clicked", lambda _b: self._install_update())
        self.update_row.add_suffix(self.update_spinner)
        self.update_row.add_suffix(self.update_button)
        group.add(self.update_row)

        auto = Adw.SwitchRow(
            title="Check Automatically",
            subtitle="Once a day, with a notification when there is a new version",
            active=self.cfg.check_updates,
        )
        auto.connect(
            "notify::active",
            lambda r, _p: self._save("check_updates", "true" if r.get_active() else "false"),
        )
        group.add(auto)
        threading.Thread(target=self._check_update, daemon=True).start()
        return group

    def _check_update(self) -> None:
        try:
            release = updates.available()
        except Exception:
            GLib.idle_add(self._show_update_state, None, "Could not reach GitHub. Try again later.")
            return
        GLib.idle_add(self._show_update_state, release, "")

    def _show_update_state(self, release: updates.Release | None, error: str) -> bool:
        self.update_spinner.set_visible(False)
        self.release = release
        if error:
            self.update_row.set_subtitle(error)
        elif release:
            news = release.highlights[0] if release.highlights else "See what's new on GitHub."
            self.update_row.set_subtitle(f"Version {release.version} is available — {news}")
            self.update_button.set_visible(True)
        else:
            self.update_row.set_subtitle("Dictado is up to date.")
        return False

    def _install_update(self) -> None:
        self.update_button.set_sensitive(False)
        self.update_spinner.set_visible(True)
        self.update_row.set_subtitle("Downloading and verifying…")

        def progress(line: str) -> None:
            GLib.idle_add(self.update_row.set_subtitle, line.lstrip("→ ").strip()[:90])

        def run() -> None:
            try:
                done = updates.install(self.release, progress)
            except Exception as e:
                GLib.idle_add(self._update_finished, str(e))
                return
            GLib.idle_add(self._update_finished, "" if done else "app-center")

        threading.Thread(target=run, daemon=True).start()

    def _update_finished(self, error: str) -> bool:
        self.update_spinner.set_visible(False)
        if error == "app-center":
            self.update_row.set_subtitle("Confirm the update in the App Center.")
            self.update_button.set_sensitive(True)
            return False
        if error:
            self.update_row.set_subtitle(error)
            self.update_button.set_sensitive(True)
            return False
        version = self.release.version if self.release else ""
        self.update_row.set_title(f"Dictado {version}")
        self.update_row.set_subtitle("Updated. Log out and back in to finish.")
        self.update_button.set_visible(False)
        self.toasts.add_toast(Adw.Toast(title=f"Dictado {version} installed", timeout=4))
        return False

    @staticmethod
    def _open(path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)
        Gio.AppInfo.launch_default_for_uri(Gio.File.new_for_path(str(path)).get_uri(), None)


def _run_dictado(*args: str) -> None:
    """Run a dictado subcommand in the background with this same Python."""
    subprocess.Popen([sys.executable, "-m", "dictado", *args])  # noqa: S603


def install_style() -> None:
    """Load the Macify-style stylesheet above the user's GTK theme."""
    provider = Gtk.CssProvider()
    provider.load_from_string(
        (resources.files(__package__) / "style.css").read_text(encoding="utf-8")
    )
    Gtk.StyleContext.add_provider_for_display(
        Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1
    )


def main() -> int:
    GLib.set_application_name("Dictado")
    app = Adw.Application(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    app.connect("startup", lambda _a: install_style())

    def activate(application: Any) -> None:
        window = application.get_active_window() or Window(application)
        window.present()
        window.set_focus(None)  # don't open with the shortcut field selected

    app.connect("activate", activate)
    return int(app.run(sys.argv[:1]))
