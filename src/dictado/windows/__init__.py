"""Dictado on Windows: a tray app with a global shortcut.

Linux runs Dictado as a D-Bus service plus a GNOME Shell extension. Windows
has neither, so this package wires the same use cases (`services/`) to
Windows adapters in a single process:

- `capture.py`  microphone through WASAPI (sounddevice)
- `keyboard.py` the global shortcut and typing at the cursor (pynput)
- `tray.py`     the icon next to the clock (pystray)
- `app.py`      puts it all together
"""
