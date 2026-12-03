<p align="center">
  <img src="data/dev.dictado.Dictado.svg" width="96" alt="">
</p>

<h1 align="center">Dictado</h1>

<p align="center">
  Private voice dictation and transcription for GNOME.<br>
  Speak, and the text appears where you type. Whisper runs on your own computer.
</p>

<p align="center">
  <a href="https://macifyos.github.io/dictado/"><b>Website</b></a> ·
  <a href="https://github.com/MacifyOS/dictado/releases/latest"><b>Download</b></a> ·
  <a href="docs/architecture.md">How it works</a> ·
  <a href="docs/dbus-api.md">D-Bus API</a>
</p>

<p align="center">
  <a href="https://github.com/MacifyOS/dictado/actions/workflows/ci.yml"><img src="https://github.com/MacifyOS/dictado/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
</p>

---

Dictado is part of [Macify OS](https://github.com/MacifyOS) and also works on its own on any
GNOME desktop on Wayland.

- **Dictation** — hold <kbd>Super</kbd>+<kbd>J</kbd>, speak, let go: the text is typed at your
  cursor in any app. Tap once instead for hands-free mode.
- **Live transcript** — <kbd>Super</kbd>+<kbd>Shift</kbd>+<kbd>J</kbd> writes what you say
  (*Me*) and what your computer plays (*Others*) to a text file, in time order.
- **Files** — turn any audio or video file into a `.txt` with timestamps.
- **Spanish and English in the same sentence** — the language is detected phrase by phrase.
- **Private** — no account, no cloud, no telemetry. Audio is never saved; only the text is.

<p align="center">
  <img src="docs/images/settings.png" width="480" alt="Dictado Settings">
</p>

## Install

Ubuntu 26.04 with GNOME 50 (GNOME 48 and 49 work too).

```bash
sudo apt install python3-venv python3-gi ffmpeg pipewire-bin
curl -fsSL https://macifyos.github.io/dictado/install.sh | bash
```

The installer downloads the latest release, checks its SHA-256 fingerprint and installs
everything for your user only (no sudo): a Python environment, the background service, the
GNOME Shell extension and the speech models (about 350 MB, once).

**Log out and back in** afterwards: on Wayland, GNOME only loads new extensions at login.

To remove it, run `~/.local/share/dictado/src/uninstall.sh`. Your texts, settings and models are
kept.

## Use

| Action | How |
| --- | --- |
| Dictate (push to talk) | Hold <kbd>Super</kbd>+<kbd>J</kbd> while you speak |
| Dictate (hands-free) | Tap <kbd>Super</kbd>+<kbd>J</kbd> to start and again to stop |
| Live transcript | <kbd>Super</kbd>+<kbd>Shift</kbd>+<kbd>J</kbd> to start and stop |
| Transcribe a file | Top bar menu → *Transcribe File…*, or `dictado transcribe video.mp4` |
| Settings | *Dictado* in the app grid |

A live transcript records other people: a red **REC** shows in the top bar. **Tell them and
ask for their consent.**

### Where text is saved

| What | Where |
| --- | --- |
| Dictations | `~/Documents/Dictations/YYYY-MM-DD.txt`, one line per dictation with its time |
| Live transcripts | `~/Documents/Transcripts/YYYY-MM-DD HH-MM.txt`, written line by line as you go |
| Files | Next to the file: `video.mp4` → `video.txt` |

```text
# Transcript 2026-11-18 14:03
# Me = microphone · Others = system audio

[14:03:15] Others: OK, let's start the review.
[14:03:21] Me: Sure, I finished the sign-up form.
```

### Command line

```bash
dictado toggle                       # start or stop a dictation
dictado live                         # start or stop a live transcript
dictado transcribe a.m4a b.mp4       # transcribe files
dictado status                       # what the service is doing
dictado bench audio.wav base small   # measure model speed on your computer
```

## Settings

Most settings are in **Dictado Settings**. All of them live in `~/.config/dictado/config.toml`,
created with comments the first time; after editing it, run `systemctl --user restart dictado`.

| Key | Default | Meaning |
| --- | --- | --- |
| `dictation_model` | `small` | Dictation, files and your own voice in live transcripts |
| `transcription_model` | `base` | System audio in live transcripts (must keep up in real time) |
| `detect_model` | `tiny` | Only detects the language |
| `languages` | `["es", "en"]` | Languages to recognize; with one, nothing is detected |
| `cpu_threads` | `0` | Whisper threads (0 = every logical core, up to 8) |
| `save_dictations` | `true` | Keep every dictation with its time |
| `dictation_dir`, `transcripts_dir` | `~/Documents/…` | Where text is saved |
| `mic_source` | `""` | PipeWire microphone (empty = default) |
| `mic_label`, `system_label` | `Me`, `Others` | Labels in live transcripts |
| `echo_filter` | `true` | Drop speaker echo from the microphone |

Using speakers instead of headphones? See [echo cancellation](docs/architecture.md#echo-with-speakers).

## Documentation

- [How it works](docs/architecture.md) — architecture, typing on Wayland, languages, echo, speed
- [D-Bus API](docs/dbus-api.md) — for other extensions and scripts
- [Development](docs/development.md) — setup, tests and releases
- [Changelog](CHANGELOG.md)

## Privacy

All audio is processed on your computer and never saved. The only thing downloaded from the
internet is the speech models, once, from Hugging Face. See the
[security policy](https://github.com/MacifyOS/.github/blob/main/SECURITY.md) to report a
vulnerability.

## Contributing

Read the [contributing guide](https://github.com/MacifyOS/.github/blob/main/CONTRIBUTING.md).
Issues and pull requests are welcome.

## License

[MIT](LICENSE) © Jose David Carranza Angarita
