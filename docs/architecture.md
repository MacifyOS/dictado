# How Dictado works

## Overview

```mermaid
flowchart LR
    key["Super+J"] --> ext["GNOME Shell extension<br/>(GJS)"]
    ext -- "D-Bus: Toggle()" --> svc["dictado service<br/>(Python)"]
    svc -- "pw-record" --> pw[("PipeWire")]
    svc -- "int8 on the CPU" --> whisper["faster-whisper"]
    svc -- "DictationText" --> ext
    ext -- "input method or Ctrl+V" --> app["Focused app"]
```

Two processes, joined by a small D-Bus contract:

- The **extension** does what only the compositor can do on Wayland: the global shortcut, typing
  into other apps and the indicators. It contains no audio code.
- The **service** records, transcribes and saves text. It is started on demand by D-Bus and by
  systemd at login.

## Code layout

The service follows a layered ("ports and adapters") design: the rules that decide *what*
Dictado writes are pure Python with no I/O, and everything that touches the system is a thin
adapter around them.

```text
src/dictado/
├── core/          Pure logic, no I/O — fully unit-tested
│   ├── pcm.py           Audio format: 16 kHz mono float32
│   ├── text.py          Hallucination filter, language switching rules
│   ├── echo.py          Speaker echo filter
│   ├── segmentation.py  Phrase cutting for live audio and dictation
│   ├── transcript.py    Orders two sources by time (watermark)
│   ├── files.py         Output file names and previews
│   ├── models.py        Segment and Result
│   └── ports.py         Transcriber protocol used by the use cases
├── audio/         Adapters: pw-record capture, ffmpeg decoding
├── engine/        Adapter: faster-whisper, phrase-by-phrase languages
├── services/      Use cases: dictation, live transcription, files
├── desktop/       D-Bus service, notifications, Settings app, style
├── config.py      config.toml with type validation
└── cli.py         The dictado command
```

Dependencies only point inwards: `services` use `core` and receive adapters as arguments, so
they are tested with fakes (no microphone, Whisper or ffmpeg needed).

## Typing into other apps on Wayland

On Wayland an ordinary app cannot type into another one. Options considered:

| Approach | Pros | Cons |
| --- | --- | --- |
| **GNOME Shell extension** (chosen) | Runs inside the compositor: input method and a virtual keyboard, no extra permissions or dialogs, also provides the shortcut and indicators | One logout after installing; GNOME only |
| RemoteDesktop portal | Wayland standard | Permission dialog and a "remote control" indicator; types by keyboard layout |
| ydotool | Any compositor | Needs access to `/dev/uinput`, so any program could type as you; accents break |
| wtype | Simple | GNOME does not implement its protocol |

The extension inserts text in one of two ways:

1. **Input method** (`Main.inputMethod.commit`), like GNOME's on-screen keyboard, when the app
   supports it (GTK, Qt, Firefox…): accents, ñ and emoji go in as they are and the clipboard is
   not touched.
2. Otherwise (XWayland apps, VS Code, Chromium): **clipboard + Ctrl+V** (Ctrl+Shift+V in
   terminals) through a virtual keyboard, then the previous clipboard text is restored.

## Dictation while you speak

Whisper on the CPU is slow, so waiting until the end made long dictations slow. While you speak,
every finished stretch of speech that ends in a pause is transcribed in the background
(`core.segmentation.find_cut` picks a cut point in the middle of a pause, never inside a word
and never past Whisper's 30-second window). When you stop, only the last few seconds are left:
90 s of mixed Spanish and English is ready 5.6 s after you stop, instead of 30.6 s.

## Spanish and English in the same recording

Forced to one language, Whisper drops or translates the other. Dictado splits each recording at
the pauses (Silero VAD), detects the language of every phrase with the small `tiny` model, and
transcribes each run of same-language phrases with its own language. The language only switches
when the detector is sure (`core.text.choose_language`), so an unclear Spanish phrase is never
turned into English.

## Echo with speakers

With speakers, the microphone also hears the other people, who are already in the *Others*
channel. Two layers handle it:

1. **Text filter** (always on): a microphone phrase whose words were mostly played by the
   speakers at that moment (±2.5 s) is dropped. That is why *Me* lines are written a few seconds
   later.
2. **PipeWire echo cancellation** (optional, recommended with speakers):

   ```bash
   mkdir -p ~/.config/pipewire/pipewire.conf.d
   cp data/99-dictado-echo-cancel.conf ~/.config/pipewire/pipewire.conf.d/
   systemctl --user restart pipewire pipewire-pulse wireplumber
   ```

   Then set `mic_source = "echo-cancel-source"` in `config.toml`.

## Speed

Reference measurements — results vary with your computer, so measure yours with `dictado bench`.
Machine: AMD Ryzen 5 7520U laptop, CPU only, int8, 4 threads, 60 s of speech, with another program using three
cores at the same time:

| Model | Time | Real-time factor | Load |
| --- | --- | --- | --- |
| tiny | 3.2 s | 0.05× | ~1 s |
| base | 9.7 s | 0.16× | ~1 s |
| small | 29 s | 0.49× | ~2 s |

Whisper always processes 30-second windows, so a short dictation costs about as much as a
30-second one: 3–5 s with `small`, 1–2 s with `base`. Measure your own computer with
`dictado bench`.

**Why faster-whisper:** it installs with `pip` without compiling, has wheels for current Python,
runs int8 on the CPU (fast and light) and includes Silero VAD to skip silence.

## Windows

Windows has no D-Bus or GNOME Shell, so the same use cases run in one tray process with Windows
adapters (`src/dictado/windows/`):

| Linux adapter | Windows adapter |
| --- | --- |
| `pw-record` (`audio/capture.py`) | WASAPI through sounddevice (`windows/capture.py`) |
| GNOME Shell extension: shortcut and typing | pynput: global shortcut and Unicode typing (`windows/keyboard.py`) |
| D-Bus service and notifications | Tray icon and its notifications (`windows/tray.py`) |
| ffmpeg (`audio/decode.py`) | PyAV, bundled with faster-whisper (`windows/app.py`) |

The hold-or-tap rule of the shortcut is shared (`core/shortcut.py`). The installer is built by CI
with PyInstaller and Inno Setup (`packaging/windows/`); the packaged app runs `--self-test`
(decode, voice detection and Whisper) before the installer is made.
